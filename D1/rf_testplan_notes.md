# rf_testplan_notes.md - A4-D1 pendamping rf_testplan.csv

Owner: Arraudha Fazya Ramadhani | Work package: A4-D1 | Reviewer: F4 | Evidence tier: MODEL (rencana, belum dijalankan)

## 0. Proyek tanpa hardware

Semua tes dijalankan versi simulasinya (kolom `metode_tanpa_hardware` di rf_testplan.csv). Langkah fisik (osiloskop, VNA, bench) di bawah adalah rencana kalau hardware tersedia; saat ini RF-PHYSICAL: NOT TESTED (tidak ada hardware). Metode first divergence tetap sama, hanya TP-nya berupa node di netlist atau sinyal di waveform simulasi.

## 1. Metode first divergence

1. Tulis prediksi di kolom `prediction` SEBELUM tes.
2. Ukur berurutan dari hulu ke hilir: TP1 -> TP2 -> TP3 -> TP4 -> ILA -> log reader.
3. Titik pertama yang berbeda dari prediksi = first divergence. Debug di situ, bukan di gejala terakhir.
4. Ubah satu variabel saja per percobaan.

Contoh: decoder RTL melaporkan bit salah. Kalau TP4 sudah salah, masalahnya analog (A2), bukan RTL (R1).

## 2. Oracle independen

- Oracle = acuan kebenaran yang tidak dibuat oleh pemilik implementasi yang diuji (aturan rubrik: reviewer/mentor tidak boleh jadi satu-satunya pembuat oracle untuk kerjanya sendiri).
- Dipakai: dokumen ISO terkontrol, `golden/reference_vectors.json`, dan model A4 (`d1_models.py`) yang ditulis terpisah dari RTL/AFE.
- Kelemahan yang harus dicatat: kalau model A4 dan implementasi memakai asumsi yang sama (misalnya lebar pause 2.5 us), kesalahannya tidak akan tertangkap. Cek silang ke spesifikasi.

## 3. Metadata kalibrasi (wajib di setiap hasil)

instrument_id, nomor seri, tanggal kalibrasi berikutnya (`calibration_due`), probe/coupler + tanggal kompensasi probe, sumber timestamp, versi firmware instrumen, suhu ruang, operator.

Aturan checker (fault A4, RF-18 dan RF-19):
- `calibration_due` sudah lewat -> hasil INVALID.
- Selisih jam antar instrumen melebihi batas -> korelasi event ditolak. Lebih aman: satu trigger bersama untuk osiloskop dan ILA.

## 4. Membedakan error model vs error pengukuran

| Gejala | Kemungkinan | Cara membedakan |
|---|---|---|
| f0 terukur menyimpang | model (Cpar) atau probe | ganti cara ukur (loop kopling vs probe). Hasil berubah = pengukuran |
| Lebar pause beda | threshold, tau, atau bandwidth osiloskop | ukur dengan dua bandwidth/probe berbeda |
| FDT beda | jam ILA vs osiloskop | ukur kedua sinyal di satu osiloskop |

## 5. Rencana keselamatan bench

- G0 harus PASS sebelum reader dinyalakan.
- Tegangan antena tidak pernah ke pin FPGA; probe osiloskop ke node RF hanya setelah limiter diverifikasi (RF-07).
- Mulai dengan jarak besar / daya reader minimum, dekatkan bertahap.
- Satu titik ground untuk semua probe; hindari loop ground.
- Tes tanpa reader (RF-13 s/d RF-15) dijalankan dulu.

## 6. Pertanyaan untuk F4

Kasus yang belum ada: (1) dua kartu sekaligus di medan reader; (2) suhu ekstrem (PVT); (3) gangguan dari ponsel/benda logam di dekat antena; (4) tegangan suplai board turun 10%. Diusulkan masuk D2.

## 7. Verdict reviewer

F4: **[diisi F4]**
