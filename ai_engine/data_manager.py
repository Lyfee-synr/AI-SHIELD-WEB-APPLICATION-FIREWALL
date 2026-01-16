import pandas as pd
import numpy as np
import os

PATH_DATA_RAW = r'../src/main/resources/data.csv'
PATH_CSIC = r'csic_database.csv'
PATH_CORRECTIONS = r'corrections.csv'
PATH_OUTPUT = r'ready_to_train.csv'

def clean_text(text):
    if not isinstance(text, str): return ""
    # Loại bỏ ký tự xuống dòng và khoảng trắng thừa
    return text.lower().strip().replace('\n', ' ').replace('\r', '')

def load_and_process():
    print("Script Data Manager - Chuẩn bị dữ liệu cho AI Deep WAF")

    # Xử lý nguồn tự soạn
    df_gold = pd.DataFrame(columns=['payload', 'label'])
    if os.path.exists(PATH_CORRECTIONS):
        try:
            # Lưu ý: Vì Java lưu 3 cột (payload, label, status), chúng ta chỉ lấy 2 cột đầu
            temp_df = pd.read_csv(PATH_CORRECTIONS, header=None, on_bad_lines='skip', quotechar='"')
            
            # Lấy cột 0 (payload) và cột 1 (label)
            df_gold = temp_df[[0, 1]].copy()
            df_gold.columns = ['payload', 'label']
            
            # Chỉ lấy những dòng mà label là 0 hoặc 1 (loại bỏ header nếu lỡ dính)
            df_gold['label'] = pd.to_numeric(df_gold['label'], errors='coerce')
            df_gold = df_gold.dropna(subset=['label'])
            
            df_gold['payload'] = df_gold['payload'].apply(clean_text)
            print(f"-> Load {len(df_gold)} mẫu tinh lọc từ corrections.csv")
            
            # Oversampling: Tăng trọng số cho dữ liệu tự tay sửa
            df_gold = pd.concat([df_gold] * 50, ignore_index=True)
        except Exception as e:
            print(f"Lỗi khi xử lý corrections.csv: {e}")

    # 2. Xử lý nguồn data.csv (Dữ liệu tấn công thô)
    df_sql_attack = pd.DataFrame(columns=['payload', 'label'])
    if os.path.exists(PATH_DATA_RAW):
        try:
            df_raw = pd.read_csv(PATH_DATA_RAW, names=['payload', 'label'], on_bad_lines='skip')
            # Lọc các mẫu nhãn 1
            df_sql_attack = df_raw[df_raw['label'].astype(str).str.contains('1')].copy()
            df_sql_attack['label'] = 1
            df_sql_attack['payload'] = df_sql_attack['payload'].apply(clean_text)
            df_sql_attack = df_sql_attack.sample(min(len(df_sql_attack), 20000))
            print(f"-> Load {len(df_sql_attack)} mẫu tấn công từ data.csv")
        except Exception as e:
            print(f"Lỗi data.csv: {e}")

    # 3) Xử lý nguồn CSIC (Dữ liệu thường)
    df_normal = pd.DataFrame(columns=['payload', 'label'])
    if os.path.exists(PATH_CSIC):
        try:
            df_csic = pd.read_csv(PATH_CSIC, low_memory=False)
            # Lấy Normal traffic và gộp context
            df_safe = df_csic[df_csic.iloc[:, -1].astype(str).str.contains('Normal', case=False)].copy()
            df_safe['payload'] = df_safe.iloc[:, 0].astype(str) + " " + df_safe.iloc[:, 1].astype(str)
            df_safe['label'] = 0
            df_safe['payload'] = df_safe['payload'].apply(clean_text)
            df_normal = df_safe.sample(min(len(df_safe), 20000))
            print(f"-> Load {len(df_normal)} mẫu bình thường từ CSIC")
        except Exception as e:
            print(f"Lỗi CSIC: {e}")

    # 4) Gộp và Xuất file
    df_final = pd.concat([df_gold, df_sql_attack, df_normal], ignore_index=True)
    
    # Shuffle dữ liệu để model học khách quan
    df_final = df_final.sample(frac=1).reset_index(drop=True)
    
    # Ép kiểu nhãn về int để train_model_v3 không bị lỗi ccast
    df_final['label'] = df_final['label'].astype(int)

    df_final.to_csv(PATH_OUTPUT, index=False)
    print("="*40)
    print(f"HOÀN TẤT: {len(df_final)} dòng sẵn sàng tại {PATH_OUTPUT}")
    print("Bây giờ bạn có thể chạy train_model_v3.py một cách an toàn.")

if __name__ == "__main__":
    load_and_process()