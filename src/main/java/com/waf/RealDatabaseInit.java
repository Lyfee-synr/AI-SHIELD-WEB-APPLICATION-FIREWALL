package com.waf;

import org.springframework.boot.CommandLineRunner;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;

@Component
public class RealDatabaseInit implements CommandLineRunner {

    private final JdbcTemplate jdbcTemplate;

    public RealDatabaseInit(JdbcTemplate jdbcTemplate) {
        this.jdbcTemplate = jdbcTemplate;
    }

    @Override
    public void run(String... args) {
        try {
            // Setup DB table for Demo
            jdbcTemplate.execute("DROP TABLE IF EXISTS users");
            jdbcTemplate.execute("CREATE TABLE users (id SERIAL PRIMARY KEY, username VARCHAR(50), secret_data VARCHAR(255))");
            jdbcTemplate.execute("INSERT INTO users (username, secret_data) VALUES " +
                    "('admin', 'VISA-CARD-9999-8888'), " +
                    "('alice', 'SECRET_DIARY_123')");
                    
            System.out.println("\n =============================================================");
            System.out.println(" REAL POSTGRESQL DATABASE INITIALIZED SUCCESSFULLY!");
            System.out.println(" =============================================================\n");
        } catch (Exception e) {
            System.err.println(" DB INIT FAILED. Check your PostgreSQL connection!");
            e.printStackTrace();
        }
    }
}