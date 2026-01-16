package com.waf;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;
import java.util.List;
import java.util.Map;

@Repository
public class VulnerableRepository {
    private final JdbcTemplate jdbcTemplate;

    public VulnerableRepository(JdbcTemplate jdbcTemplate) {
        this.jdbcTemplate = jdbcTemplate;
    }

    public List<Map<String, Object>> executeUnsafeQuery(String query) {
        // Lỗ hổng nối chuỗi cố tình
        String sql = "SELECT * FROM users WHERE username = '" + query + "'";
        try {
            return jdbcTemplate.queryForList(sql);
        } catch (Exception e) {
            throw new RuntimeException("DB Error: " + e.getMessage());
        }
    }
}