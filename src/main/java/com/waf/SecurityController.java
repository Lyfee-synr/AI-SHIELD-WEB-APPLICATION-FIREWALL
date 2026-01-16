package com.waf;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.*;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;

@Controller
public class SecurityController {

    @Autowired HybridWafService wafService;
    @Autowired VulnerableRepository vulRepo;
    @Autowired CsvLoaderService csvLoader;

    // Dùng danh sách đồng bộ để tránh lỗi khi nhiều người truy cập
    private static final List<Map<String, Object>> trafficLogs = Collections.synchronizedList(new ArrayList<>());

    @GetMapping("/")
    public String showIndex(Model model) {
        model.addAttribute("logs", trafficLogs);
        model.addAttribute("totalReq", trafficLogs.size());
        model.addAttribute("blockedReq", trafficLogs.stream().filter(l -> (boolean)l.get("blocked")).count());
        return "index"; 
    }

    // API Xử lý Quét (Dùng cho nút "SCAN REQUEST")
    @PostMapping("/v2/search") // Sửa thành PostMapping cho đúng chuẩn REST
    @ResponseBody
    public Object apiSearch(@RequestParam String query) {
        System.out.println("⚡ Đang quét: " + query);
        HybridWafService.AnalysisResult res = wafService.inspectPayload(query);
        
        Map<String, Object> log = new HashMap<>();
        log.put("payload", query);
        log.put("blocked", res.blocked);
        log.put("method", res.method); // "LOCAL_AI" hoặc "GEMINI"
        log.put("risk", res.riskScore);
        log.put("latency", res.latencyMs + "ms");
        
        // Thêm vào đầu danh sách (mới nhất lên trên)
        trafficLogs.add(0, log);
        // Giữ lại 50 log mới nhất thôi để không tràn bộ nhớ
        if (trafficLogs.size() > 50) trafficLogs.remove(trafficLogs.size() - 1);

        if (res.blocked) {
            return Map.of("status", 403, "message", "BLOCKED BY AI SHIELD", "risk", res.riskScore, "engine", res.method);
        }
        
        // Nếu an toàn -> Gọi Database thật
        return vulRepo.executeUnsafeQuery(query);
    }

    // API Chạy Benchmark (Dùng cho mấy cái nút Run 50 Tests)
    @GetMapping("/run-benchmark")
    public String benchmark(@RequestParam(defaultValue = "5") int sampleSize) {
        System.out.println("🚀 Đang chạy Benchmark với " + sampleSize + " mẫu...");
        List<String[]> samples = csvLoader.getRandomBatch(sampleSize);
        
        for (String[] s : samples) {
            // Giả lập gọi hàm kiểm tra (không cần return kết quả ra web ngay, chỉ cần ghi log)
            apiSearch(s[0]); 
        }
        System.out.println("✅ Benchmark hoàn tất.");
        return "redirect:/"; // Load lại trang chủ để thấy Log mới
    }

    @GetMapping("/clear-logs")
    public String clear() {
        trafficLogs.clear();
        return "redirect:/";
    }
    
    // API gọi Auto-Learn (Nút mới thêm)
    @GetMapping("/system/auto-learn")
    public String autoLearn() {
        try {
            // Chạy lệnh python ngầm
            ProcessBuilder pb = new ProcessBuilder("A:\\Cyber-WAF\\ai_engine\\venv\\Scripts\\python.exe", "A:\\Cyber-WAF\\ai_engine\\teach_ai.py");
            pb.inheritIO().start();
        } catch (Exception e) { e.printStackTrace(); }
        return "redirect:/";
    }
}