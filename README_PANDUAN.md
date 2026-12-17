# EAS SPS 2026/2027 — PINN Laboratory (Native Desktop)

**Aplikasi desktop PySide6, Python/PyTorch, TANPA Streamlit / localhost.**

## 0. Berkas dan status implementasi

- Aplikasi membaca tiga arsip ZIP asli langsung dari `data_archives/`: [UCI 322](https://archive.ics.uci.edu/dataset/322/gas%2Bsensor%2Barray%2Bunder%2Bdynamic%2Bgas%2Bmixtures), [UCI 308](https://archive.ics.uci.edu/dataset/308/gas%2Bsensor%2Barray%2Bunder%2Bflow%2Bmodulation), dan [UCI 270](https://archive.ics.uci.edu/dataset/270/gas%2Bsensor%2Barray%2Bdrift%2Bdataset%2Bat%2Bdifferent%2Bconcentrations). Jika clone belum memuat arsipnya, unduh tiga ZIP dari UCI, pertahankan nama arsip asli, lalu taruh di folder itu tanpa diekstrak.
- GUI mengikuti nomor **Bagian 1.1–1.6, 2.1–2.5, 3.1–3.6, 4.1–4.6, B1–B3** di PDF.
- Proses utama Python, PyTorch, NumPy; algoritma DSP dibuat sendiri, SciPy hanya verifikasi Bagian 1.3.
- Per-subbagian: `runs/<runid>/partN/<nomor>_.../metrics.json`, grafik PNG dan PDF, tabel CSV.
- Per-bagian: `part1_metrics.json`, `part2_metrics.json`, `part3_results.json`, `part4_results.json`.
- Final: `run_manifest.json`, `final_summary.json`, `report_assets/`, `exports/<runid>_RESULTS.zip`.
- **Status numerik**: mode **QUICK** berhasil diuji pada data nyata sampai ke PINN dan bonus. Mode **FULL** menggunakan seluruh dataset dan konfigurasi yang diperintahkan namun belum diuji end-to-end dalam lingkungan pengemasan. Pastikan diuji dan ditinjau sebelum dikumpulkan.

## 1. Windows: cara paling mudah

1. **Ekstrak ZIP proyek atau clone repositorinya**. Letakkan tiga arsip dataset di `data_archives/` jika belum tersedia.
2. Pastikan Python **3.10+ 64-bit**, internet saat instalasi, dan tersedia RAM/disk memadai (UCI 322 >1.2 GB setelah dekompresi).
3. **Double-click `START_EAS_PINN.bat`**. Jika pertama kali, program menjalankan `setup_windows.bat` untuk memasang paket PySide6, PyTorch, dll.
4. Tunggu instalasi selesai, lalu klik `START_EAS_PINN.bat` lagi bila aplikasi tidak otomatis terbuka setelah penginstalan.
5. Pilih `Run ID`, `Mode` (Quick/Full), dan `CO`/`methane` di sisi kiri.
6. Buka **Data Manager**, tekan **Jalankan Langkah**. Lanjut Bagian 1.1 → 1.6 → Bagian 2 → Bagian 3 → Bagian 4 → Bonus (opsional).
7. Gunakan **Galeri Grafik**, **JSON & CSV**, dan **Results & Export**.
8. Jika tidak muncul GUI, jalankan `START_WITH_LOG.bat` untuk melihat traceback.

Di **Ringkasan → Lokasi hasil → Pilih folder**, pilih folder penyimpanan. Aplikasi menyimpan pilihan ini di pengaturan lokal. Hasil eksperimen masuk ke `runs/<runid>/`, ZIP ke `exports/`, dan hasil lama yang diarsipkan saat pengulangan ke `history/` di dalam folder tersebut. Pilihan awal adalah folder aplikasi. Berkas lama tetap di folder asal, dan aplikasi menampilkan hasil dari folder yang sedang dipilih.

**Tidak ada localhost.** PySide6 membuka jendela desktop native. Python & PyTorch tetap dibutuhkan jika menjalankan skrip, sedangkan EXE dapat dibuat menggunakan `build_exe_windows.bat` di Windows. File EXE Windows belum disertakan dan tidak diklaim sudah di-build/teruji.

## 2. Penjelasan mode Quick vs Full

| Aspek | Quick (untuk coba tombol & cek output) | Full (untuk eksperimen EAS) |
|--|--|--|
| UCI322 | Prefiks sampai 3400 s, train/test diperpendek | Seluruh file terpilih, pemisahan train [1200,24000) dan test >=24000 |
| P1 | 60 epoch + ablation 25 epoch | 320 epoch + ablation 120 epoch |
| P2 | 3 fraksi × 2 λ × 1 seed = **6** konfigurasi | 3 fraksi × 5 λ × 3 seed = **45** konfigurasi |
| P3 | 1 eksperimen UCI308, 60 epoch | 3 eksperimen berbeda kelas, 350 epoch |
| Kegunaan | Pratinjau, debugging, belajar | Evaluasi ilmiah; tetap perlu pemeriksaan dan validasi |

**JANGAN memakai metrik Quick seolah hasil final full.** Buat `Run ID` terpisah saat mengganti mode/dataset.

## 3. Perintah untuk dosen (wajib bisa dijalankan ulang tanpa GUI)

Dari direktori proyek dengan virtual environment aktif:

```bash
python -m eas_app.cli --part audit --mode quick
python -m eas_app.cli --part 1 --mode full --gas CO
python -m eas_app.cli --part 2 --mode full --gas CO
python -m eas_app.cli --part 3 --mode full --gas CO
python -m eas_app.cli --part 4 --mode full --gas CO
python -m eas_app.cli --part bonus --mode full --gas CO
python -m eas_app.cli --part export --mode full --gas CO
```

Menjalankan sublangkah, contoh:

```bash
python -m eas_app.cli --part 1 --step 1.2 --mode quick
python -m eas_app.cli --part 4 --step 4.1 --mode quick
python -m eas_app.cli --part all --mode quick
```

Perhatikan: Bagian 2.1–2.5, 3.1–3.6, 4.2–4.6 dijalankan sebagai **proses terpadu yang saling bergantung**, tetapi hasilnya dipecah menjadi file per subbagian. Tidak dilakukan re-training ketika hanya ingin membuka hasil yang sudah ada.

## 4. Format output PDF (Lampiran A)

- `part1_metrics.json`: rangkuman audit dan hasil 1.1–1.6, skema rinci tidak diberikan di Lampiran A.
- `part2_metrics.json`: `channels`, `r2_train`, `r2_test`, `tau_up`, `tau_down`, `beta`, `ablation`.
- `part3_results.json`: key `<frac>_<lambda>` berisi `rmse_ppm`, `r2`, `lag_s`, `seeds`; `physics_only`.
- `part4_results.json`: key per label sampel berisi `tau` 16 kanal, `K` 16 kanal, `fb`, `ratio_measured`, `ratio_theory`.
- Hasil eksperimen punya `metrics.json` dan CSV/PNG/PDF terpisah, tidak saling menimpa.
- Ekspor akhir otomatis ada di `exports/` dan dapat dimasukkan ke laporan IEEE.

## 5. Hal yang WAJIB diperiksa sebelum penilaian

1. PDF merujuk **kit starter resmi** (`eas_data.py`, `eas_physics.py`, `eas_pinn.py`) yang **tidak dilampirkan** dalam tiga dataset. Kami menyediakan implementasi sendiri dan *tidak bisa menjamin kecocokan tanda tangan fungsi* dengan kit resmi sampai kit dosen diberikan. Cocokkan bila dosen memakai pengimpor otomatis.
2. **FULL** pada pemrosesan UCI322 4.2 juta baris dan 45 pelatihan dapat membutuhkan RAM, disk dan waktu besar. Mulai dari QUICK dahulu.
3. Bagian 1.5 memakai pencocokan model orde satu berbasis pencarian grid pada transisi dan menaksir tunda korelasi. Tinjau kesesuaian definisi kenaikan/penurunan, khususnya efek chamber.
4. Bagian 1.6 merekonstruksi fitur `Alf/Ahf` dengan pendekatan peak-to-peak per siklus. Tidak ada spesifikasi lengkap penyelarasan segmen fitur asli di PDF, sehingga **perbedaan terhadap `features.csv` dapat terjadi**; jangan mengklaim reproduksi eksak.
5. P2 memakai setpoint yang tersedia sebagai **referensi konsentrasi**; konsentrasi aktual di chamber tidak diukur. Jelaskan selisih dinamisnya.
6. Pada bonus UCI270, decoder regresi plus *unlabeled median shift* merupakan **baseline eksplorasi**, belum model decoder fisika per-sensor lengkap dengan δ_s(b) yang dipelajari secara ketat. Jangan klaim bonus sepenuhnya sesuai kriteria tanpa menyempurnakan model tersebut.
7. Evaluasi, diskusi fisika, kualitas model, dan argumentasi kegagalan harus ditulis oleh kelompok berdasarkan angka asli. Tidak ada angka laporan fiktif.
8. Dataset UCI270 berisi fitur ringkasan, bukan deret waktu mentah; EMA τ ditulis dalam satuan periode sampling Ts, bukan mengasumsikan waktu fisik yang tidak diketahui.
9. PDF mensyaratkan laporan IEEE dua kolom maksimal 12 halaman (di luar lampiran), presentasi 10+5 menit, dan **deklarasi penggunaan AI**.

## 6. Membuat aplikasi .exe (opsional)

Klik `build_exe_windows.bat` di Windows. Setelah berhasil, file berada di `dist/EAS_SPS_PINN/EAS_SPS_PINN.exe`. Satu folder penuh diperlukan: `data_archives/` disalin di sebelah EXE; dataset tidak dipaksa masuk ke executable berukuran sangat besar. PyInstaller dan PyTorch mungkin membuat build berukuran gigabita. **Belum diuji di Windows dalam lingkungan penyusunan ZIP ini.**

## 7. Troubleshooting

- `ModuleNotFoundError`: jalankan `setup_windows.bat` (atau `python -m pip install -r requirements.txt`).
- `Dataset not found`: pastikan ketiga ZIP di `data_archives/` (namanya jangan diubah).
- `OutOfMemoryError`: gunakan QUICK dahulu, tutup aplikasi berat lain; komputer 16 GB RAM atau lebih disarankan untuk FULL UCI322.
- `JSON missing`: subbagian gagal/belum dijalankan; buka tab Log.
- `Full run appears stuck`: cek proses CPU di Task Manager. PINN FULL melatih banyak konfigurasi, tidak instan.
- Run lain menimpa hasil: ganti Run ID; aplikasi melindungi perubahan mode/gas dengan Run ID sama.

Dataset dan sumber tugas tercantum di `docs/`, plus direktori `report_template/` untuk Overleaf.
