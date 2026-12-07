# fpga_io_safety_check.md - A1-D4 keamanan pin FPGA

Owner: Arraudha Fazya Ramadhani | Work package: A1-D4 | Revision: 0.1 | Reviewer: R4 | Tanggal: 2026-12-04
Berkas: `d4_run.py` -> `fpga_io_check.csv`. Batas pin: ASUMSI LVCMOS33 (-0.3..3.6 V, LOW <= 0.8 V, HIGH >= 2.0 V); wajib dicek dengan datasheet FPGA.

| Tier | Status di D4 |
|---|---|
| MODEL | ADA (Python + ngspice-47 D2/D3, dijalankan 2026-12-07) |
| RTL-SIM | TIDAK ADA (RTL R1/R2 tidak tersedia; D3 memakai pengganti Python) |
| FPGA | NOT TESTED (tidak ada board) |
| RF-PHYSICAL | NOT TESTED (tidak ada hardware) |

Instruksi kartu: verifikasi pinout FPGA aman; jalankan tes fisik kalau siap; kalau tidak, tunjukkan transfer perilaku dengan label lengkap. Hardware tidak ada, jadi dipakai jalur kedua.

## 1. Transfer perilaku dari antena ke pin (berlabel)

| Tahap | Sinyal | Rentang | Sumber | Tier |
|---|---|---|---|---|
| Antena (tanpa limiter) | sinus 13.56 MHz | 38-191 Vpk | d1_models.py | MODEL |
| Setelah clamp (TP2) | sinus terpotong | +-3.3 V (ngspice: 3.27 V di 2.5 Vpk, 3.355 V di 12.7 Vpk) | d2_a1_calc.py, a1_antenna_d2.cir | MODEL |
| Detektor + filter (TP3) | amplop | 0 - sekitar 2.2 V | afe_rx_model.py | MODEL |
| Comparator -> pin RX (IF-4) | digital | 0 / 3.3 V (pull-up) | afe_rx_model.py, D3 | MODEL |
| Pin TX FPGA -> gerbang AND (IF-5) | digital | 0 / 3.3 V; 0.60 V maks saat konfigurasi | load_mod_model.py | MODEL |
| PLL -> pin CLK (IF-6) | clock | 0 / 3.3 V | referensi OpenPICC (SN74LVC1G17) | REFERENSI |

## 2. Hasil cek IO

| Pin | Kasus | Rentang | Hasil |
|---|---|---|---|
| rx_pause_n | normal | 0..3.3 V | AMAN |
| rx_pause_n | FAULT pull-up 5 V | 0..5.0 V | MELANGGAR |
| rx_pause_n | FAULT limiter putus | 0..3.3 V | AMAN di pin, tetapi comparator/AFE rusak |
| rx_pause_n | FAULT detuning C+20% (wajib A1) | 0..3.3 V | AMAN |
| TX_EN/LOAD1/LOAD2 | saat konfigurasi, pull-up internal 10 kohm | 0..0.60 V | AMAN (LOW pasti, pull-down 2.2 kohm) |
| TX_EN/LOAD1/LOAD2 | normal | 0..3.3 V | AMAN |
| clk_carrier | normal | 0..3.3 V | AMAN |
| node antena | FAULT RF langsung ke pin | -191..191 V | MELANGGAR (dilarang) |

## 3. Fault wajib: detuning C+20%

Prediksi (D1/D2): f0 turun 8.7%, amplitudo di carrier tinggal 31% (Q 15). Dampak ke pin: tidak ada, karena pin hanya melihat keluaran comparator (logika penuh). Dampak sebenarnya ada di jangkauan baca (D3: percakapan masih lulus di model). Revisi asumsi: detuning adalah risiko kinerja, bukan risiko keselamatan pin.

## 4. Kesimpulan

Pinout aman di semua kasus normal. Dua pelanggaran hanya muncul di fault yang memang dilarang (pull-up 5 V, RF langsung ke pin). Limiter putus tidak merusak pin karena comparator mengisolasi, tetapi merusak tahap AFE.

## 4a. Cek dengan hasil ngspice (D2, dijalankan 2026-12-07)

Clamp dengan dioda nyata di ngspice: V(ant) puncak 3.355 V pada medan kuat (12.7 Vpk), arus clamp 82 mA. Batas ASUMSI LVCMOS33 maksimum 3.6 V, jadi masih di bawah batas dengan margin 0.245 V. Node antena tetap tidak boleh langsung ke pin: yang sampai ke pin hanya keluaran comparator 0/3.3 V. Batas 3.6 V adalah asumsi; nilai pastinya tetap harus dicek di datasheet FPGA.

## 5. Yang belum terbukti

Datasheet FPGA (batas pin, pull-up saat konfigurasi), pengukuran fisik di board. FPGA dan RF-PHYSICAL: NOT TESTED.

## 6. Verdict reviewer

R4: (diisi R4)
