# EAS SPS / PINN Laboratory

Aplikasi desktop PySide6 untuk mengolah sinyal sensor gas, menjalankan eksperimen PINN, dan meninjau grafik serta tabel hasil.

## Hasil eksperimen

| Run | Unduh dari `exports/` | Isi ZIP |
| --- | --- | --- |
| Full CO | [RUN_FULL_CO_RESULTS.zip](exports/RUN_FULL_CO_RESULTS.zip) | Empat berkas JSON utama, grafik, tabel, dan aset laporan |
| Quick CO | [RUN_QUICK_CO_RESULTS.zip](exports/RUN_QUICK_CO_RESULTS.zip) | Pratinjau dengan keluaran Bagian 1 dan 4 |

Hasil Full CO juga bisa ditinjau langsung di GitHub lewat [ringkasan JSON](runs/RUN_FULL_CO/final_summary.json), [grafik prediksi konsentrasi](runs/RUN_FULL_CO/report_assets/figures/fig07_concentration.png), dan [tabel R²](runs/RUN_FULL_CO/report_assets/tables/tab02_r2.csv). Keberadaan berkas hasil membantu pemeriksaan, sementara validasi ilmiah tetap mengikuti [dokumen tugas](docs/EAS_SPS_PINN_2026_2027.pdf).

## Menjalankan di Windows

1. Pasang Python 3.10 atau lebih baru (64-bit) serta [Git LFS](https://docs.github.com/en/repositories/working-with-files/managing-large-files/installing-git-large-file-storage).
2. Jalankan `git lfs install`, lalu clone repositori. Kalau sudah terlanjur clone, jalankan `git lfs pull` dari folder proyek untuk mengambil arsip di [`data_archives/`](data_archives/), cache numerik, dan arsip run yang disimpan dengan LFS.
3. Jalankan [`START_EAS_PINN.bat`](START_EAS_PINN.bat) setelah tiga ZIP dataset tersedia. Pada penggunaan pertama, launcher menyiapkan lingkungan Python dan memasang dependensi.
4. Buka **Ringkasan → Lokasi hasil → Pilih folder** bila ingin menyimpan eksperimen baru di folder lain. Pilih mode **Quick** dan klik **Periksa dataset** untuk memulai.

Di dalam folder yang di pilih, `runs/<runid>/` memuat hasil eksperimen, `exports/` memuat ZIP, dan `history/` memuat arsip hasil dari percobaan sebelumnya. Aplikasi mengingat pilihan folder di komputer masing-masing.

## Sumber dataset

Tiga arsip asli berasal dari UCI Machine Learning Repository dengan lisensi [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

- [UCI 322](https://archive.ics.uci.edu/dataset/322/gas%2Bsensor%2Barray%2Bunder%2Bdynamic%2Bgas%2Bmixtures), Jordi Fonollosa.
- [UCI 308](https://archive.ics.uci.edu/dataset/308/gas%2Bsensor%2Barray%2Bunder%2Bflow%2Bmodulation), Andrey Ziyatdinov dan Jordi Fonollosa.
- [UCI 270](https://archive.ics.uci.edu/dataset/270/gas%2Bsensor%2Barray%2Bdrift%2Bdataset%2Bat%2Bdifferent%2Bconcentrations), Alexander Vergara.

## Isi repositori

- [`eas_app/`](eas_app/) berisi aplikasi desktop, pengolahan sinyal, dan eksperimen PINN.
- [`docs/`](docs/) memuat dokumen tugas, dan [`report_template/`](report_template/) memuat templat LaTeX.
- [`tests/`](tests/) berisi uji DSP dan model fisika.
- [`examples/`](examples/) memuat contoh hasil Quick dan penjelasannya.
- [`runs/`](runs/) memuat keluaran setiap run, dan [`history/`](history/) memuat arsip percobaan lama.

Lihat [panduan proyek](README_PANDUAN.md) untuk perintah CLI, mode Full, dan pemecahan masalah.
