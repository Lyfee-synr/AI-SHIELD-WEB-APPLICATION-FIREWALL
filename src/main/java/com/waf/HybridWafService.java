package com.waf;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestTemplate;
import org.springframework.http.*;
// Import thư viện Jackson để xử lý JSON chuẩn
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import com.fasterxml.jackson.databind.node.ArrayNode;

import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import java.io.FileWriter;
import java.io.PrintWriter;
import java.io.IOException;
import java.util.regex.Pattern;

@Service
public class HybridWafService {

    @Value("${gemini.api.key}")
    private String GEMINI_KEY;
    private static final int TRAIN_THRESHOLD = 100; // Đủ 100 dòng mới thì train
    private static int newRecordsCount = 0;
    private static final Map<String, Boolean> VERDICT_CACHE = new ConcurrentHashMap<>();
    private static final String CORRECTION_FILE = "A:\\Cyber-WAF\\ai_engine\\corrections.csv";
    private final ObjectMapper objectMapper = new ObjectMapper(); // Xử lý JSON chuyên nghiệp

    // REGEX WHITELIST: Chỉ cho phép chữ cái, số, và các ký tự email/tên thông thường.
    // Loại bỏ các ký tự điều khiển SQL mạnh như ; -- # ' " (trừ khi nằm trong logic tên riêng đặc biệt, nhưng an toàn là trên hết)
    private static final Pattern SAFE_PATTERN = Pattern.compile("^[a-zA-Z0-9\\s@\\.\\-_àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđĐ]+$");

    // TỪ KHÓA KINH DOANH (Để cứu False Positive)
    private static final List<String> BUSINESS_CONTEXT = Arrays.asList(
        "order", "buy", "cake", "price", "menu", "how much", "payment", "ship", "delivery"
    );

    // KÝ TỰ/PATTERN CỰC KỲ NGUY HIỂM (Tuyệt đối không được Semantic Override nếu thấy tụi này)
    // Chặn bypass: '; -- buy cake'
    private static final Pattern DEADLY_SQL_SIGNS = Pattern.compile("(--|;|/\\*|#|UNION|SELECT|DROP|UPDATE|INSERT|DELETE)");

    public static class AnalysisResult {
        public boolean blocked;
        public String method;
        public double riskScore;
        public long latencyMs;

        public AnalysisResult(boolean b, String m, double r, long l) {
            this.blocked = b; this.method = m; this.riskScore = r; this.latencyMs = l;
        }
    }

    public AnalysisResult inspectPayload(String payload) {
        long start = System.currentTimeMillis();

        // --- BƯỚC 0: CHUẨN HÓA (NORMALIZATION) ---
        // Biến tấu "SEL/**/ECT" thành "SELECT" để check Regex cho chuẩn
        String normalized = payload.replaceAll("/\\*.*?\\*/", "") // Xóa comment /**/
                                   .replaceAll("\\s+", " ")       // Gộp khoảng trắng
                                   .trim().toUpperCase();

        // 1. Whitelist Regex (Check trên chuỗi gốc để đảm bảo an toàn tuyệt đối)
        if (payload != null && SAFE_PATTERN.matcher(payload).matches()) {
             // Dù regex pass, vẫn check xem sau khi normalized có lòi ra chữ SELECT không
             if (!normalized.contains("SELECT ") && !normalized.contains("UNION ") && !normalized.contains("OR ")) {
                 return new AnalysisResult(false, "WHITELIST_REGEX", 0.0, 0);
             }
        }

        // 2. Check Cache
        if (VERDICT_CACHE.containsKey(payload)) {
            return new AnalysisResult(VERDICT_CACHE.get(payload), "CACHE_HIT", 1.0, 0);
        }

        try {
            // 3. Gọi Local AI
            RestTemplate rest = new RestTemplate();
            Map<String, String> request = Map.of("payload", payload);
            Map<String, Object> body = rest.postForObject("http://127.0.0.1:5000/scan", request, Map.class);
            double localRisk = Double.parseDouble(body.get("risk_score").toString());

            boolean finalVerdict = false;
            String finalMethod = "LOCAL_AI";
            boolean shouldTeach = false;

            // --- QUYẾT ĐỊNH CỦA LOCAL ---
            if (localRisk < 0.4) {
                // Check lại lần nữa với Deadly Patterns cho chắc (Đề phòng AI Local bị lừa)
                if (DEADLY_SQL_SIGNS.matcher(normalized).find()) {
                     // Local bảo an toàn, nhưng Regex thấy nguy hiểm -> Ép hỏi Gemini
                     System.out.println("Local AI cho qua, nhưng Regex thấy nguy hiểm -> Ép hỏi Gemini");
                     finalVerdict = consultGemini(payload);
                     finalMethod = "REGEX_FORCED_GEMINI";
                } else {
                     finalVerdict = false;
                     finalMethod = "LOCAL_AI_SAFE";
                }
            } else {
                // Local thấy nguy hiểm -> Hỏi Gemini
                boolean geminiBlocked = consultGemini(payload);
                boolean localBlocked = (localRisk > 0.85);

                // --- LOGIC CỨU VỚT (SEMANTIC OVERRIDE) ---
                boolean hasBusinessContext = BUSINESS_CONTEXT.stream().anyMatch(payload.toLowerCase()::contains);
                // Kiểm tra xem có chứa ký tự "Chết người" không. Nếu có thì CẤM CỨU.
                boolean hasDeadlySigns = DEADLY_SQL_SIGNS.matcher(normalized).find();

                if (geminiBlocked && hasBusinessContext) {
                    if (hasDeadlySigns) {
                        System.out.println("Phát hiện Bypass: Có từ khóa kinh doanh nhưng chứa ký tự SQL nguy hiểm! -> VẪN CHẶN.");
                        geminiBlocked = true; // Giữ nguyên lệnh chặn
                        finalMethod = "BLOCK_BYPASS_ATTEMPT";
                    } else {
                        System.out.println("Gemini chặn nhầm câu giao tiếp! Kích hoạt Override.");
                        geminiBlocked = false; 
                        shouldTeach = true;    
                        finalMethod = "SEMANTIC_OVERRIDE";
                    }
                } 
                else if (localBlocked != geminiBlocked) {
                    shouldTeach = true;
                }

                if (shouldTeach) saveCorrectionData(payload, geminiBlocked ? 1 : 0); 

                finalVerdict = geminiBlocked;
                if (!finalMethod.equals("SEMANTIC_OVERRIDE") && !finalMethod.equals("BLOCK_BYPASS_ATTEMPT")) {
                    finalMethod = geminiBlocked ? "GEMINI_BLOCK" : "GEMINI_ALLOW";
                }
            }

            VERDICT_CACHE.put(payload, finalVerdict);
            return new AnalysisResult(finalVerdict, finalMethod, localRisk, System.currentTimeMillis() - start);

        } catch (Exception e) {
            e.printStackTrace();
            return new AnalysisResult(true, "FAIL_CLOSED_BLOCK", 1.0, 0); // Lỗi thì chặn luôn cho chắc
        }
    }

    // --- SỬA LỖI JSON BẰNG JACKSON (FIX 400 Bad Request) ---
    private boolean consultGemini(String payload) {
        try {
            RestTemplate client = new RestTemplate();
            HttpHeaders headers = new HttpHeaders();
            headers.setContentType(MediaType.APPLICATION_JSON);
            
            // Xây dựng JSON bằng ObjectNode để tự động escape ký tự đặc biệt
            ObjectNode rootNode = objectMapper.createObjectNode();
            ArrayNode contentsNode = rootNode.putArray("contents");
            ObjectNode partsNode = contentsNode.addObject();
            ArrayNode innerPartsNode = partsNode.putArray("parts");
            ObjectNode textNode = innerPartsNode.addObject();

            String prompt = "You are a Cyber Security Analyst. Detect SQL Injection. " +
                            "Rules: Allow names (O'Neil), emails, normal text. Block SQL syntax (' OR 1=1, UNION, --). " +
                            "Payload: " + payload + ". " +
                            "Response JSON: { \"malicious\": boolean }";
            textNode.put("text", prompt);

            HttpEntity<String> entity = new HttpEntity<>(rootNode.toString(), headers);
            
            String url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key=" + GEMINI_KEY;
            ResponseEntity<String> resp = client.postForEntity(url, entity, String.class);
            
            return resp.getBody().contains("true");
        } catch (Exception e) {
            System.err.println("Gemini Error: " + e.getMessage());
            return true;
        }
    }
    private void triggerAutoTrain() {
        new Thread(() -> {
            try {
                System.out.println(" [MLOps] Đạt ngưỡng 100 dòng mới. Đang gửi tín hiệu Retrain...");
                RestTemplate rest = new RestTemplate();
                rest.postForObject("http://127.0.0.1:5000/retrain", null, String.class);
            } catch (Exception e) {
                System.err.println("[MLOps] Trigger thất bại: " + e.getMessage());
            }
        }).start();
    }
    private void saveCorrectionData(String payload, int correctLabel) {
        //\Nếu chặn (1) mà Regex không thấy dấu hiệu nguy hiểm -> nghi ngờ Gemini sai
        String status = "APPROVED";
        boolean hasDeadly = DEADLY_SQL_SIGNS.matcher(payload.toUpperCase()).find();
        
        if (correctLabel == 1 && !hasDeadly) {
            status = "PENDING_AUDIT"; // gán nhãn đợi bạn soi lại, không cho AI học bậy
        }

        try (FileWriter fw = new FileWriter(CORRECTION_FILE, true);
             PrintWriter pw = new PrintWriter(fw)) {
            
            // Format CSV Payload - Nhãn - Trạng thái
            String cleanPayload = payload.replace("\n", " ").replace("\r", " ").replace("\"", "'");
            pw.println("\"" + cleanPayload + "\"," + correctLabel + "," + status);
            
            newRecordsCount++;
            
            // Nếu đủ 100 dòng, kích hoạt learn lại
            if (newRecordsCount >= TRAIN_THRESHOLD) {
                triggerAutoTrain();
                newRecordsCount = 0; 
            }
        } catch (IOException e) { e.printStackTrace(); }
    }
}