# Dashboard tiket pesawat (Streamlit)

Isi folder: `app.py` (aplikasinya), `data/flight_clean_slim.parquet` (data bersih, sekitar 4 MB), `requirements.txt`, `tiket_clean.py` (cara data dibersihkan).

## Cara 1: jalan di laptop masing-masing
    pip install -r requirements.txt
    streamlit run app.py
Browser terbuka di http://localhost:8501.

## Cara 2: satu link untuk seluruh kelompok (gratis, Streamlit Community Cloud)
1. Buat repositori GitHub, unggah seluruh isi folder ini (file data hanya sekitar 4 MB).
2. Buka share.streamlit.io, masuk dengan GitHub, pilih "New app", pilih repositori dan file `app.py`, lalu Deploy.
3. Bagikan link yang muncul. Secara bawaan siapa pun yang punya link bisa membukanya; kalau datanya tidak boleh terbuka, atur repositori dan aplikasinya menjadi privat dan undang anggota kelompok lewat email.

Catatan: pastikan klien mengizinkan data ini dibagikan sebelum mengunggahnya ke GitHub.

## Memperbarui data
Jalankan `tiket_clean.py` pada data baru, lalu ganti file parquet di folder `data/`.

## Google Colab
Colab cocok untuk analisis atau pembersihan data (`tiket_clean.py`), tetapi tidak untuk dashboard yang dibagikan dan kurang cocok untuk scraper Agoda, karena situs sering memblokir alamat IP server dan memunculkan verifikasi manusia. Scraper lebih aman dijalankan di laptop.
