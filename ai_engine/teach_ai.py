import pandas as pd
import tensorflow as tf
from tensorflow.keras.preprocessing.sequence import pad_sequences
import pickle
import os

# --- CẤU HÌNH ---
MAX_LEN = 200
MODEL_PATH = "deep_waf_model.h5"
TOKENIZER_PATH = "tokenizer.pickle"
# File do Java tạo ra khi phát hiện lỗi
CORRECTION_FILE = "corrections.csv" 

def teach_model_auto():
    # 1. Kiểm tra xem có bài tập về nhà không (File correction có tồn tại và có dữ liệu không)
    if not os.path.exists(CORRECTION_FILE) or os.stat(CORRECTION_FILE).st_size == 0:
        print("Không có lỗi mới nào cần học. Model đang làm tốt!")
        return

    print(f"Tìm thấy dữ liệu sửa sai từ Gemini trong {CORRECTION_FILE}...")
    
    try:
        # Đọc dữ liệu (Header=None vì Java chỉ ghi dòng: "content",0)
        df_new = pd.read_csv(CORRECTION_FILE, names=['payload', 'label'], quotechar='"')
        print(f"--> Có {len(df_new)} mẫu cần học lại.")
    except Exception as e:
        print("Lỗi đọc file CSV:", e)
        return

    # 2. Load não cũ
    print("Loading current brain...")
    model = tf.keras.models.load_model(MODEL_PATH)
    with open(TOKENIZER_PATH, 'rb') as h:
        tokenizer = pickle.load(h)

    # 3. Tokenize data mới
    X_new = pad_sequences(tokenizer.texts_to_sequences(df_new['payload'].astype(str)), maxlen=MAX_LEN)
    y_new = df_new['label'].values

    # 4. Fine-tuning (Học kỹ)
    # Giảm Learning Rate cực nhỏ để học cẩn thận
    tf.keras.backend.set_value(model.optimizer.learning_rate, 0.0001)

    print("Starting Self-Correction Training...")
    # Train nhiều epochs hơn một chút vì lượng data này ít và quan trọng
    model.fit(X_new, y_new, epochs=10, batch_size=4, verbose=1)

    # 5. Lưu lại
    model.save(MODEL_PATH)
    print("Model updated via Knowledge Distillation from Gemini!")

    # 6. Dọn dẹp: Xóa nội dung file corrections.csv để lần sau không học lại cái đã học rồi
    open(CORRECTION_FILE, 'w').close()
    print("Cleared correction buffer.")

if __name__ == "__main__":
    teach_model_auto()