# rx_hw_capture_or_fallback.md - A2-D4 capture RX atau fallback

Owner: Arraudha Fazya Ramadhani | Work package: A2-D4 | Revision: 0.1 | Reviewer: R1 | Tanggal: 2026-12-04
Berkas: `d4_run.py` -> `expected_rx_capture.vcd`, `rx_capture_compare.csv`.

| Tier | Status di D4 |
|---|---|
| MODEL | ADA (Python + ngspice-47 D2/D3, dijalankan 2026-12-07) |
| RTL-SIM | TIDAK ADA (RTL R1/R2 tidak tersedia; D3 memakai pengganti Python) |
| FPGA | NOT TESTED (tidak ada board) |
| RF-PHYSICAL | NOT TESTED (tidak ada hardware) |

Instruksi kartu: kalau ada antarmuka fisik, tangkap antena/amplop/logika digital; kalau tidak, bandingkan trace FPGA dengan model dan nyatakan batasannya. Tidak ada antarmuka fisik maupun FPGA, jadi dipakai FALLBACK.

## 1. Apa yang disiapkan

- `expected_rx_capture.vcd`: "kunci jawaban" sinyal rx_pause_n untuk REQA, ANTICOLL, SELECT, seperti yang seharusnya terlihat di ILA FPGA (sinyal Integrated Logic Analyzer di dalam FPGA). Bisa dibuka di GTKWave. Tier: MODEL.
- Pembanding otomatis: membandingkan setiap edge capture dengan kunci, toleransi +-2 siklus carrier (147 ns). Kalau nanti ada capture ILA asli (CSV waktu,nilai): `python d4_run.py --rx captured.csv` -> tier FPGA.

## 2. Hasil (capture tiruan dari model)

| ID | Kasus | Hasil | Edge pertama yang menyimpang |
|---|---|---|---|
| C00 | capture = model (kontrol) | SAMA | - |
| C01 | threshold 0.7 | SAMA | geser 122 ns, masih di dalam toleransi 147 ns |
| C02 | threshold 0.3 | BEDA | edge #1 (turun), +170 ns |
| C03 | threshold 0.15 | BEDA | edge #1 (turun), +406 ns |

## 3. Fault wajib: geser threshold, edge digital pertama yang berubah

Prediksi (D1/D2): edge turun pertama (awal pause SOF). Hasil: edge #1 (turun) di C02 dan C03. SESUAI. Pergeseran 0.7 tidak terdeteksi karena masih di dalam toleransi; toleransi pembanding ikut menentukan apa yang dianggap fault.

## 4. Batasan

Capture di atas adalah tiruan dari model, bukan sinyal FPGA. Pembanding sudah siap, tetapi baru bermakna sebagai bukti FPGA setelah ada capture ILA asli.

## 5. Verdict reviewer

R1: (diisi R1)
