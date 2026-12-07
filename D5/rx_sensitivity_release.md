# rx_sensitivity_release.md - A2-D5 rilis sensitivitas RX

Owner: Arraudha Fazya Ramadhani | Work package: A2-D5 | Revision: 1.0 | Reviewer: R1 | Tanggal: 2026-12-04
Sumber: `d5_run.py` -> rx_sensitivity.csv, rx_reconstruct.txt

| Tier | Status |
|---|---|
| MODEL | DITERIMA (Python + ngspice-47 D2/D3, dijalankan 2026-12-07) |
| RTL-SIM | TIDAK ADA (RTL pengganti Python) |
| FPGA | NOT TESTED |
| RF-PHYSICAL | NOT TESTED |

## 1. Matriks sensitivitas (frame terbaca dari 3: REQA, ANTICOLL, SELECT; rata-rata 2 seed untuk noise > 0)

Medan lemah (V_ind 0.2 V, tanpa clipping):

| Noise | Th 0.15 | Th 0.3 | Th 0.5 | Th 0.7 | Th 0.85 |
|---|---|---|---|---|---|
| 0% | 3 | 3 | 3 | 3 | 3 |
| 10% | 3 | 3 | 3 | 3 | 3 |
| 20% | 0 | 0 | 3 | 3 | 1.5 |
| 30% | 0 | 0 | 0 | 1 | 1 |

Medan sedang (V_ind 2.5 V, clipping):

| Noise | Th 0.15 | Th 0.3 | Th 0.5 | Th 0.7 | Th 0.85 |
|---|---|---|---|---|---|
| 0% | 3 | 3 | 3 | 3 | 3 |
| 10% | 3 | 3 | 3 | 3 | 3 |
| 20% | 0 | 0.5 | 3 | 3 | 3 |
| 30% | 0 | 0 | 0 | 2 | 3 |

Arti: tanpa noise, semua threshold lulus (posisi pause relatif). Dengan noise, threshold rendah gagal lebih dulu. Daerah paling aman: threshold 0.5-0.7. Spesifikasi (sekitar 50%) tidak diubah; data menunjukkan 0.7 punya margin noise lebih besar, untuk dipertimbangkan R1.

## 1a. Konfirmasi ngspice (D2/D3, dijalankan 2026-12-07)

| Kasus | Lebar pause ngspice / Python | Miss / false edge |
|---|---|---|
| threshold 0.3 / 0.5 / 0.7 | 2.03 / 2.25 / 2.42 us vs 2.05 / 2.26 / 2.43 us | 0 / 0 |
| noise 2% / 10% | 2.25 / 2.22 us vs 2.25 / 2.19 us | 0 / 0 |
| fase 90 / 180 derajat | 2.24 / 2.22 us vs 2.24 / 2.25 us | 0 / 0 |
| amplitudo 0.2 / 12.7 Vpk | 2.58 / 2.27 us vs 2.63 / 2.27 us | 0 / 0 |

- Selisih ngspice vs Python: lebar pause paling banyak 0.05 us, delay fall paling banyak sekitar 25 ns (di bawah batas 100 ns yang ditetapkan di D2).
- SELECT lewat ngspice terbaca oracle: PASS. D3: REQA, ANTICOLL, SELECT lewat ngspice lalu RTL pengganti: 3/3 ok.
- Matriks di bagian 1 tetap dari Python, karena ngspice hanya menjalankan kasus noise 0-10%. Kasus noise 20-30% belum dikonfirmasi ngspice.

## 2. Rekonstruksi 2 fault

FAULT-1, noise 30% (REQA):
- TP3 amplop normal (2.12 V), jadi antena dan detektor bekerja.
- TP4: 7 pause asli terdeteksi, tetapi ada 8 edge turun palsu. Tiga edge pertama di 11.08, 11.36, 11.90 us, padahal pause SOF mulai di 10 us dan seharusnya hanya ada satu edge di sekitar 10.37 us.
- RTL: "lebar pause tidak sah (2 siklus)" pada simbol #0.
- Rekonstruksi: glitch sempit dari noise melewati comparator -> RTL menolak karena lebar 2 siklus < 14 siklus. First divergence: TP4 (edge palsu), bukan RTL.

FAULT-2, polaritas RX terbalik (REQA):
- TP3 normal (2.21 V), TP4 normal (7 pause, 0 edge palsu).
- RTL membaca "pause" pertama 98 siklus (7.2 us), yaitu jarak antar-pause, bukan pause.
- Rekonstruksi: sinyal analog benar; RTL salah polaritas. First divergence: batas comparator -> FPGA (kontrak polaritas IF-4).

## 3. Fault wajib: geser threshold

Edge digital pertama yang berubah: edge turun SOF (D2: threshold 0.7 -> -122 ns; 0.3 -> +170 ns; D4: terdeteksi pembanding capture).

## 4. Serah terima ke reviewer independen (R1)

Yang perlu dicek R1: (1) jalankan `afe_rx_model.py` dan `d5_run.py`, bandingkan dengan tabel di atas; (2) cek kontrak IF-4 (polaritas, lebar pause 1-4 us diterima RTL); (3) bandingkan dengan RTL R1 asli kalau ada (belum tersedia).

## 5. Tanda tangan

Owner: ________ | Reviewer R1: ________ | Verdict: ________
