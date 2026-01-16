import pandas as pd
import numpy as np
import tensorflow as tf
from tensorflow.keras.preprocessing.text import Tokenizer
from tensorflow.keras.preprocessing.sequence import pad_sequences
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Embedding, Conv1D, GlobalMaxPooling1D, Dense, Dropout
from tensorflow.keras.callbacks import EarlyStopping
import pickle
import random
import os

# --- CẤU HÌNH ---
MAX_LEN = 200 
CHAR_VOCAB_SIZE = 150 

# --- HÀM TẠO DỮ LIỆU "GÂY NHIỄU" (TRICKY DATA) ---
def generate_tricky_normal_data(n_samples=5000):
    templates = [
        "Please select a choice from the menu.",
        "The union of two sets is a standard math concept.",
        "I need to drop off the package at the station.",
        "My update on the project is delayed.",
        "Insert the coin into the slot.",
        "Where is the nearest table?",
        "User manual for setting up the device.",
        "Create a new folder on your desktop.",
        "My name is TruongNhi and I execute plans.",
        "It's 1 or 2 options only."
    ]
    data = []
    for _ in range(n_samples):
        base = random.choice(templates)
        noise = "".join(random.choices("abcdefghijklmnopqrstuvwxyz ", k=5))
        data.append(base + " " + noise)
    
    print(f"[ Generated {n_samples} tricky normal samples ]")
    return pd.DataFrame({'payload': data, 'label': 0})

def build_realistic_dataset():
    # 1. Load CSIC (Data Web thật)
    print("[ Loading CSIC (Real Web Traffic)... ]")
    try:
        # Kiểm tra file tồn tại
        if os.path.exists('csic_database.csv'):
            df_csic = pd.read_csv('csic_database.csv', low_memory=False)
            target = 'Classification' if 'Classification' in df_csic.columns else 'Label'
            
            # Tìm cột chứa nhãn
            found_cols = [c for c in df_csic.columns if target.lower() in c.lower()]
            if found_cols:
                target_col = found_cols[0]
                df_safe = df_csic[df_csic[target_col].astype(str).str.contains('Normal', case=False)].copy()
                
                # Ghép cột để lấy context
                cols_to_merge = df_csic.columns[:3] # Lấy 3 cột đầu làm nội dung
                df_safe['payload'] = df_safe[cols_to_merge].astype(str).agg(' '.join, axis=1)
                
                df_safe = df_safe[['payload']].copy()
                df_safe['label'] = 0
                df_safe = df_safe.sample(min(len(df_safe), 15000))
            else:
                raise Exception("Column not found")
        else:
            print("Warning: csic_database.csv not found.")
            df_safe = pd.DataFrame()
    except Exception as e:
        print("Error loading CSIC:", e)
        df_safe = pd.DataFrame()

    # 2. Load SQL Injection (Data Tấn công)
    print("[ Loading SQL Injection Payloads... ]")
    try:
        csv_path = '../src/main/resources/data.csv'
        if os.path.exists(csv_path):
            df_sql = pd.read_csv(csv_path, names=['payload', 'label'], on_bad_lines='skip')
            # Lọc lấy label = 1
            df_sql = df_sql[df_sql['label'].astype(str).str.contains('1')].copy()
            df_sql['label'] = 1
            df_sql = df_sql.sample(min(len(df_sql), 20000))
        else:
            print(f"Warning: {csv_path} not found.")
            df_sql = pd.DataFrame({'payload': ["' OR 1=1", "UNION SELECT"], 'label': [1, 1]})
    except Exception as e:
        print("Error loading SQL data:", e)
        df_sql = pd.DataFrame({'payload': ["' OR 1=1"], 'label': [1]})

    # 3. Tạo Data "Lừa" (Tricky)
    df_tricky = generate_tricky_normal_data(n_samples=5000)

    # 4. Gộp lại
    df_final = pd.concat([df_safe, df_sql, df_tricky], ignore_index=True)
    df_final = df_final.sample(frac=1).reset_index(drop=True) 
    
    # Làm sạch nhẹ
    df_final['payload'] = df_final['payload'].astype(str).str.lower().str.strip()
    
    print(f"--> FINAL DATASET: {len(df_final)} rows.")
    return df_final

# --- CHẠY QUY TRÌNH ---
df = build_realistic_dataset()

# Tokenizer ký tự
tokenizer = Tokenizer(char_level=True, oov_token='<OOV>', num_words=CHAR_VOCAB_SIZE)
tokenizer.fit_on_texts(df['payload'])

with open("tokenizer.pickle", 'wb') as h:
    pickle.dump(tokenizer, h)

X = pad_sequences(tokenizer.texts_to_sequences(df['payload']), maxlen=MAX_LEN)
y = df['label'].values

# --- MODEL (REALISTIC) ---
model = Sequential([
    Embedding(CHAR_VOCAB_SIZE, 32, input_length=MAX_LEN),
    Conv1D(32, 5, activation='relu', padding='same'),
    GlobalMaxPooling1D(),
    Dense(64, activation='relu'),
    Dropout(0.4), # Tăng Dropout để bớt học vẹt
    Dense(1, activation='sigmoid')
])

model.compile(loss='binary_crossentropy', optimizer='adam', metrics=['accuracy'])

# CƠ CHẾ DỪNG SỚM
callback = EarlyStopping(monitor='val_loss', patience=2, restore_best_weights=True)

print("Starting Realistic Training...")
history = model.fit(
    X, y, 
    epochs=20, 
    batch_size=64, 
    validation_split=0.2, 
    callbacks=[callback]
)

val_acc = history.history['val_accuracy'][-1]
print(f"\nTraining Finished! Real Accuracy: {val_acc*100:.2f}%")

model.save("deep_waf_model.h5")
print("Model saved to deep_waf_model.h5")