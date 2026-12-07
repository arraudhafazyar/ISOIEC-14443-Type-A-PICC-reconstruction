# tx_fpga_waveform.md - A3-D4 waveform TX FPGA

Owner: Arraudha Fazya Ramadhani | Work package: A3-D4 | Revision: 0.1 | Reviewer: R2 | Tanggal: 2026-12-04
Berkas: `d4_run.py` -> `expected_tx_capture.vcd`, `tx_capture_compare.csv`.

| Tier | Status di D4 |
|---|---|
| MODEL | ADA (Python + ngspice-47 D2/D3, dijalankan 2026-12-07) |
| RTL-SIM | TIDAK ADA (RTL R1/R2 tidak tersedia; D3 memakai pengganti Python) |
| FPGA | NOT TESTED (tidak ada board) |
| RF-PHYSICAL | NOT TESTED (tidak ada hardware) |

Instruksi kartu: ukur TX dan modulasi hanya kalau bench RF aman; tangkap waveform TX FPGA dan bandingkan dengan referensi. Tidak ada bench RF maupun FPGA, jadi disiapkan REFERENSI dan pembandingnya.

## 1. Referensi waveform (expected_tx_capture.vcd)

| Sinyal | Isi |
|---|---|
| fpga_configured | 0 sampai 10 us (konfigurasi), lalu 1 |
| reset | 1 sampai 20 us, lalu 0 |
| gate_atqa | gate FET untuk ATQA 04 00, mulai 100 us (Manchester + subcarrier 847.5 kHz) |
| gate_atqa_reset_50us | sama, tetapi reset di 150 us: gate harus berhenti |

## 2. Hasil pembanding (capture tiruan)

| ID | Kasus | Hasil | Edge pertama yang menyimpang | Gate ON sebelum TX? |
|---|---|---|---|---|
| X00 | kontrol | SAMA | - | tidak |
| X01 | TX enable dibalik | BEDA | tidak ada edge sama sekali (kartu diam) | tidak |
| X02 | reset di tengah TX | BEDA | edge #41: berhenti setelah 40 edge | tidak |
| X03 | polaritas Manchester terbalik | BEDA | edge #9 (bit data pertama) | tidak |

## 3. Fault wajib: TX enable dibalik, buktikan saklar OFF saat reset

Di semua kasus, gate = 0 selama konfigurasi FPGA dan reset (kolom terakhir). TX enable dibalik hanya membuat kartu diam. Terbukti di MODEL (D2 tabel 3.4, D3 T04, D4 X01). Belum terbukti di FPGA.

## 4. Batasan

Tidak ada pengukuran modulasi fisik. Kedalaman modulasi hanya dari model Python (D2) dan ngspice (D2 dan D3, dijalankan 2026-12-07):
- Medan lemah: ngspice D2 35.4 / 52.2 / 61.8% (LOAD1 / LOAD2 / keduanya); D3 sekitar 52% dan ATQA, UID, SAK terbaca reader tiruan.
- Medan kuat: ngspice D2 2.4 / 0.7 / 0.9%; D3 4.5-4.9% dan reader tidak menemukan SOF. Clamp menahan tegangan antena sehingga modulasi hampir hilang (isu terbuka #7).
Referensi waveform di bagian 1 tetap berlaku untuk sisi digital (gate). Di sisi antena, referensi hanya sah untuk medan lemah.

## 5. Verdict reviewer

R2: (diisi R2)
