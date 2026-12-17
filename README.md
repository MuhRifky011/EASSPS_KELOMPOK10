# EAS SPS — Physics-Informed Neural Network (PINN) Laboratory

## Identitas Kelompok

**Evaluasi Akhir Semester (EAS)**  
**Mata Kuliah: Sistem Pengolahan Sinyal (SPS)**  
**Semester Ganjil 2026/2027**

### Kelompok 10 — Kelas 3C

| No. | Nama Anggota | NRP |
|:---:|---|---|
| 1 | Wisnu Istiawan | 2042251021 |
| 2 | Muhammad Rifky Assyabani Asri | 2042251011 |
| 3 | Kenya Yuriska Haryono Putri | 2042251077 |

**Dosen Pengampu:** Ahmad Radhy, S.Si., M.Si.

**Departemen Teknik Instrumentasi**  
**Fakultas Vokasi**  
**Institut Teknologi Sepuluh Nopember (ITS)**

---

## Deskripsi Proyek

Proyek ini dikembangkan untuk memenuhi tugas Evaluasi Akhir Semester (EAS) mata kuliah Sistem Pengolahan Sinyal dengan mengimplementasikan Physics-Informed Neural Network (PINN) pada data larik sensor gas.

Sistem dikembangkan dalam bentuk aplikasi desktop menggunakan Python, PyTorch, dan PySide6 untuk mengintegrasikan prapemrosesan sinyal, identifikasi sistem dinamik, estimasi konsentrasi gas, pelatihan model, serta evaluasi hasil eksperimen.

Seluruh tahapan dapat dijalankan melalui antarmuka aplikasi tanpa perlu menjalankan setiap program secara manual melalui terminal.

---

## Dataset

| Dataset | Deskripsi | Penggunaan |
|---|---|---|
| UCI 322 | Gas Sensor Array Under Dynamic Gas Mixtures | Bagian 1, 2, dan 3 |
| UCI 308 | Gas Sensor Array Under Flow Modulation | Bagian 1 dan 4 |
| UCI 270 | Gas Sensor Array Drift at Different Concentrations | Bonus |

### Sumber Dataset

- [UCI 322 — Dynamic Gas Mixtures](https://doi.org/10.24432/C5WP4C)
- [UCI 308 — Flow Modulation](https://doi.org/10.24432/C5BG7G)
- [UCI 270 — Sensor Drift](https://doi.org/10.24432/C5MK6M)

---

## Tahapan Pengerjaan EAS

### Bagian 1 — Prapemrosesan dan Analisis Sinyal (20%)

- 1.1 Interpolasi grid seragam 100 Hz
- 1.2 Welch Power Spectral Density
- 1.3 FIR Anti-Aliasing dan Desimasi
- 1.4 Savitzky–Golay Derivative
- 1.5 Step Response dan Cross-Correlation
- 1.6 UCI 308 Spectral Analysis

### Bagian 2 — P1: Identifikasi Sistem (25%)

- Pemodelan chamber dan sensor MOX
- Multiple Shooting
- Identifikasi parameter fisika
- Evaluasi R² train dan test
- Eksperimen ablasi
- Measured vs Simulated Response

### Bagian 3 — P2: Inverse PINN (30%)

- Estimasi konsentrasi CO dan etilena
- Physics-Informed Loss Function
- Grid 45 konfigurasi pelatihan
- Physics-only dan Data-only Baseline
- Evaluasi RMSE, R², dan Time Lag
- Heatmap dan visualisasi prediksi

### Bagian 4 — P3: Continuous-Time PINN (25%)

- Preprocessing UCI 308 pada 5 Hz
- Fourier Neural Network
- PyTorch Autograd
- Identifikasi masukan laten
- Validasi domain frekuensi
- Evaluasi stabilitas tiga sampel

### Bonus — Sensor Drift (+10)

- Analisis Exponential Moving Average (EMA)
- Regresi konsentrasi
- Analisis drift antar-batch
- Evaluasi RMSE relatif
