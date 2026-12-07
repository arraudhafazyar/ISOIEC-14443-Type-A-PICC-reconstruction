# instrument_log.md - A4-D4 log alat, waktu, dan bukti

Owner: Arraudha Fazya Ramadhani | Work package: A4-D4 | Revision: 0.1 | Reviewer: F4 | Tanggal: 2026-12-04
Berkas: `d4_run.py` -> `instrument_log.csv` (daftar berkas + hash SHA-256 + lingkungan + tier).

| Tier | Status di D4 |
|---|---|
| MODEL | ADA (Python + ngspice-47 D2/D3, dijalankan 2026-12-07) |
| RTL-SIM | TIDAK ADA (RTL R1/R2 tidak tersedia; D3 memakai pengganti Python) |
| FPGA | NOT TESTED (tidak ada board) |
| RF-PHYSICAL | NOT TESTED (tidak ada hardware) |

Instruksi kartu: simpan setup alat, timestamp, identitas board, capture, dan kasus kontrol; bedakan bukti fisik dan simulasi.

## 1. Lingkungan

| Item | Nilai |
|---|---|
| Alat simulasi | Python 3 (Windows), ngspice-47 di iic-osic-tools (Ubuntu) untuk netlist D2/D3 |
| Alat ukur fisik | tidak ada |
| Board / identitas | tidak ada (tanpa hardware) |
| Sumber jam | jam PC |
| Kalibrasi | n/a (simulasi) |

`instrument_log.csv` mencatat setiap berkas bukti dengan hash SHA-256 (16 karakter pertama). Kalau berkas diubah, hash berubah, jadi reviewer bisa memastikan bukti tidak diedit setelah dicatat.

## 2. Pemisahan bukti fisik vs simulasi

| Bukti | Jenis |
|---|---|
| Semua hasil D1-D4 | SIMULASI (MODEL) |
| Hasil ngspice D2 (ac_*.txt, a2_rx*.txt, a2_sel00.txt, a3_tx*.txt, d2_ngspice_compare.csv) | SIMULASI (MODEL), ngspice-47, 2026-12-07, Ubuntu |
| Hasil ngspice D3 (d3_rx_out.txt, d3_tx_weak.txt, d3_tx_strong.txt, d3_ngspice_result.csv) | SIMULASI (MODEL), ngspice-47, 2026-12-07 |
| Capture di rx/tx_capture_compare.csv | TIRUAN dari model, ditandai "model (tiruan capture)" |
| Capture FPGA / RF | belum ada; kolom fpga dan rf_physical = NOT TESTED |

## 3. Fault wajib: timestamp/kalibrasi tidak cocok, tangkap dari metadata

Injeksi: dua log tes yang sama dengan selisih 3 s dan sumber jam berbeda (PC vs FPGA). Hasil: DITOLAK pengecek metadata ("selisih timestamp 3.0 s > 1.0 s; sumber jam berbeda"). Kontrol (log bersih) lolos.

## 4. Lab bawaan

`python labs/python/yekvo_lab.py` (CRC/FIFO): jalankan sendiri dan catat hasilnya di sini. Hasil yang diharapkan: `SELECT: 93 70 04 A2 B3 C4 D1 2F 60 VALID: True`.
Hasil kamu: (isi)

## 5. Verdict reviewer

F4: (diisi F4)
