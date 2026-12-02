# Ruang Tidur — Sistem Pakar Fuzzy

Aplikasi Python + Streamlit untuk rencana penelitian Kelompok 6 / R7M:
**Sistem Pakar Penentuan Tingkat Kualitas Tidur Mahasiswa Menggunakan Metode Logika Fuzzy**.

## Menjalankan lokal

Gunakan Python 3.13. Jalankan terminal dari folder proyek:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m streamlit run app.py
```

Buka alamat lokal yang ditampilkan Streamlit (biasanya http://localhost:8501).
Di macOS/Linux, ganti path executable virtual environment menjadi `.venv/bin/python`.

## Deploy ke Streamlit Community Cloud

1. Buat repository GitHub dan unggah **isi folder ini** ke root repository. Pastikan `app.py`, `fuzzy.py`, `requirements.txt`, serta `.streamlit/config.toml` ikut diunggah. Jangan mengunggah `.venv`, cache Python, atau data pribadi.
2. Masuk ke https://share.streamlit.io menggunakan akun yang dapat mengakses repository.
3. Klik **Create app**, pilih repository dan branch yang digunakan.
4. Atur **Main file path** menjadi `app.py`. Di **Advanced settings**, pilih Python **3.13**.
5. Klik **Deploy**. Setelah berhasil, Streamlit memberi URL aplikasi `.streamlit.app`.

Tidak membutuhkan API key, secrets, database, atau paket sistem tambahan.
Jika mengunggah proyek sebagai subfolder, sesuaikan Main file path dan simpan requirements berdekatan dengan app.py.
Panduan resmi: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy
Dependensi: https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/app-dependencies

## Fitur

- Kuesioner empat variabel: durasi tidur, latensi tidur, terbangun malam, dan gangguan/kantuk siang.
- Skor 0–100 serta kategori baik/sedang/buruk.
- Jejak fuzzifikasi, aturan aktif, dan defuzzifikasi.
- Grafik himpunan keanggotaan, 81 aturan lengkap, ekspor CSV aturan, laporan PDF siap cetak, dan JSON hasil.
- Klik **Analisis kualitas tidur**, lalu **Unduh hasil (PDF)**. PDF mengikuti input terakhir yang dikirim dan memuat ringkasan, jawaban, fuzzifikasi, aturan aktif, serta perhitungan akhir. PDF dibuat di memori tanpa menyimpan jawaban ke berkas server.
- Hasil hanya berada dalam sesi; tidak meminta nama/NPM dan tidak menyimpan jawaban ke database.

## Rancangan model dan batas penggunaan

**Ini prototipe akademik, bukan instrumen klinis tervalidasi, diagnosis, atau implementasi skor PSQI.**
PDF menetapkan topik, empat variabel, dan kategori, tetapi belum menetapkan jenis inferensi, nilai himpunan, bobot, aturan numerik, periode kuesioner, atau ambang kategori. Seluruh angka berikut merupakan **asumsi implementasi awal** yang perlu ditinjau pakar; jangan mengklaim akurasi klinis atau sumber literatur untuk parameter ini.

Sugeno orde nol, AND minimum, keluaran rata-rata tertimbang. Setiap variabel memiliki 3 himpunan sehingga terdapat 3⁴ = 81 aturan. Semua fungsi trapesium dan domain ada di `fuzzy.py`, konstanta `VARIABLES`.

| Variabel | Domain | Bobot | Himpunan dan keparahan |
| --- | --- | --- | --- |
| Durasi | 0–14 jam | 0.35 | Pendek=2, Cukup=0, Panjang=1 |
| Latensi | 0–120 menit | 0.25 | Cepat=0, Sedang=1, Lama=2 |
| Terbangun | 0–10 kali/malam | 0.20 | Jarang=0, Sedang=1, Sering=2 |
| Kantuk | 0–10 | 0.20 | Ringan=0, Sedang=1, Berat=2 |

Input menggunakan rata-rata tujuh hari terakhir. Kantuk 0 berarti tidak mengganggu aktivitas, 5 cukup mengganggu, 10 sangat mengganggu. Rentang input adalah batas aplikasi, bukan batas fisiologis universal.

Konsekuen setiap aturan: `z = 100 - 50 * sum(bobot * keparahan)`.
Kekuatan aturan: `alpha = min(derajat keanggotaan empat anteseden)`.
Skor akhir: `sum(alpha * z) / sum(alpha)`.
Kategori: Buruk `< 40`, Sedang `40 <= skor < 70`, Baik `>= 70`.
Kategori menggunakan nilai penuh sebelum pembulatan tampilan.

Contoh perhitungan: durasi 6 jam, latensi 10 menit, terbangun 0, kantuk 0 mengaktifkan dua aturan dengan alpha 0.5 dan konsekuen 65 serta 100. Hasil `(0.5*65 + 0.5*100) / 1 = 82.5`, kategori Baik menurut model ini.

Sebelum digunakan untuk penelitian akhir: minta persetujuan pakar terhadap tiap parameter dan aturan, tentukan protokol penilaian pembanding, lalu uji dengan data berlabel. Implementasi ini belum mengukur akurasi karena belum tersedia dataset pembanding.

## Pengujian

```powershell
python -m unittest discover -v
```

Pengujian mencakup contoh hitung manual, batas kategori, input tidak valid, cakupan kombinasi titik batas/tengah himpunan, serta interaksi form dan navigasi melalui Streamlit AppTest. Pengujian teknis tidak membuktikan validitas klinis.

## Struktur

- `app.py`: antarmuka dan ekspor.
- `fuzzy.py`: model terpisah dari antarmuka.
- `pdf_report.py`: pembuat laporan PDF A4 dengan nomor halaman.
- `test_fuzzy.py`, `test_app.py`: pengujian.
- `.streamlit/config.toml`: tema dan konfigurasi.
- `requirements.txt`: versi dependensi.

Referensi dari PDF tersedia pada halaman Tentang penelitian. Kutipan tersebut adalah referensi awal, belum menjadi dasar kalibrasi parameter aplikasi.
