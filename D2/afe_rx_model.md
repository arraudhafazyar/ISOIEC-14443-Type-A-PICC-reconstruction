# afe_rx_model.md - A2-D2 model perilaku rantai RX

Owner: Arraudha fazya Ramadhani | Work package: A2-D2 | Revision: 0.1 | Reviewer: R1
Evidence tier: MODEL (Python). RF-PHYSICAL: NOT TESTED (tidak ada hardware).
Berkas: `afe_rx_model.py` (model), `afe_rx_results.csv` (hasil). Tanggal: 2026-12-04

Spesifikasi yang dipakai (tidak diubah): Q 15 dan clamp 3.3 V (A1), pause 2.5 us, tau detektor 0.3 us, threshold relatif 50%, polaritas rx_pause_n (1 = carrier ada, 0 = pause).

## 1. Prediksi

Diambil dari D1 (`pcd_downlink_spec.md` bagian 5), belum ada prediksi baru:
- Threshold naik -> edge turun (awal pause) bergeser lebih dulu, lebih awal; pause terlihat lebih lebar.
- Threshold turun -> pause terlihat lebih sempit.

## 2. Model

```
reader (ASK 100%) -> antena orde-1 (tau = Q/(pi*f0) = 0.35 us, dibatasi clamp 3.3 V)
  -> dioda (drop 0.6 V, referensi BAS216) -> detektor RC (0.3 us)
  -> filter RC 100 ns (R16 10k / C6 10p, referensi OpenPICC) -> comparator + hysteresis 5% (referensi LM211)
```

- Simulasi di level carrier: 20 sampel per siklus 13.56 MHz.
- Threshold relatif: diambil dari level stabil sebelum frame dikali k (usulan D1).
- Stimulus: REQA 0x26 (W01), urutan ZZXXYZXYZY, 7 pause.
- Variabel yang diubah satu per satu: threshold, noise, fase, kuat medan (clipping).

## 3. Hasil

| ID | Variabel | Pause hilang | Edge palsu | Delay edge turun | Delay edge naik | Lebar pause terlihat | Edge pertama yang berubah |
|---|---|---|---|---|---|---|---|
| RX-00 | baseline | 0 | 0 | 373 ns | 129 ns | 2.26 us | - |
| RX-01 | threshold 0.3 | 0 | 0 | 543 ns | 88 ns | 2.05 us | edge #1 (turun), +170 ns |
| RX-02 | threshold 0.7 | 0 | 0 | 251 ns | 184 ns | 2.43 us | edge #1 (turun), -122 ns |
| RX-03 | noise 2% | 0 | 0 | 375 ns | 130 ns | 2.26 us | tidak ada |
| RX-04 | noise 10% | 0 | 0 | 435 ns | 125 ns | 2.19 us | edge #1 (turun), +88 ns |
| RX-05 | fase 90 derajat | 0 | 0 | 373 ns | 114 ns | 2.24 us | edge #1 (turun), +18 ns |
| RX-06 | fase 180 derajat | 0 | 0 | 373 ns | 124 ns | 2.25 us | edge #1 (turun), +37 ns |
| RX-07 | medan lemah (tanpa clipping) | 0 | 0 | 369 ns | 498 ns | 2.63 us | edge #2 (naik), +369 ns |
| RX-08 | medan kuat (clipping) | 0 | 0 | 373 ns | 129 ns | 2.26 us | tidak ada |

## 4. Bandingkan dengan prediksi (fault: threshold digeser)

- Threshold 0.7: edge pertama yang berubah = edge turun pertama (awal pause SOF), bergeser 122 ns lebih awal; pause melebar ke 2.43 us. SESUAI prediksi.
- Threshold 0.3: edge turun pertama bergeser 170 ns lebih lambat; pause menyempit ke 2.05 us. SESUAI prediksi.
- Kenapa edge turun yang berubah lebih dulu: comparator memotong amplop yang sedang turun, dan edge turun SOF adalah peristiwa pertama di frame.

## 5. Temuan baru

1. Pause selalu terlihat lebih sempit dari aslinya (2.26 vs 2.50 us), karena edge turun terlambat 373 ns (amplop butuh waktu turun) dan edge naik hanya terlambat 129 ns. RTL (R1) harus menerima pause sekitar 2.0-2.6 us, bukan tepat 2.5 us.
2. Medan kuat ternyata lebih baik untuk edge naik. Pada V_ind 2.5 V antena sudah di-clamp (15 x 2.5 = 37.5 V > 3.3 V), sehingga setelah pause amplop naik cepat ke batas clamp. Pada medan lemah (tanpa clipping) edge naik terlambat 498 ns dan pause terlihat 2.63 us.
3. Hysteresis 5% cukup: noise 10% tidak membuat edge palsu.
4. Fase carrier saat pause dimulai hanya menggeser edge maksimal 37 ns (kurang dari 1 siklus carrier 74 ns). Efeknya kecil.

## 6. Jawaban pertanyaan reviewer

(a) Asumsi yang bisa salah: antena dimodelkan orde-1; clamp dianggap ideal dan langsung membatasi energi; dioda tanpa kapasitansi.
(b) Yang membuktikan model salah: simulasi ngspice rantai yang sama memberi delay edge yang berbeda lebih dari 100 ns.
(c) First divergence untuk fault threshold: edge turun pertama (SOF).
(d) Belum tersedia: perilaku comparator nyata (delay propagasi LM211), pengukuran fisik. (Model ngspice rantai RX sudah dijalankan, lihat bagian 8.)

## 8. Simulasi ngspice (simulator utama)

Netlist: `a2_rx_chain.cir` (9 kasus REQA, sama dengan tabel bagian 3) dan `a2_rx_select.cir` (frame SELECT golden).
Model Python di atas dipakai sebagai pembanding independen.

Jalankan: `ngspice -b a2_rx_chain.cir`, `ngspice -b a2_rx_select.cir`, lalu `python3 d2_ngspice_check.py`.

Prediksi sebelum menjalankan ngspice:
- Lebar pause dan delay edge beda kurang dari 100 ns dari Python. Penyebab beda yang mungkin: dioda nyata (bukan drop tetap 0.6 V), beban detektor pada antena, dan clamp yang tidak ideal.
- Edge pertama yang berubah saat threshold digeser tetap edge turun pertama.
- Frame SELECT ter-decode benar oleh oracle A4 (paritas dan CRC lulus).

Hasil ngspice (ngspice-47, dijalankan 2026-12-07; dari `d2_ngspice_compare.csv`). Semua kasus: miss = 0, false edge = 0.

| Kasus | Lebar pause ngspice | Lebar pause Python | Beda | Delay fall ngspice / Python | Sesuai prediksi? |
|---|---|---|---|---|---|
| rx00 baseline | 2.25 us | 2.26 us | -0.01 us | 387 / 373 ns | YA |
| rx01 threshold 0.3 | 2.03 us | 2.05 us | -0.02 us | 567 / 543 ns | YA |
| rx02 threshold 0.7 | 2.42 us | 2.43 us | -0.01 us | 258 / 251 ns | YA |
| rx03 noise 2% | 2.25 us | 2.25 us | 0.00 us | 386 / 375 ns | YA |
| rx04 noise 10% | 2.22 us | 2.19 us | +0.03 us | 412 / 435 ns | YA |
| rx05 fase 90 derajat | 2.24 us | 2.24 us | 0.00 us | 381 / 374 ns | YA |
| rx06 fase 180 derajat | 2.22 us | 2.25 us | -0.03 us | 381 / 374 ns | YA |
| rx07 medan lemah | 2.58 us | 2.63 us | -0.05 us | 390 / 369 ns | YA |
| rx08 medan kuat | 2.27 us | 2.27 us | 0.00 us | 368 / 373 ns | YA |
| SELECT (oracle) | PASS | PASS | - | - | YA |

Kesimpulan:
- Beda terbesar: lebar pause 0.05 us (50 ns), delay fall sekitar 25 ns. Semua di bawah batas 100 ns. Prediksi terbukti.
- Edge pertama yang berubah saat threshold digeser: edge #1 (SOF), sesuai prediksi.
- SELECT lewat ngspice terbaca oracle A4: `93 70 04 A2 B3 C4 D1` + CRC, PASS.
- Level carrier setelah filter (vst) sekitar 2.545 V. Noise menaikkan vst (2.571 V di noise 0.066, 2.814 V di noise 0.33) karena noise ikut disearahkan; threshold relatif ikut bergeser.
- Catatan rx05: kolom first change menampilkan "+10278 ns". Ini artefak perbandingan, bukan error dekode (miss dan false tetap 0). Pada fase 90 derajat, output sudah 3.3 V di t = 0, jadi edge naik pertama tidak ada dan penomoran edge bergeser satu.
- Q di ngspice = 15.0 (lihat antenna_matching_calc.md), jadi pendekatan "beban detektor = Rdet/2" tidak meleset.

Catatan desain dari netlist: beban total 4.09 kohm (A1) dibagi menjadi resistor peredam 5.62 kohm dan beban AC detektor sekitar 15 kohm (Rdet 30 kohm / 2). Kalau Q di ngspice tidak 15, berarti pendekatan "beban detektor = Rdet/2" yang meleset (first divergence).

## 7. Verdict reviewer

R1: (diisi R1)
