# tx_rf_release.md - A3-D5 rilis TX (fallback)

Owner: Arraudha Fazya Ramadhani | Work package: A3-D5 | Revision: 1.0 | Reviewer: R2 | Tanggal: 2026-12-04
Sumber: D2 load_mod_model, D3 tx_afe_timing.csv, D4 tx_capture_compare.csv, `d5_run.py` -> tx_phasing.csv

| Tier | Status |
|---|---|
| MODEL | DITERIMA BERSYARAT (Python + ngspice-47 D2/D3; TX medan kuat GAGAL, isu #7) |
| RTL-SIM | TIDAK ADA (RTL pengganti Python) |
| FPGA | NOT TESTED |
| RF-PHYSICAL | NOT TESTED |

## 1. Laporan fallback (tanpa RF fisik)

| Item | Hasil | Tier |
|---|---|---|
| Kedalaman modulasi LOAD1 / LOAD2 / keduanya, medan lemah | Python 38.7 / 55.4 / 64.5%; ngspice 35.4 / 52.2 / 61.8% (Rmod ASUMSI) | MODEL |
| Kedalaman modulasi, medan kuat (clamp aktif) | ngspice 2.4 / 0.7 / 0.9% | MODEL |
| Stres FET | maks 5 mA, 3.3 V (batas 170 mA, 100 V) | MODEL |
| Ayunan subcarrier di antena (Q 15) | Python 68%, ngspice 83% | MODEL |
| FDT tanpa / dengan kompensasi 7 siklus | +517 ns / +1 ns | MODEL |
| ATQA, UID+BCC, SAK+CRC terbaca reader tiruan, medan lemah | LULUS (Python dan ngspice D3, kedalaman sekitar 52%) | MODEL |
| ATQA, UID+BCC, SAK+CRC terbaca reader tiruan, medan kuat | GAGAL di ngspice D3 (kedalaman 4.5-4.9%, SOF tidak ditemukan) | MODEL |
| FET tunggal (body diode) | arus coil saat OFF turun 33.2%, jadi dipakai dua FET back-to-back | MODEL (ngspice) |

## 1a. Temuan: modulasi hilang di medan kuat (isu terbuka #7)

Prediksi D3 sebelum ngspice: "TX medan kuat kedalamannya lebih kecil; reader mungkin masih lulus". Hasil ngspice: reader GAGAL. Prediksi salah, dan ini dicatat.
Penyebab: di medan kuat, clamp +-3.3 V aktif terus dan menahan tegangan antena. Saat saklar beban menutup, tegangan tidak bisa turun lebih jauh, jadi reader tidak melihat perbedaan.
Batasan: clamp di model adalah clamp keras. Rangkaian nyata bisa berbeda. Tanpa hardware hal ini tidak bisa dibuktikan.
Arah perbaikan (ide, belum disimulasikan, bukan perubahan spec): menaikkan ambang clamp atau menambah resistor seri sebelum clamp, menempatkan saklar beban sebelum clamp, atau membatasi kekuatan medan operasi.
Status: TX DITERIMA di MODEL untuk medan lemah saja.

## 2. Demonstrasi 2 fault

Fault A, TX enable dibalik: gate tetap 0 saat konfigurasi dan reset (D2 tabel 3.4, D4 X01; ngspice tx02: 0.00 V). Tanpa AND, ngspice tx03 memberi gate 3.30 V saat reset (bahaya), jadi gerbang AND memang diperlukan. Kartu diam, reader timeout. Saklar TIDAK PERNAH ON saat reset: fault wajib terbukti (MODEL).

Fault B, reset di tengah transmisi: gate berhenti setelah 40 edge (D4 X02), saklar OFF dalam 2 siklus, reader menolak frame terpotong (D3 T06). Sesuai golden NEG-RESET: "TX disabled, clean recovery".

## 3. Penjelasan phasing mismatch

Yang diuji: subcarrier 847.5 kHz dibiarkan berjalan bebas sehingga fasenya tidak sejajar dengan batas setengah bit (digeser 0-40 siklus carrier).
Hasil: semua LULUS (tx_phasing.csv).
Kenapa: (1) reader tiruan membaca BESAR subcarrier (deteksi non-koheren), bukan fasenya; (2) pergeseran fase subcarrier berulang tiap 16 siklus (1 periode subcarrier), jadi paling buruk hanya memotong setengah pulsa (8 siklus) di batas setengah bit, sekitar 1/8 dari setengah bit.
Yang TIDAK aman: menggeser batas setengah bit Manchester itu sendiri (itu kesalahan timing/FDT, D3), atau reader yang membaca fase. Satu lagi, di sisi reader nyata perubahan beban kartu bisa terlihat sebagai perubahan fase, bukan amplitudo, terutama kalau antena kartu meleset dari resonansi. Reader yang hanya membaca amplitudo bisa melihat modulasi yang lebih kecil. Ini belum dimodelkan (model reader hanya amplitudo).

## 4. Tanda tangan

Owner: ________ | Reviewer R2: ________ | Verdict: ________
