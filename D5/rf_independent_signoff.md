# rf_independent_signoff.md - A4-D5 penerimaan RF (terpisah dari rilis digital)

Owner: Arraudha Fazya Ramadhani | Work package: A4-D5 | Revision: 1.0 | Reviewer: F4 | Tanggal: 2026-12-04

| Tier | Status |
|---|---|
| MODEL | DITERIMA BERSYARAT (Python + ngspice-47 D2/D3; TX medan kuat GAGAL, isu #7) |
| RTL-SIM | TIDAK ADA (RTL pengganti Python) |
| FPGA | NOT TESTED |
| RF-PHYSICAL | NOT TESTED |

## 1. Penerimaan RF (terpisah dari digital)

Rilis digital (RTL R1-R4, firmware F1-F4) BUKAN bagian dokumen ini. Dokumen ini hanya menyatakan status sisi RF/analog.

| Kebutuhan RF | Bukti | Tier | Keputusan |
|---|---|---|---|
| Antena resonan 13.56 MHz, bisa di-retune | d2_a1_calc, a1_uncertainty | MODEL | DITERIMA di MODEL |
| Tegangan pin <= batas, limiter bekerja | fpga_io_check, clamp transient (ngspice 3.355 V maks) | MODEL | DITERIMA di MODEL |
| RX membaca REQA/ANTICOLL/SELECT | D3 rx_sweep, D5 matriks | MODEL | DITERIMA di MODEL |
| TX: ATQA/UID/SAK terbaca, FDT dalam batas, medan lemah | D3 tx_afe_timing (dengan kompensasi), ngspice D3 | MODEL | DITERIMA BERSYARAT (butuh kompensasi FDT di RTL) |
| TX di medan kuat | ngspice D2 tx01, ngspice D3 | MODEL | DITOLAK di MODEL (kedalaman 0.7-4.9%, isu #7) |
| Saklar OFF saat konfigurasi/reset | D2/D3/D4 | MODEL | DITERIMA di MODEL |
| Semua kebutuhan di FPGA | - | FPGA | NOT TESTED |
| Semua kebutuhan di RF fisik (RC522) | - | RF-PHYSICAL | NOT TESTED |

Pernyataan: sisi RF DITERIMA pada tier MODEL saja, untuk medan lemah. TX di medan kuat DITOLAK di MODEL (isu #7). Tidak ada klaim FPGA atau RF-PHYSICAL.

## 2. Batas yang masih ada

1. Tidak ada hardware: semua bukti adalah simulasi.
2. RTL/firmware pengganti dibuat oleh pemilik analog; independensi terbatas.
3. Angka protokol (lebar pause, FDT, aturan Miller/Manchester) versi belajar; belum dicek ke ISO.
4. Nilai ASUMSI: L coil, Cpar, Q coil, Rmod, pull-up internal FPGA, batas pin.
5. ngspice D2/D3 sudah dijalankan dan cocok dengan Python (cek independen kedua: simulator berbeda, hasil sama). Satu prediksi gagal: TX medan kuat (isu #7).
6. ngspice hanya menjalankan noise 0-10%; matriks noise 20-30% masih dari Python saja.

## 3. Fault wajib: kalibrasi/timestamp tidak cocok

Ditangkap pengecek metadata di D2 (OR-13, OR-14), D3 (FL-12, FL-13), D4 (jam PC vs FPGA, selisih 3 s). Kontrol bersih selalu lolos.

## 4. Diagnosis fault yang belum pernah dilihat

Alat: `d5_unseen_practice.py` (10 fault rahasia, termasuk 1 kontrol tanpa fault). Hasil latihan owner:

| Kode | Diagnosis owner (sebelum --reveal) | Benar? |
|---|---|---|
| | | |
| | | |
| | | |

## 5. Tanda tangan

RF owner: ________ | Reviewer F4: ________ | Verdict: ________
