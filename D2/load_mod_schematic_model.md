# load_mod_schematic_model.md - A3-D2 model saklar beban

Owner: Arraudha fazya Ramadhani | Work package: A3-D2 | Revision: 0.1 | Reviewer: R2
Evidence tier: MODEL (Python). RF-PHYSICAL: NOT TESTED (tidak ada hardware).
Berkas: `load_mod_model.py`. Tanggal: 2026-12-04

Spesifikasi yang dipakai (tidak diubah): antena A1-D2 (Rs 4.26 ohm, L 2.0 uH, Ctotal 68.9 pF, Rp 4.09 kohm, clamp 3.3 V), polaritas TX_MOD aktif-HIGH, saklar default OFF saat reset, subcarrier 847.5 kHz.

## 1. Prediksi

Dari D1 (`picc_tx_contract.md` bagian 7): kalau TX enable dibalik, saklar menyala saat reset, antena terbebani terus, dan reader melihat beban permanen.

## 2. Rangkaian konseptual

```
            +------------- antena (ant, TP1) -------------+
            |                                            |
         Rmod1 2k                                     Rmod2 1k
            |                                            |
   BSS123 (Q1) <- gate = LOAD1 AND TX_EN        BSS123 (Q2) <- gate = LOAD2 AND TX_EN
            |                                            |
           GND                                          GND

Gerbang: SN74LVC2G08 (AND ganda). Pull-down eksternal di setiap pin FPGA -> gerbang.
LOAD1/LOAD2 membawa pola Manchester + subcarrier dari RTL.
```

Referensi: OpenPICC v0.4 (Q1, Q2 BSS123; U13 SN74LVC2G08). Nilai Rmod tidak terbaca di skematik -> ASUMSI 2 kohm dan 1 kohm.

## 3. Hasil

### 3.1 Kedalaman modulasi (medan lemah, linear)

| Langkah | Rmod | Q saat ON | V antena (x V_ind) | Kedalaman |
|---|---|---|---|---|
| OFF | - | 15 | 15.0 | - |
| LOAD1 | 2 kohm | 6.6 | 6.6 | 38.7% |
| LOAD2 | 1 kohm | 4.2 | 4.2 | 55.4% |
| LOAD1+2 | 667 ohm | 3.1 | 3.1 | 64.5% |

### 3.2 Stres komponen (terburuk: antena di batas clamp 3.3 V)

Arus FET puncak 1.6-5.0 mA (batas BSS123 170 mA), Vds 3.3 V (batas 100 V), daya resistor maks 8.2 mW. Semua aman dengan margin besar.

### 3.3 Subcarrier 847.5 kHz

Setengah periode subcarrier 0.59 us, sedangkan tau antena 0.35 us (Q 15). Amplop hanya mencapai 68% ayunan penuh. Pada Q 30 tinggal 40%. Ini konsisten dengan usulan Q 10-20 di D1.

### 3.4 Fault: TX enable dibalik, bukti saklar OFF saat reset

| Keadaan | AND + pull-down, normal | AND + pull-down, EN dibalik | Tanpa AND, EN dibalik | AND tanpa pull-down |
|---|---|---|---|---|
| Power-up, FPGA belum dikonfigurasi | OFF | OFF | OFF | TIDAK PASTI |
| Reset aktif | OFF | OFF | ON (BAHAYA) | OFF |
| Idle, menunggu FDT | OFF | OFF | ON (BAHAYA) | OFF |
| Transmisi | ON | OFF | OFF | ON |

Kesimpulan:
- Dengan gerbang AND + pull-down, saklar TERBUKTI OFF saat reset, bahkan ketika EN dibalik. Fault EN dibalik hanya membuat kartu tidak bisa menjawab (gagal aman). Gejalanya reader tidak menerima ATQA, dan itu tertangkap oleh tes RF-16.
- Tanpa gerbang AND, fault yang sama menyalakan saklar saat reset dan idle. Ini alasan gerbang AND dipakai.
- Tanpa pull-down, gerbang tidak pasti saat FPGA belum dikonfigurasi.

## 4. Temuan baru: nilai pull-down

Kalau FPGA mengaktifkan pull-up internal saat konfigurasi (ASUMSI 10-50 kohm), pull-down eksternal dan pull-up internal membentuk pembagi tegangan:

| Pull-down | Pull-up 10k | Pull-up 20k | Pull-up 50k |
|---|---|---|---|
| 10 kohm | 1.65 V TIDAK PASTI | 1.10 V TIDAK PASTI | 0.55 V OK |
| 4.7 kohm | 1.06 V TIDAK PASTI | 0.63 V OK | 0.28 V OK |
| 2.2 kohm | 0.60 V OK | 0.33 V OK | 0.14 V OK |

(OK = di bawah 0.8 V, pasti terbaca LOW oleh gerbang LVC.)

D1 menulis pull-down "sekitar 10 kohm" (ASUMSI). Model menunjukkan nilai itu bisa gagal kalau pull-up internal FPGA kuat.

KEPUTUSAN (2026-12-04): pull-down 2.2 kohm. Alasan: tegangan saat konfigurasi paling tinggi 0.60 V untuk semua pull-up 10-50 kohm (selalu LOW). Harga: arus 1.5 mA dari pin FPGA saat HIGH, masih aman. Spesifikasi D1 diperbarui di picc_tx_contract.md Rev 0.5.

## 5. Keterbatasan

- Kedalaman modulasi dihitung linear (medan lemah). Pada medan kuat clamp sudah aktif, sehingga sebagian efek Rmod tertutup clamp dan kedalaman nyata lebih kecil. Belum dimodelkan.
- Nilai Rmod ASUMSI.
- Kapasitansi FET (Coss) diabaikan; bisa menggeser f0 saat saklar berganti.

## 6. Jawaban pertanyaan reviewer

(a) Asumsi yang bisa salah: Rmod, pull-up internal FPGA, model linear.
(b) Yang membuktikan model salah: simulasi RTL + model saklar yang menunjukkan gate = 1 saat reset.
(c) First divergence untuk fault EN dibalik: level gate FET (TP7) saat reset, sebelum frame apa pun.
(d) Belum tersedia: datasheet FPGA (perilaku pin saat konfigurasi), pengukuran fisik. (Model clamp + saklar bersamaan sudah dijalankan di ngspice, kasus tx01, bagian 8.)

## 8. Simulasi ngspice (simulator utama)

Netlist: `a3_load_mod.cir` (5 kasus). Jalankan: `ngspice -b a3_load_mod.cir`, lalu `python3 d2_ngspice_check.py`.

| Kasus | Isi | Prediksi |
|---|---|---|
| tx00 | normal, medan lemah | kedalaman sama dengan tabel 3.1 (38.7 / 55.4 / 64.5%); ayunan subcarrier sekitar 68% |
| tx01 | normal, medan kuat (clamp aktif) | kedalaman LEBIH KECIL dari tx00, karena clamp menutupi sebagian efek Rmod (keterbatasan bagian 5 yang sekarang bisa diukur) |
| tx02 | fault EN dibalik, dengan AND | gate tetap 0 V saat konfigurasi, reset, idle -> OFF |
| tx03 | fault EN dibalik, tanpa AND | gate 3.3 V saat reset/idle -> BAHAYA (harus tertangkap) |
| tx04 | FET tunggal dengan body diode | arus coil saat OFF turun, karena body diode menghantar di setengah siklus negatif |

Temuan desain dari netlist: satu FET ke GND di node antena yang AC punya body diode yang selalu menghantar saat tegangan antena negatif. Karena itu saklar dimodelkan dua arah (mewakili dua FET back-to-back). Kasus tx04 mengukur besar efeknya.

Hasil ngspice (ngspice-47, dijalankan 2026-12-07; dari `d2_ngspice_compare.csv`). Kedalaman = (A-B)/(A+B) dari arus coil peak-to-peak.

| Kasus | Gate saat reset | Kedalaman LOAD1 / LOAD2 / LOAD1+2 | Catatan | Sesuai prediksi? |
|---|---|---|---|---|
| tx00 | 0.00 V (OFF, aman) | 35.4 / 52.2 / 61.8% | Python 38.7 / 55.4 / 64.5%; ayunan subcarrier 83% (Python 68%) | YA (beda sekitar 3 poin) |
| tx01 | 0.00 V (OFF, aman) | 2.4 / 0.7 / 0.9% | clamp menelan hampir semua modulasi | YA arahnya, tetapi jauh lebih parah dari dugaan |
| tx02 | 0.00 V (OFF, aman) | 0.0 / 0.0 / 0.0% | kartu diam, tidak pernah memodulasi | YA |
| tx03 | 3.30 V (ON, BAHAYA) | 61.8 / 61.8 / 61.8% | saklar ON saat reset, modulasi terbalik | YA (fault tertangkap) |
| tx04 | 0.00 V (OFF) | 19.4 / 36.3 / 47.8% | arus coil saat OFF turun 33.2% karena body diode | YA |

Kesimpulan:
- tx02 vs tx03 membuktikan fungsi gerbang AND: fault EN dibalik yang sama hanya membuat kartu diam (dengan AND), atau menyalakan saklar saat reset (tanpa AND).
- tx04 membuktikan perlunya dua FET back-to-back.
- Beda tx00 dengan Python sekitar 3 poin. Dugaan: jendela ukur 5 us belum sepenuhnya settle. Belum diverifikasi.
- Temuan baru (tx01): di medan kuat, modulasi tinggal 0.7-2.4%. Ini menjadi isu terbuka #7 (lihat D3 dan tx_rf_release.md). Tier: MODEL, clamp di model keras.

## 7. Verdict reviewer

R2: (diisi R2)
