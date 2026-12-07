# afe_release_report.md - A1-D5 rilis ICD antena/AFE

Owner: Arraudha Fazya Ramadhani | Work package: A1-D5 | Revision: 1.0 (rilis) | Reviewer: R4 | Tanggal: 2026-12-04
Sumber: afe_icd.md (D1 Rev 0.4), D2-D4, `d5_run.py` -> a1_uncertainty.csv, five_trials.csv

| Tier | Status |
|---|---|
| MODEL | DITERIMA (Python + ngspice-47 D2/D3, dijalankan 2026-12-07) |
| RTL-SIM | TIDAK ADA (RTL pengganti Python) |
| FPGA | NOT TESTED |
| RF-PHYSICAL | NOT TESTED |

## 1. ICD final (ringkas)

| Item | Nilai | Status |
|---|---|---|
| Frekuensi resonansi target | 13.56 MHz | SPESIFIKASI |
| L coil / Cpar | 2.0 uH / 8 pF | ASUMSI |
| Ctune | 60.9 pF, trimmer 4.5-70 pF | MODEL + REFERENSI (OpenPICC) |
| Q coil / loaded Q | 40 / 15 (beban 4.09 kohm = peredam 5.62 kohm + detektor sekitar 15 kohm) | MODEL |
| Clamp TP2 | +-3.3 V (ngspice dioda nyata: 3.27-3.355 V) | MODEL (Python + ngspice) |
| IF-4 rx_pause_n | HIGH = carrier ada, LOW = pause; 0/3.3 V via pull-up 3.3 V | MODEL, polaritas keputusan sepihak |
| IF-5 TX_EN/LOAD | aktif-HIGH, gerbang AND, pull-down 2.2 kohm | MODEL |
| IF-6 clock carrier | 13.56 MHz dari PLL, 3.3 V | REFERENSI |
| Aturan keras | RF antena tidak boleh langsung ke pin FPGA | SPESIFIKASI |

## 2. Interval ketidakpastian (sudut-sudut asumsi)

Variasi: L 1.8-2.2 uH, Cpar 4-12 pF, Ctune +-5%, Q coil 30-50.

| Besaran | Interval |
|---|---|
| f0 tanpa retune | 12.31 - 15.08 MHz |
| Loaded Q | 12.6 - 17.4 |
| Amplitudo di 13.56 MHz tanpa retune | 0.26 - 0.99 |

Kesimpulan: tanpa retune, antena bisa kehilangan sampai 74% sinyal. Jadi langkah "retune and record" (Figure A1-02) WAJIB.

Ctune yang dibutuhkan untuk kembali ke 13.56 MHz di sudut-sudut asumsi: 50.6-72.5 pF. Trimmer 4.5-70 pF TIDAK cukup di satu sudut (L 1.8 uH dan Cpar 4 pF butuh 72.5 pF). Usulan (bukan perubahan spesifikasi): tambah kapasitor tetap kecil (misalnya 10 pF NP0) paralel trimmer, sehingga rentangnya 14.5-80 pF. Keputusan diserahkan ke owner; dicatat sebagai isu terbuka #6.

## 2a. Konfirmasi ngspice (D2, dijalankan 2026-12-07)

| Rp | f puncak | Q ngspice | Q Python |
|---|---|---|---|
| tanpa beban | 13.556 MHz | 39.9 | 40.0 |
| 10 kohm | 13.555 MHz | 23.7 | 23.8 |
| 4090 ohm | 13.550 MHz | 15.0 | 15.0 |
| 2 kohm | 13.531 MHz | 9.0 | 9.0 |

Model Python dan ngspice sama sampai desimal terakhir. Nilai Rp 4090 ohm untuk loaded Q 15 terkonfirmasi di dua simulator.

## 3. Lima trial

Hardware tidak ada. Pengganti: 5 kali percakapan lengkap dengan seed noise berbeda (noise RX 10%, noise reader 5%): 5/5 LULUS (MODEL). Bukan bukti fisik.

## 4. Fault wajib: detuning C+20%

Prediksi D1: f0 turun 8.7%. Model D2: f0 12.37 MHz, amplitudo 31% (Q 15). ngspice D2: f puncak 12.370 MHz, sama dengan Python. Rantai D3: percakapan tetap lulus. Pin D4: aman. Revisi asumsi: detuning adalah risiko jangkauan, bukan risiko keselamatan.

## 5. Respons terhadap fault listrik yang belum pernah dilihat

Prosedur: ukur dari hulu ke hilir (TP1 antena -> TP2 clamp -> TP3 amplop -> TP4 comparator -> RTL), cari titik PERTAMA yang menyimpang. Contoh latihan (`d5_unseen_practice.py`):
- Kode 1 (detuning sangat besar): TP3 = 0 V, tidak ada pause sama sekali -> sumber di antena/amplitudo, bukan RTL.
- Kode 8 (C detektor 10x): TP3 normal, tetapi pause di TP4 hanya 3 siklus dan 7 edge palsu -> sumber di detektor (tau terlalu besar).

## 6. Isu terbuka

1. Nilai L coil nyata (risiko terbesar; lihat worksheet tuning).
2. Batas pin FPGA dan perilaku pull-up saat konfigurasi (datasheet).
3. Acuan waktu dan toleransi FDT (dokumen ISO).
4. Hasil ngspice D2/D3 sudah dijalankan dan cocok dengan Python (selesai). Tegangan antena 3.355 V di bawah batas ASUMSI 3.6 V; batas nyata tetap menunggu datasheet (isu #2).
5. Semua bukti fisik: NOT TESTED.
6. Rentang trimmer kurang 2.5 pF di satu sudut asumsi (bagian 2).
7. Di medan kuat, clamp menelan modulasi beban (ngspice D2: 0.7-2.4%; D3: 4.5-4.9%, reader gagal). Dampak ke A1: clamp di TP2 melindungi pin tetapi membatasi TX. Detail di tx_rf_release.md.

## 7. Tanda tangan

Owner: ________ | Reviewer R4: ________ | Verdict: PASS / CONDITIONAL / FAIL / NOT TESTED
