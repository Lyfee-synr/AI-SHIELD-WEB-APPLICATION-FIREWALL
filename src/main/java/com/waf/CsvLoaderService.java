package com.waf;

import org.springframework.stereotype.Service;
import org.springframework.core.io.ClassPathResource;
import java.io.*;
import java.util.*;

@Service
public class CsvLoaderService {
    public List<String[]> getRandomBatch(int batchSize) {
        List<String[]> allData = new ArrayList<>();
        try {
            InputStream is = new ClassPathResource("data.csv").getInputStream();
            BufferedReader br = new BufferedReader(new InputStreamReader(is));
            String line;
            br.readLine();
            while ((line = br.readLine()) != null) {
                int lastIndex = line.lastIndexOf(",");
                if (lastIndex != -1) {
                    String q = line.substring(0, lastIndex).trim().replace("\"", "");
                    String l = line.substring(lastIndex + 1).trim();
                    if(l.equals("0") || l.equals("1")) allData.add(new String[]{q, l});
                }
            }
        } catch (Exception e) {}
        Collections.shuffle(allData);
        return allData.subList(0, Math.min(batchSize, allData.size()));
    }
}