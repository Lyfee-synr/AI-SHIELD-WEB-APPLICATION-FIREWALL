# AI-SHIELD WAF
**Hybrid SQL Injection Defense Framework using Bi-LSTM and Large Language Models**

## 1. Project Overview
AI-SHIELD is a next-generation Web Application Firewall (WAF) designed to detect and block complex SQL Injection (SQLi) attacks. Unlike traditional rule-based WAFs that rely on Regular Expressions (Regex), AI-SHIELD utilizes a **Hybrid Defense Architecture**:
1.  **Heuristic Layer (Java):** High-speed Regex and Whitelisting for immediate threat assessment.
2.  **Local AI Layer (Python):** A Deep Learning model (Bi-LSTM) for semantic syntax analysis.
3.  **Cloud AI Layer (Gemini):** A Large Language Model (LLM) serving as a cognitive arbiter for ambiguous payloads.

The system features an **Active Learning (Knowledge Distillation)** mechanism, allowing the Local AI to learn from the Cloud AI to reduce false positives over time.

## 2. Tech Stack
*   **Backend:** Java Spring Boot 3.2
*   **AI Engine:** Python 3.12, TensorFlow (Keras), FastAPI
*   **LLM Integration:** Google Gemini 1.5 Flash API
*   **Database:** PostgreSQL 16 (Native/On-Premise)
*   **Security:** SSL/TLS 1.3 (ECC Encryption - ZeroSSL)
*   **Frontend:** Thymeleaf, Bootstrap 5, Chart.js

## 3. System Requirements
Before running the project, ensure the following are installed:
*   Java JDK 21 or later
*   Python 3.10 or later
*   PostgreSQL 15 or later
*   Maven (Optional, wrapper included)

## 4. Installation & Configuration

### Step 1: Database Setup
1.  Install PostgreSQL and pgAdmin 4.
2.  Create a new database named: `secure_app`.
3.  Ensure the default credentials are:
    *   **User:** `postgres`
    *   **Password:** `password123`
    *(Or update `src/main/resources/application.properties` to match your credentials)*.

### Step 2: AI Engine Setup (Python)
Navigate to the `ai_engine` directory:
```bash
cd ai_engine
```
Create a virtual environment and install dependencies:
```bash
python -m venv .venv
# Activate venv:
# Windows: .venv\Scripts\activate
# Linux/Mac: source .venv/bin/activate

pip install tensorflow pandas numpy fastapi uvicorn requests
```
*(Optional) Retrain the model if dataset changes:*
```bash
python data_manager.py
python train_model_v2.py
```
Start the Python API Server:
```bash
python server.py
# Server should start on http://127.0.0.1:5000
```

### Step 3: Application Setup (Java Spring Boot)
1.  Open `src/main/resources/application.properties`.
2.  Add your Google Gemini API Key:
    ```properties
    gemini.api.key=YOUR_ACTUAL_API_KEY_HERE
    ```
    *(Note: For production, use Environment Variables)*.
3.  Ensure the SSL keystore `secure_project.p12` exists in `src/main/resources`.

Run the application using Maven Wrapper:
```bash
./mvnw spring-boot:run
```
*Wait for the log: `Tomcat initialized with port 9090 (https)`*

## 5. Usage Guide

### Accessing the Dashboard
Open your browser and navigate to:
**https://ngocnhi.wuaze.com:9090** (Ensure `127.0.0.1 ngocnhi.wuaze.com` is in your hosts file)
OR
**https://localhost:9090**

### Features
1.  **Legacy V1 Test (Unsafe):** 
    *   Directly interacts with the database without WAF.
    *   Test Payload: `' OR 1=1 --` (Will dump database data).
2.  **Protected V2 Test (Secure):**
    *   Interacts via the AI-SHIELD Middleware.
    *   Test Payload: `' OR 1=1 --` (Will be **BLOCKED**).
    *   Test Payload: `Truong Hoang Ngoc Nhi` (Will be **SAFE**).
3.  **Active Learning:**
    *   If a legitimate input is blocked (False Positive), click the **"Train AI"** button.
    *   The system will sync the correct logic from Gemini/Rules to the Local AI.

## 6. Project Architecture
The request flow follows a Defense-in-Depth model:
`User Request` -> `HTTPS Decryption` -> `Java Whitelist Regex` -> `Local Bi-LSTM Model` -> `Gemini Cloud (If Local is unsure)` -> `Decision (Block/Allow)` -> `PostgreSQL`.

## 7. License
This project is licensed under the MIT License - see the LICENSE file for details.

---
**Disclaimer:** This tool is for educational and research purposes only.
```
