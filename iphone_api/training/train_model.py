import pickle
import sqlite3
from pathlib import Path
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.multioutput import MultiOutputRegressor
from xgboost import XGBRegressor

EXCEL_PATH = Path('training/data harga iphone 11-17.xlsx')

print("1. Membaca dataset Excel...")
df = pd.read_excel(EXCEL_PATH, sheet_name='Data Harga iPhone')

# Bersihkan kolom Sisa Garansi (bln): ubah '-' menjadi 0
df['Sisa Garansi (bln)'] = (
    pd.to_numeric(df['Sisa Garansi (bln)'].replace('-', 0), errors='coerce')
    .fillna(0)
    .astype(int)
)

# 8 Fitur Input (X) dan 3 Target Output (y) sesuai kolom Excel
features = [
    'Model', 'Seri', 'Storage', 'Battery Health (%)',
    'Kondisi Fisik', 'Kelengkapan', 'Status Garansi', 'Sisa Garansi (bln)'
]
targets = ['Harga Min (Rp)', 'Estimasi Harga (Rp)', 'Harga Max (Rp)']

X = df[features]
y = df[targets]

# Praproses: OneHotEncoder untuk teks, StandardScaler untuk angka
preprocessor = ColumnTransformer(
    transformers=[
        ('cat', OneHotEncoder(handle_unknown='ignore'), [
            'Model', 'Seri', 'Storage', 'Kondisi Fisik', 'Kelengkapan', 'Status Garansi'
        ]),
        ('num', StandardScaler(), ['Battery Health (%)', 'Sisa Garansi (bln)'])
    ]
)

# Gabungkan ke dalam Pipeline dengan MultiOutputRegressor XGBoost
pipeline = Pipeline([
    ('preprocessor', preprocessor),
    ('model', MultiOutputRegressor(
        XGBRegressor(n_estimators=150, learning_rate=0.1, max_depth=6, random_state=42)
    ))
])

print("2. Melatih model XGBoost dengan 2.000 data...")
pipeline.fit(X, y)

# Simpan model ke folder models/iphone_xgb.pkl
Path('models').mkdir(exist_ok=True)
with open('models/iphone_xgb.pkl', 'wb') as f:
    pickle.dump(pipeline, f)
print("   -> Model berhasil disimpan di models/iphone_xgb.pkl")

# Simpan 2.000 data Excel ke dalam Database SQLite (prediksi_iphone.db)
print("3. Menyambungkan dan menyalin dataset Excel ke Database SQLite...")
conn = sqlite3.connect('prediksi_iphone.db')
df_db = df.rename(columns={
    'No': 'no',
    'Model': 'model',
    'Seri': 'seri',
    'Storage': 'storage',
    'Battery Health (%)': 'battery_health',
    'Kondisi Fisik': 'kondisi_fisik',
    'Kelengkapan': 'kelengkapan',
    'Status Garansi': 'status_garansi',
    'Sisa Garansi (bln)': 'sisa_garansi',
    'Harga Min (Rp)': 'harga_min',
    'Estimasi Harga (Rp)': 'estimasi_harga',
    'Harga Max (Rp)': 'harga_max'
})
df_db.to_sql('dataset_iphone', conn, if_exists='replace', index=False)
conn.close()
print("Selesai! Model XGBoost dan Database SQLite siap digunakan.")