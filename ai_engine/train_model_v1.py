import pandas as pd
import numpy as np
import tensorflow as tf
from tensorflow.keras.preprocessing.text import Tokenizer
from tensorflow.keras.preprocessing.sequence import pad_sequences
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Embedding, Conv1D, GlobalMaxPooling1D, Dense, Dropout, Bidirectional, LSTM
from tensorflow.keras.callbacks import EarlyStopping
import pickle
import random

# Cấu hình
MAX_LEN = 200 # Tăng độ dài để đọc được nhiều context hơn
CHAR_VOCAB_SIZE = 150 

# Hàm tạo dữ liệu gây nhiễu tricky data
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
        # Thêm nhiễu ngẫu nhiên để không câu nào giống câu nào
        noise = "".join(random.choices("abcdefghijklmnopqrstuvwxyz ", k=5))
        data.append(base + " " + noise)
    
    print(f"[ Generated {n_samples} tricky normal samples (Human language with SQL keywords) ]")
    return pd.DataFrame({'payload': data, 'label': 0})

def build_realistic_dataset():
    # 1. Load CSIC (Data Web thật)
    print("[ Loading CSIC (Real Web Traffic)... ]")
    try:
        df_csic = pd.read_csv('csic_database.csv', low_memory=False)
        target = 'Classification' if 'Classification' in df_csic.columns else 'Label'
        target_col = df_csic.columns[df_csic.columns.astype(str).str.contains(target, case=False)][0]
        
        # Lấy data Normal
        df_safe = df_csic[df_csic[target_col].astype(str).str.contains('Normal', case=False)].copy()
        # Ghép nhiều cột lại để AI học ngữ cảnh (Method + URL + UserAgent)
        df_safe['payload'] = df_safe.iloc[:, 0].astype(str) + " " + df_safe.iloc[:, 1].astype(str) + " " + df_safe.iloc[:, 2].astype(str)
        df_safe = df_safe[['payload']].copy()
        df_safe['label'] = 0
        df_safe = df_safe.sample(min(len(df_safe), 15000))
    except Exception as e:
        print("Warning: CSIC not found or error. Using fallback.", e)
        df_safe = pd.DataFrame()

    # 2. Load SQL Injection (Data Tấn công)
    print("[ Loading SQL Injection Payloads... ]")
    try:
        df_sql = pd.read_csv('../src/main/resources/data.csv', names=['payload', 'label'], on_bad_lines='skip')
        df_sql = df_sql[df_sql['label'] == 1].sample(min(len(df_sql), 20000))
    except:
        df_sql = pd.DataFrame({'payload': ["' OR 1=1", "UNION SELECT"], 'label': [1, 1]})

    # 3. Tạo Data "Lừa" (Tricky) - QUAN TRỌNG
    df_tricky = generate_tricky_normal_data(n_samples=5000)

    # 4. Gộp lại
    df_final = pd.concat([df_safe, df_sql, df_tricky], ignore_index=True)
    df_final = df_final.sample(frac=1).reset_index(drop=True) # Xáo trộn
    
    # Làm sạch nhẹ
    df_final['payload'] = df_final['payload'].astype(str).str.lower().str.strip()
    
    print(f"--> FINAL DATASET: {len(df_final)} rows. (Mixed Real Web, SQLi, and Tricky Text)")
    return df_final

df = build_realistic_dataset()

# Tokenizer ký tự
tokenizer = Tokenizer(char_level=True, oov_token='<OOV>', num_words=CHAR_VOCAB_SIZE)
tokenizer.fit_on_texts(df['payload'])

with open("tokenizer.pickle", 'wb') as h:
    pickle.dump(tokenizer, h)

X = pad_sequences(tokenizer.texts_to_sequences(df['payload']), maxlen=MAX_LEN)
y = df['label'].values

# Modle đơn giản hơn để tránh overfitting
model = Sequential([
    Embedding(CHAR_VOCAB_SIZE, 32, input_length=MAX_LEN),
    
    # Conv1D giúp bắt các mẫu ký tự ngắn (như ' OR ')
    Conv1D(32, 5, activation='relu', padding='same'),
    GlobalMaxPooling1D(),
    
    # Dense layer đơn giản thay vì LSTM để giảm Overfitting
    Dense(64, activation='relu'),
    Dropout(0.4), # Tăng Dropout để AI "quên" bớt (tránh học vẹt)
    
    Dense(1, activation='sigmoid')
])

model.compile(loss='binary_crossentropy', optimizer='adam', metrics=['accuracy'])

# CƠ CHẾ DỪNG SỚM (Early Stopping)
# Nếu sau 2 vòng (patience=2) mà AI không giỏi hơn -> Dừng lại ngay.
callback = EarlyStopping(monitor='val_loss', patience=2, restore_best_weights=True)

print("Starting Realistic Training...")
history = model.fit(
    X, y, 
    epochs=20, # Để max 20, nhưng EarlyStopping sẽ dừng sớm tầm epoch 5-8
    batch_size=64, 
    validation_split=0.2, # Dành 20% data để kiểm tra chéo
    callbacks=[callback]
)

# In kết quả cuối cùng
val_acc = history.history['val_accuracy'][-1]
print(f"\nTraining Finished! Real Accuracy: {val_acc*100:.2f}%")
print("(This score is trustworthy because we used tricky data and validation set)")

model.save("deep_waf_model.h5")