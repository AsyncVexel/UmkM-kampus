# Peta UMKM & Kampus Indonesia

Aplikasi peta digital interaktif berbasis **Python + Streamlit + Folium** untuk eksplorasi lokasi UMKM dan kampus. Proyek ini dilengkapi pencarian/filter, marker dan popup, clustering geografis **K-Means**, rekomendasi berbasis jarak/rating, grafik, ekspor CSV, validasi unggahan, serta pengujian otomatis.

> **Penting:** seluruh nama dan atribut pada `data/lokasi.csv` adalah data fiksi untuk demonstrasi. Koordinat hanya berada di sekitar kota terkait dan bukan alamat resmi. Ganti dengan data terverifikasi sebelum digunakan sebagai direktori publik.

## 1. Fitur

- **42 data contoh** (22 UMKM, 20 kampus) di **19 provinsi**.
- Peta Leaflet/OpenStreetMap melalui Folium dan `streamlit-folium`.
- Marker cluster, popup detail, tooltip, skala peta, legenda, dan titik acuan pengguna.
- Filter kata kunci, kategori, provinsi, dan rating minimum.
- **K-Means** untuk pengelompokan lokasi berdasarkan kedekatan geografis.
- Rekomendasi transparan berbasis rating, popularitas ulasan, dan jarak haversine.
- Detail lokasi serta tautan rute OpenStreetMap dari titik acuan.
- Grafik jumlah per kategori/provinsi, tabel, dan unduh hasil filter sebagai CSV.
- Unggah CSV pengguna dengan validasi skema, ID unik, koordinat, rating, dan ulasan.
- 17 pengujian otomatis: fungsi inti dan smoke test antarmuka.
- Tidak memerlukan API key, database, atau layanan AI berbayar.

## 2. Struktur proyek

```text
peta-umkm-kampus/
├── app.py                     # Antarmuka Streamlit dan pembuatan peta
├── peta_core.py               # Validasi, filter, haversine, rekomendasi, K-Means
├── data/
│   └── lokasi.csv             # 42 baris data demonstrasi
├── tests/
│   ├── test_core.py           # 14 unit test logika
│   └── test_app.py            # 3 smoke test UI
├── docs/
│   ├── LAPORAN_PROYEK.md      # Sumber laporan yang dapat diedit
│   ├── LAPORAN_PROYEK.docx    # Laporan siap dibuka/disunting
│   ├── PANDUAN_VIDEO.md       # Urutan segmen dan poin presentasi
│   └── LEMBAR_PENGUJIAN.md    # Checklist uji manual
├── scripts/
│   └── generate_report.py     # Membuat ulang DOCX dari Markdown
├── .streamlit/config.toml     # Tema dan konfigurasi server
├── requirements.txt           # Dependensi aplikasi/deployment
├── requirements-dev.txt       # Dependensi pengujian dan DOCX
├── pytest.ini
├── runtime.txt                # Python 3.11
├── .gitignore
└── LICENSE
```

## 3. Instalasi dan menjalankan secara lokal

### Prasyarat

- Python **3.10–3.12**; proyek diuji dengan Python **3.11**.
- Git (opsional untuk deployment).
- Koneksi internet saat instalasi dan saat memuat tile peta.

Cek versi Python:

```bash
python --version
```

Jika perintah `python` tidak tersedia di Linux/macOS, gunakan `python3` secara konsisten.

### Windows (PowerShell)

```powershell
cd peta-umkm-kampus
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

Jika aktivasi PowerShell diblokir, jalankan tanpa mengaktifkan environment:

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m streamlit run app.py
```

### macOS / Linux

```bash
cd peta-umkm-kampus
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

Buka **http://localhost:8501**. Hentikan server dengan `Ctrl+C`. Jika port sibuk:

```bash
streamlit run app.py --server.port 8502
```

## 4. Cara menggunakan dan skenario demonstrasi

1. **Kondisi awal:** metrik menunjukkan 42 lokasi; peta memuat marker berdasarkan empat cluster.
2. **Pencarian:** ketik `Bandung`; hasil menjadi dua lokasi. Hapus kata kunci untuk kembali.
3. **Filter kombinasi:** pilih kategori `UMKM`, provinsi `Jawa Barat`, rating minimum `4.5`, lalu cari `kopi`; hasilnya hanya `Kopi Lereng Bandung`.
4. **Rekomendasi:** pilih titik acuan Jakarta dan buka tab **Rekomendasi**. Bandingkan peringkat saat titik acuan diubah ke Jayapura.
5. **Clustering:** ubah jumlah cluster dari 4 menjadi 2 atau 6 dan amati warna marker. Label cluster adalah kelompok buatan model, bukan nama wilayah resmi.
6. **Detail:** klik marker atau pilih nama pada daftar detail. Tombol rute membuka OpenStreetMap di tab baru.
7. **Ekspor:** buka **Analisis & Data**, lalu unduh hasil filter.
8. **Unggah data:** pilih CSV dengan skema di bawah. CSV yang salah akan ditolak dan data bawaan tetap digunakan.

Catatan filter: multiselect kategori/provinsi yang dikosongkan berarti **tanpa batasan**, sehingga semua nilai pada dimensi tersebut diikutsertakan.

## 5. Format data CSV

File harus UTF-8, dipisahkan koma, dan memiliki kolom berikut. Kolom tambahan diperbolehkan dan akan tetap ditampilkan pada tabel.

| Kolom | Tipe | Aturan/contoh |
|---|---|---|
| `id` | teks | Wajib unik, contoh `UMK023` |
| `nama` | teks | Tidak kosong |
| `kategori` | teks | Umumnya `UMKM` atau `Kampus` |
| `jenis` | teks | Contoh `Kuliner`, `Perguruan Tinggi` |
| `kota` | teks | Tidak kosong |
| `provinsi` | teks | Tidak kosong |
| `latitude` | desimal | -90 sampai 90; gunakan titik desimal |
| `longitude` | desimal | -180 sampai 180; gunakan titik desimal |
| `alamat` | teks | Alamat yang boleh dipublikasikan |
| `rating` | desimal | 0 sampai 5 |
| `jumlah_ulasan` | bilangan | 0 atau lebih |
| `jam_buka` | teks | Contoh `08.00-17.00` |
| `deskripsi` | teks | Ringkasan singkat |

Contoh satu baris:

```csv
id,nama,kategori,jenis,kota,provinsi,latitude,longitude,alamat,rating,jumlah_ulasan,jam_buka,deskripsi
UMK023,Usaha Contoh Baru,UMKM,Kuliner,Bogor,Jawa Barat,-6.5950,106.7900,"Alamat contoh, Bogor",4.5,20,08.00-17.00,"Data latihan untuk unggah CSV"
```

Validasi cepat melalui Python:

```bash
python -c "import pandas as pd; from peta_core import validate_dataframe; d=pd.read_csv('data/lokasi.csv'); validate_dataframe(d); print(f'VALID: {len(d)} lokasi')"
```

Unggahan hanya disimpan selama sesi/browser dan **tidak ditulis permanen** ke file atau database.

## 6. Penjelasan fitur ML dan peta digital

### K-Means geografis

Latitude/longitude diproyeksikan secara equirectangular lokal ke satuan kilometer. K-Means (`random_state=42`, `n_init=10`) mengelompokkan lokasi menjadi `k` kelompok. Hasil bersifat deterministik untuk data dan `k` yang sama. Ini adalah **unsupervised learning**: tidak ada label jawaban yang dipelajari.

### Jarak dan rekomendasi

Jarak garis lurus dihitung dengan rumus haversine (radius bumi rata-rata). Skor rekomendasi:

```text
skor = 100 × (0,55 × rating/5
              + 0,15 × log(1+ulasan)/log(1+ulasan_maksimum)
              + 0,30 × exp(-jarak_km/250))
```

Jika seluruh ulasan bernilai nol, komponen popularitas dibuat nol. Skor adalah **heuristik edukatif**, bukan klaim kualitas objektif. Jarak bukan jarak tempuh jalan dan tidak memperhitungkan lalu lintas.

## 7. Pengujian

Pasang dependensi pengembangan lalu jalankan:

```bash
pip install -r requirements-dev.txt
pytest -q
python -m compileall -q app.py peta_core.py
```

Hasil yang telah diverifikasi pada proyek ini:

```text
17 passed in 2.70s
```

Cakupan: nol/simetri/vektor haversine, kewajaran Jakarta–Bandung, filter kombinasi dan case-insensitive, rekomendasi terurut dan batas jarak, input kosong, reproduktibilitas K-Means, jumlah cluster tidak valid, skema/ID/koordinat/rating tidak valid, kontrak data, render awal aplikasi, pencarian Bandung, dan hasil kosong.

Smoke test server manual:

```bash
streamlit run app.py --server.headless true --server.port 8501
# Di terminal lain:
curl http://localhost:8501/_stcore/health
# Hasil yang diharapkan: ok
```

Checklist uji manual tersedia di `docs/LEMBAR_PENGUJIAN.md`.

## 8. Deployment ke Streamlit Community Cloud

### A. Unggah ke GitHub

Buat repository kosong di GitHub, lalu dari folder proyek:

```bash
git init
git add .
git commit -m "Aplikasi peta UMKM dan kampus"
git branch -M main
git remote add origin https://github.com/USERNAME/NAMA_REPOSITORY.git
git push -u origin main
```

Ganti `USERNAME/NAMA_REPOSITORY`. Pastikan `.venv/` tidak ikut terunggah; `.gitignore` sudah mengaturnya. File `requirements.txt`, `app.py`, `data/lokasi.csv`, dan `runtime.txt` wajib berada di repository.

### B. Deploy

1. Masuk ke **https://share.streamlit.io/** menggunakan akun yang terhubung ke GitHub.
2. Pilih **Create app / New app** lalu **Deploy a public app from GitHub** (nama tombol dapat berbeda pada antarmuka terbaru).
3. Pilih repository, branch `main`, dan **main file path** `app.py`.
4. Pilih Python 3.11 jika diminta; `runtime.txt` sudah menyertakannya.
5. Klik **Deploy** dan tunggu instalasi dependensi selesai.
6. Buka URL `https://...streamlit.app`, lalu ulangi skenario pengujian utama.

Tidak ada `secrets.toml` yang dibutuhkan. Jangan mengunggah kredensial ke GitHub. Jika aplikasi tidur karena tidak digunakan, buka kembali URL dan pilih **Wake up** bila tampil.

### C. Memperbarui aplikasi

```bash
git add .
git commit -m "Perbarui fitur atau data"
git push
```

Streamlit Cloud umumnya memasang ulang perubahan dari branch yang dipilih. Gunakan **Manage app → Reboot** jika perlu memuat ulang proses.

## 9. Troubleshooting

| Masalah | Solusi |
|---|---|
| `python` tidak ditemukan | Gunakan `python3` atau `py -3.11` di Windows. |
| `ModuleNotFoundError` | Aktifkan `.venv`, lalu ulangi `pip install -r requirements.txt`. |
| Peta kosong | Periksa internet/firewall; tile OSM dimuat dari internet. Tabel tetap dapat diuji. |
| Error jumlah cluster | Jumlah cluster tidak boleh melebihi jumlah hasil filter; aplikasi sudah membatasi otomatis. |
| CSV ditolak | Samakan header, gunakan UTF-8/koma, ID unik, koordinat/rating valid. |
| Port sudah dipakai | Gunakan `--server.port 8502`. |
| Deployment gagal | Buka **Manage app → Logs**, pastikan path `app.py` dan dependensi benar. |
| Hasil upload hilang | Perilaku normal; unggahan berbasis sesi, bukan penyimpanan permanen. |

## 10. Batasan dan pengembangan lanjutan

- Data belum diverifikasi dan bukan direktori resmi.
- Tile peta membutuhkan internet dan mengikuti atribusi/ketentuan OpenStreetMap.
- Belum ada login, database, CRUD persisten, geocoding alamat, atau rute di dalam aplikasi.
- K-Means geografis bukan pembagian administrasi; proyeksi lokal adalah pendekatan sederhana untuk cakupan Indonesia.
- Skor rekomendasi dapat mengandung bias rating dan jumlah ulasan.
- Pengembangan berikutnya: SQLite/Supabase, formulir tambah data berizin, geocoding, filter radius, model berbasis preferensi pengguna, serta caching peta untuk dataset besar.

## 11. Dokumen pendukung

- Laporan siap edit: `docs/LAPORAN_PROYEK.docx`
- Sumber laporan: `docs/LAPORAN_PROYEK.md`
- Panduan video: `docs/PANDUAN_VIDEO.md`
- Checklist pengujian: `docs/LEMBAR_PENGUJIAN.md`

Untuk membuat ulang DOCX setelah mengubah Markdown:

```bash
pip install -r requirements-dev.txt
python scripts/generate_report.py
```

Buka DOCX dengan Microsoft Word atau LibreOffice, lengkapi identitas/bukti, lalu gunakan **Save As / Export as PDF** untuk menghasilkan PDF.

Lisensi kode: MIT. Tile peta © kontributor OpenStreetMap.
