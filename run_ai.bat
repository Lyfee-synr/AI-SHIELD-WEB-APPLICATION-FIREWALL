:: 1. Di chuyển vào thư mục chứa code AI
cd ai_engine

:: 2. Cài đặt các thư viện cần thiết (Chỉ cần chạy 1 lần, lần sau bỏ qua cũng được)
echo "[INFO] Dang cai dat thu vien Python..."
pip install fastapi uvicorn scikit-learn pandas joblib

:: 3. Chạy Server Python (AI Brain)
echo "[INFO] Dang khoi dong AI Engine tren Port 5000..."
:: --reload giúp sửa code xong thì tự cập nhật không cần tắt đi bật lại
python -m uvicorn server:app --reload --port 5000 