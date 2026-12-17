EAS SPS — Physics-Informed Neural Network (PINN) Laboratory

Proyek ini dibuat untuk memenuhi tugas Evaluasi Akhir Semester (EAS) Sistem Pengolahan Sinyal (SPS) Semester Ganjil 2026/2027.

Identitas Kelompok

Kelompok 10 — Kelas 3C

Nama Anggota| NRP
Wisnu Istiawan| 2042251021
Muhammad Rifky Assyabani Asri| 2042251011
Kenya Yuriska Haryono Putri| 2042251077

Departemen Teknik Instrumentasi
Fakultas Vokasi
Institut Teknologi Sepuluh Nopember (ITS)

Deskripsi Proyek

EAS SPS PINN Laboratory merupakan aplikasi desktop berbasis Python, PyTorch, dan PySide6 yang dikembangkan untuk mengintegrasikan pengolahan sinyal digital, identifikasi sistem dinamik, serta estimasi konsentrasi gas menggunakan pendekatan Physics-Informed Neural Network (PINN).



Dataset

Dataset| Deskripsi| Penggunaan
UCI 322| Gas Sensor Array Under Dynamic Gas Mixtures| Bagian 1, 2, dan 3
UCI 308| Gas Sensor Array Under Flow Modulation| Bagian 1 dan 4
UCI 270| Gas Sensor Array Drift at Different Concentrations| Bagian Bonus

Seluruh dataset bersumber dari UCI Machine Learning Repository.

Tahapan Pengerjaan EAS

Bagian| Metode| Bobot
Bagian 1| Prapemrosesan dan Analisis Sinyal Digital| 20%
Bagian 2| P1 — Identifikasi Sistem dengan Simulasi Terdiferensiasi| 25%
Bagian 3| P2 — Inverse PINN untuk Estimasi Konsentrasi Gas| 30%
Bagian 4| P3 — Continuous-time PINN dengan Autograd| 25%
Bonus| Analisis Sensor Drift| +10 poin

Teknologi yang Digunakan

- Python
- PyTorch
- PySide6 (Qt)
- NumPy
- Pandas
- Matplotlib
- SciPy sebagai pembanding dan verifikasi
- LaTeX untuk penyusunan laporan

Cara Menjalankan Aplikasi

1. Unduh atau clone repository.
2. Masukkan ketiga ZIP dataset ke folder "data_archives".
3. Jalankan "START_EAS_PINN.bat".
4. Tentukan Run ID dan pilih mode Quick atau Full.
5. Jalankan Data Manager.
6. Jalankan Bagian 1 hingga Bagian 4 secara berurutan.
7. Jalankan Bagian Bonus apabila diperlukan.
8. Pilih Results & Export untuk menyimpan seluruh hasil eksperimen.

Mode Quick digunakan untuk pengujian awal, sedangkan mode Full digunakan untuk menjalankan konfigurasi eksperimen lengkap.

Output Eksperimen

Hasil pengolahan dan pelatihan disimpan secara otomatis, meliputi:

- "part1_metrics.json"
- "part2_metrics.json"
- "part3_results.json"
- "part4_results.json"
- "bonus_results.json"
- Grafik hasil eksperimen dalam format PNG dan PDF.
- Tabel hasil evaluasi dalam format CSV.
- Checkpoint model PyTorch.
- Laporan hasil eksperimen.

Catatan

Proyek ini dikembangkan untuk kepentingan akademik dalam memenuhi tugas Evaluasi Akhir Semester Sistem Pengolahan Sinyal. Hasil eksperimen, termasuk keterbatasan validasi frekuensi, pemodelan sensor, dan pendekatan eksploratif pada analisis drift, didokumentasikan sebagai bagian dari evaluasi penelitian.

---

Kelompok 10 | Teknik Instrumentasi 3C | Fakultas Vokasi | Institut Teknologi Sepuluh Nopember | 2026/2027
