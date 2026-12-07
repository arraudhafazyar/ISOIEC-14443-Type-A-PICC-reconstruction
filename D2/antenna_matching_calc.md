# antenna_matching_calc.md - A1-D2 hitungan antena, matching, dan proteksi

Owner: Arraudha Fazya Ramadhani | Work package: A1-D2 | Revision: 0.1 | Reviewer: R4
Evidence tier: MODEL (Python + ngspice). RF-PHYSICAL: NOT TESTED (tidak ada hardware).
Sumber angka: `d2_a1_calc.py` (model Python), `a1_antenna_d2.cir` (ngspice). Tanggal: 2026-12-04

Spesifikasi D1 tidak diubah: f0 = 13.56 MHz, L = 2.0 uH, Cpar = 8 pF, Ctune = 60.9 pF, loaded Q usulan 15, clamp <= 3.3 V.

## 1. Prediksi (ditulis sebelum hitungan, 2026-12-04 13:07)

Pertanyaan: kalau resistor beban paralel Rp diperkecil, apa yang terjadi?
1. Q turun. (Alasan awal tertukar: ditulis "Rp diperbesar -> Q turun". Yang benar untuk paralel: Rp kecil -> Q turun. Untuk resistor seri kebalikannya.)
2. Tegangan antena turun.
3. f0 hampir tidak berubah, karena f0 ditentukan L dan C.

## 2. Konsep

- Q coil: `Q_coil = wL / Rs` (resistor seri; Rs besar -> Q turun).
- Q beban: `Q_beban = Rp / (wL)` (resistor paralel; Rp kecil -> Q turun).
- Loaded Q: `1/Q_L = 1/Q_coil + 1/Q_beban` (rugi-rugi dijumlahkan).
- Tegangan antena saat resonansi kira-kira `Q_L x V_induksi`.
- Sumber: Ch 0 bagian 0.4-0.5 (resonansi dan redaman); panduan coil NXP (Q coil > 30).

## 3. Hitungan

| Besaran | Nilai | Status |
|---|---|---|
| Ctotal = Ctune + Cpar | 68.9 pF | spesifikasi D1 |
| f0 | 13.558 MHz | MODEL |
| Q coil | 40 | ASUMSI (referensi NXP: > 30) |
| Rs coil = wL/Q_coil | 4.26 ohm | MODEL |
| Q beban yang dibutuhkan = 1/(1/15 - 1/40) | 24.0 | MODEL |
| Rp = Q_beban x wL | 4.09 kohm | MODEL |

Cek konsistensi dengan D1: D1 menulis Rs ekuivalen 11.4 ohm untuk Q = 15. Rp paralel setara dengan resistor seri (wL)^2/Rp = 7.10 ohm, jadi total 4.26 + 7.10 = 11.36 ohm. Cocok.

Rp dalam praktik = gabungan input AFE (demodulator) + resistor peredam tambahan. Laporan FPGA RFID MIT 2023 juga memakai komponen disipatif di matching untuk menurunkan Q.

## 4. Satu variabel terkontrol: Rp (model Python)

| Rp | f puncak | Gain puncak (V_ant/V_ind) | BW | Q |
|---|---|---|---|---|
| tanpa beban | 13.556 MHz | 40.0 | 339 kHz | 40.0 |
| 10 kohm | 13.555 MHz | 23.8 | 570 kHz | 23.8 |
| 4.09 kohm | 13.550 MHz | 15.0 | 905 kHz | 15.0 |
| 2 kohm | 13.531 MHz | 9.1 | 1499 kHz | 9.0 |

Bandingkan dengan prediksi:
1. Q turun saat Rp diperkecil: TERBUKTI.
2. Tegangan turun (gain 40 -> 9.1): TERBUKTI.
3. f0 hampir tetap: TERBUKTI. Geser terbesar 0.2% (Rp 2 kohm), jauh lebih kecil dari BW.

Hasil ngspice (ngspice-47, dijalankan 2026-12-07; `ngspice -b a1_antenna_d2.cir` lalu `python3 d2_a1_calc.py` bagian 5):

| Kasus | f puncak (ngspice) | Q (ngspice) | Beda dengan Python |
|---|---|---|---|
| tanpa beban | 13.556 MHz | 39.9 | f: 0%, Q: -0.25% |
| 10 kohm | 13.555 MHz | 23.7 | f: 0%, Q: -0.4% |
| 4.09 kohm | 13.550 MHz | 15.0 | f: 0%, Q: 0% |
| 2 kohm | 13.531 MHz | 9.0 | f: 0%, Q: 0% |
| fault C +20% (Rp 4.09 kohm) | 12.370 MHz | 15.3 | f: 0% |

Sesuai prediksi: YA. Semua beda kurang dari 1%. Gain/BW ngspice juga sama (BW 340 / 572 / 905 / 1499 kHz).

Prediksi beda: kurang dari 1%, karena kedua model memakai rangkaian yang sama. Dioda clamp sengaja diberi CJO = 0; kalau CJO diisi (dioda nyata punya kapasitansi sekitar 1-2 pF), f0 akan turun sedikit. Ini kandidat first divergence kalau nanti hasil berbeda.

## 5. Fault C +20% (dengan Rp 4.09 kohm)

- f puncak turun ke 12.370 MHz (sama dengan D1: -8.7%).
- Gain di 13.56 MHz turun dari 15.0 ke 4.72 (tinggal 31%).
- Revisi asumsi dibanding D1: dengan loaded Q 15 (bukan 30), sinyal tersisa 31%, bukan 18%. Q rendah membuat antena lebih tahan detuning, sesuai usulan D1.

## 6. Proteksi (clamp) - transient

Clamp ideal +-3.3 V, medan dari D1 (H 1.5 dan 7.5 A/m):

| V induksi | V antena puncak | Arus clamp puncak | Daya clamp rata-rata |
|---|---|---|---|
| 2.5 Vpk | 3.30 V | 29 mA | 23 mW |
| 12.7 Vpk | 3.30 V | 83 mA | 140 mW |

Arti:
- Tanpa clamp tegangan bisa sekitar 15 x 12.7 = 190 Vpk. Dengan clamp, TP2 tertahan di 3.3 V.
- Clamp menyerap energi berlebih: arus puncak 83 mA masih di bawah rating arus BAS216 (250 mA, referensi OpenPICC), tetapi daya 140 mW harus dicek terhadap rating daya dioda yang dipakai (TBD, datasheet).
- Di ngspice dengan dioda nyata, clamp tidak setajam model ideal: prediksi V puncak sedikit di atas 3.3 V (sekitar 3.3-3.6 V, tergantung arus). Kalau lebih dari 3.6 V, referensi clamp (2.5 V) harus diturunkan.

Hasil ngspice clamp (dioda nyata, ngspice-47, 2026-12-07):

| V induksi | V antena puncak (ngspice) | Arus clamp puncak (ngspice) | Python (clamp ideal) |
|---|---|---|---|
| 2.5 Vpk | 3.27 V | 27 mA | 3.30 V / 29 mA |
| 12.7 Vpk | 3.355 V | 82 mA | 3.30 V / 83 mA |

Sesuai prediksi: YA. V puncak 3.355 V ada di rentang 3.3-3.6 V, jadi referensi clamp 2.5 V tidak perlu diubah. Input naik 5x, tegangan antena hanya naik sekitar 0.08 V.

## 7. Rangkaian antarmuka yang diusulkan (konektor ke AFE)

```
V_ind -- Rs 4.26 -- L 2.0uH --+-- (ant / TP1) --> ke demodulator (A2) dan load switch (A3)
                               |
                 Ctune 60.9p (trimmer 4.5-70p) || Cpar 8p || Rp 4.09k || clamp +-3.3 V (TP2)
                               |
                              GND
```

## 8. Jawaban pertanyaan reviewer

(a) Asumsi yang bisa salah: Q coil 40, L 2 uH, dioda clamp tanpa kapasitansi.
(b) Yang membuktikan model salah: ngspice memberi f0 atau Q yang berbeda lebih dari 1% dari Python, atau V clamp jauh di atas 3.3 V.
(c) First divergence yang paling mungkin: kapasitansi dioda clamp (menggeser f0) dan tegangan maju dioda (clamp tidak ideal).
(d) Belum tersedia: nilai L dan Q coil nyata, rating daya dioda, pengukuran fisik. RF-PHYSICAL: NOT TESTED.
(e) Hasil cek (b): ngspice dan Python beda kurang dari 1%, V clamp 3.355 V. Model tidak terbukti salah di tier MODEL.

## 9. Verdict reviewer

R4: (diisi R4)
