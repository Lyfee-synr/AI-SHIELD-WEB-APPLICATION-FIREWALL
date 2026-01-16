import pandas as pd
import numpy as np
import tensorflow as tf
from tensorflow.keras.preprocessing.text import Tokenizer
from tensorflow.keras.preprocessing.sequence import pad_sequences
from tensorflow.keras.models import Sequential, Model
from tensorflow.keras.layers import Input, Embedding, Conv1D, MaxPooling1D, Dense, Dropout, Bidirectional, LSTM, BatchNormalization, GlobalMaxPooling1D
from tensorflow.keras.callbacks import EarlyStopping, ReduceLROnPlateau
import pickle
import os

# --- CẤU HÌNH ---
DATA_FILE = "ready_to_train.csv" 
MAX_LEN = 200 
CHAR_VOCAB_SIZE = 250 

def train():
    if not os.path.exists(DATA_FILE):
        print("Chưa thấy file data. Hãy chạy data_manager.py trước!")
        return

    print("Đang load dữ liệu đã làm sạch...")
    # Thêm low_memory=False để tránh warning, dtype={'label': str} để xử lý sau
    df = pd.read_csv(DATA_FILE, low_memory=False)
    
    # --- [FIX LỖI QUAN TRỌNG: CAST STRING TO FLOAT] ---
    print("Đang chuẩn hóa nhãn (Label cleaning)...")
    # Ép cột label về số, nếu có dòng rác (không phải số) thì biến thành NaN
    df['label'] = pd.to_numeric(df['label'], errors='coerce')
    # Xóa các dòng rác (NaN)
    df = df.dropna(subset=['label'])
    # Chuyển payload về chuỗi (tránh lỗi nếu có số trong payload)
    df['payload'] = df['payload'].astype(str)
    
    print(f"Dữ liệu sạch sẵn sàng: {len(df)} dòng.")

    # Tokenizer ký tự
    tokenizer = Tokenizer(char_level=True, oov_token='<OOV>', num_words=CHAR_VOCAB_SIZE)
    tokenizer.fit_on_texts(df['payload'])

    with open("tokenizer.pickle", 'wb') as h:
        pickle.dump(tokenizer, h)

    X = pad_sequences(tokenizer.texts_to_sequences(df['payload']), maxlen=MAX_LEN)
    
    # Ép kiểu y thành float32 tuyệt đối cho TensorFlow
    y = df['label'].values.astype(np.float32)

    print(" Đang xây dựng kiến trúc Model Hybrid (CNN + Bi-LSTM)...")
    
    # kiến trúc mạng 
    inputs = Input(shape=(MAX_LEN,))
    x = Embedding(CHAR_VOCAB_SIZE, 32)(inputs)
    
    conv = Conv1D(64, 5, activation='relu', padding='same')(x)
    conv = BatchNormalization()(conv)
    conv = MaxPooling1D(pool_size=2)(conv)
    
    lstm = Bidirectional(LSTM(64, return_sequences=True))(conv)
    lstm_pool = GlobalMaxPooling1D()(lstm)
    
    dense = Dense(64, activation='relu')(lstm_pool)
    dense = Dropout(0.4)(dense)
    outputs = Dense(1, activation='sigmoid')(dense)

    model = Model(inputs=inputs, outputs=outputs)

    model.compile(loss='binary_crossentropy', optimizer=tf.keras.optimizers.Adam(learning_rate=0.001), metrics=['accuracy'])
    
    callbacks = [
        EarlyStopping(monitor='val_loss', patience=3, restore_best_weights=True),
        ReduceLROnPlateau(monitor='val_loss', factor=0.2, patience=2, min_lr=0.00001)
    ]

    print("🚀 Bắt đầu Training...")
    history = model.fit(
        X, y, 
        epochs=15, 
        batch_size=64, 
        validation_split=0.2, 
        callbacks=callbacks
    )

    print("\nTraining hoàn tất!")
    model.save("deep_waf_model.h5")
    print("Model đã lưu tại: deep_waf_model.h5")

if __name__ == "__main__":
    train()