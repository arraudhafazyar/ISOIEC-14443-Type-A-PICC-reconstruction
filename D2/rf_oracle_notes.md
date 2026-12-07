# rf_oracle_notes.md - A4-D2 pendamping rf_oracle.py

Owner: Arraudha fazya Ramadhani | Work package: A4-D2 | Revision: 0.1 | Reviewer: F4
Evidence tier: MODEL (Python). Berkas: `rf_oracle.py`, `rf_oracle_results.csv`, `antenna_tuning_worksheet.csv`. Tanggal: 2026-12-04

## 1. Apa yang dilakukan oracle

Oracle = pemeriksa independen. Decoder di dalamnya ditulis terpisah dari encoder (`d1_models.py`), jadi kesalahan di encoder tidak otomatis ikut "lulus".

| Bagian | Isi |
|---|---|
| CRC-A | dihitung sendiri, dicek terhadap 3 kasus golden (`reference_vectors.json`) |
| Decoder Miller | waktu edge turun rx_pause_n -> X/Y/Z -> bit -> cek paritas ganjil + CRC |
| Decoder Manchester | pola modulasi per setengah bit -> D/E/F -> bit -> cek paritas |
| Metadata | menolak kalibrasi kedaluwarsa, timestamp berselisih > 1 s, sumber jam berbeda, field kosong |
| Self-check | exit code 0 hanya kalau SEMUA tes sesuai harapan (termasuk cacat yang harus tertangkap) |

## 2. Hasil (14/14 sesuai harapan)

| ID | Tes | Harapan | Hasil |
|---|---|---|---|
| OR-01..03 | CRC-A golden | PASS | PASS |
| OR-04 | REQA lewat model RX A2 | PASS | PASS |
| OR-05 | SELECT + CRC lewat model RX | PASS | PASS |
| OR-06 | SELECT, threshold 0.3 | PASS | PASS |
| OR-07 | SELECT, noise 10% | PASS | PASS |
| OR-08 | CACAT: 1 bit dibalik | DETECTED | DETECTED (paritas salah di byte 2) |
| OR-09 | CACAT: satu pause hilang | DETECTED | DETECTED (panjang frame tidak sah) |
| OR-10 | ATQA 04 00 Manchester | PASS | PASS |
| OR-11 | CACAT: polaritas TX terbalik | DETECTED | DETECTED (simbol tidak sah) |
| OR-12 | metadata bersih | PASS | PASS |
| OR-13 | CACAT: kalibrasi kedaluwarsa | DETECTED | DETECTED |
| OR-14 | CACAT: timestamp/jam tidak cocok | DETECTED | DETECTED |

Fault wajib A4 (timestamp/kalibrasi tidak cocok, tangkap dari metadata): OR-13 dan OR-14. TERTANGKAP.

## 3. Worksheet tuning antena

`antenna_tuning_worksheet.csv` menghitung Ctune yang dibutuhkan untuk berbagai L dan Cpar, lalu mengecek apakah masuk rentang trimmer 4.5-70 pF (referensi OpenPICC).

Temuan: spesifikasi D1 (L 2.0 uH, Cpar 8 pF) butuh Ctune 60.9 pF, masih masuk trimmer. Kalau L nyata ternyata 1.5 uH, Ctune harus sekitar 84 pF, di luar trimmer. Jadi nilai L adalah risiko terbesar A1, dan perlu dicatat di "evidence yang belum tersedia".

## 4. Keterbatasan

- Oracle dan model RX memakai angka protokol belajar yang sama (lebar pause, aturan Miller). Kalau angka itu salah, oracle tidak akan menangkapnya. Cek silang ke dokumen ISO tetap perlu.
- Metadata untuk tes simulasi memakai cal_due "n/a"; pengecekan kalibrasi baru bermakna untuk alat fisik.

## 5. Verdict reviewer

F4: (diisi F4)
