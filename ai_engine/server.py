from fastapi import FastAPI
from pydantic import BaseModel
import tensorflow as tf
from tensorflow.keras.preprocessing.sequence import pad_sequences
import pickle
import uvicorn

app = FastAPI()
# Load mô hình và tokenizer cấp độ ký tự
model = tf.keras.models.load_model("deep_waf_model.h5")
with open("tokenizer.pickle", 'rb') as h:
    tokenizer = pickle.load(h)

class ScanRequest(BaseModel):
    payload: str

@app.post("/scan")
async def scan(req: ScanRequest):
    # Chuyển thành chuỗi ký tự và pad
    seq = tokenizer.texts_to_sequences([req.payload])
    padded = pad_sequences(seq, maxlen=200)
    
    risk = float(model.predict(padded, verbose=0)[0][0])
    
    # Định nghĩa status dựa trên kết quả train thực tế
    status = "SAFE"
    if risk > 0.85: status = "MALICIOUS"
    elif risk > 0.5: status = "SUSPICIOUS"
    
    return {"risk_score": risk, "status": status}

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=5000)