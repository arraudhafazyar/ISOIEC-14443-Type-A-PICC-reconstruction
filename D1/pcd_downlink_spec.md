# pcd_downlink_spec.md - A2 PCD downlink dan RX AFE (draft D1)

Owner: Arraudha Fazya Ramadhani | Work package: A2-D1 | Revision: 0.3 (lihat bagian Perubahan Rev 0.3) | Reviewer: R1
Evidence tier: MODEL | Sumber angka: `d1_models.py` | Tanggal: 2026-12-03

Catatan: semua parameter protokol adalah angka belajar. Cocokkan dengan dokumen ISO/IEC 14443-2 terkontrol sebelum dibekukan di G1.

## 1. Apa yang terjadi di downlink

Reader (PCD) mengirim data ke kartu dengan mematikan carrier sebentar (ASK ~100%, disebut "pause"). Posisi pause di dalam tiap bit menentukan isi bit (pengodean Modified Miller). Kartu harus mengubah pause itu jadi sinyal digital yang bersih.

```
Antena (A1) -> limiter -> envelope detector (RC) -> filter -> comparator (Vth) -> pin FPGA RX -> RTL decoder (R1)
```

## 2. Angka dasar (106 kbps)

| Parameter | Nilai | Status |
|---|---|---|
| Carrier fc | 13.56 MHz | standar |
| Durasi 1 bit | 128/fc = 9.44 us | MODEL |
| Lebar pause nominal | 2.5 us | ASUMSI (cek rentang di spesifikasi) |
| Posisi pause X | 64/fc = 4.72 us setelah awal bit | MODEL |
| Posisi pause Z | awal bit | MODEL |
| Celah carrier minimum antar-pause | 6.94 us (pause 2.5 us) | MODEL |

## 3. Aturan Modified Miller (versi belajar)

- X = pause di tengah bit; Y = tanpa pause; Z = pause di awal bit.
- Start of frame = Z.
- Logika 1 = X.
- Logika 0 = Y, kecuali sesudah start of frame atau sesudah 0 lain -> Z.
- End of frame = logika 0 lalu Y.

## 4. Sepuluh kasus waveform

| ID | Kasus | Bit (LSB dulu) | Urutan | Tujuan |
|---|---|---|---|---|
| W01 | REQA 0x26 (7 bit) | 0110010 | ZZXXYZXYZY | frame nominal pertama |
| W02 | satu bit 1 | 1 | ZXYY | X dasar |
| W03 | satu bit 0 | 0 | ZZZY | aturan Z sesudah SOF |
| W04 | dua 0 berturut | 100 | ZXYZZY | aturan Z sesudah 0 |
| W05 | 1 lalu 0 | 10 | ZXYZY | Y sesudah 1 |
| W06 | selang-seling | 1010 | ZXYXYZY | transisi berganti |
| W07 | semua 1 (0xFF) | 11111111 | ZXXXXXXXXYY | pause rapat terus |
| W08 | semua 0 (0x00) | 00000000 | ZZZZZZZZZZY | Z beruntun |
| W09 | threshold digeser | W01 | sama | lihat bagian 5 |
| W10 | Q antena tinggi (60) | W01 | sama | amplop lambat, pause menyempit/hilang |

Gambar waveform per kasus: a2_w01_waveform.png (W01, Q = 30, tiga threshold). Kasus lain: jalankan `d1_models.py`.

## 5. Respons amplop dan threshold (fault A2: geser threshold)

Model: amplop turun eksponensial saat pause dan naik lagi sesudahnya, tau_total = tau_antena + tau_detektor (tau_antena = Q/(pi*fc), tau_detektor = 0.3 us ASUMSI). Pendekatan 1 kutub, kasar.

Lebar pause yang terlihat di keluaran comparator (pause asli 2.5 us):

| Q | tau_total | Vth = 0.3 | Vth = 0.5 | Vth = 0.7 |
|---|---|---|---|---|
| 10 | 0.53 us | 2.04 us | 2.49 us | 2.95 us |
| 30 | 1.00 us | 1.56 us | 2.41 us | 3.26 us |
| 60 | 1.71 us | 0.60 us | 2.05 us | 3.50 us |

Arti:
- Threshold naik -> comparator "melihat" pause lebih awal dan lebih lama -> pause terukur lebih lebar.
- Threshold turun -> pause terukur lebih sempit; dengan Q tinggi bisa hampir hilang (0.60 us).
- Edge digital pertama yang berubah: edge turun (awal pause) bergeser lebih dulu, karena comparator memotong amplop yang sedang turun. Edge naik juga bergeser, ke arah berlawanan.
- Bahaya: error threshold bisa tampak seperti error bit di RTL (R1), padahal sumbernya analog. Itu sebabnya first divergence dicari di TP3/TP4 (lihat afe_icd.md), bukan di keluaran decoder.

## 6. Kontrak polaritas (USULAN, sepakati dengan R1 dan A1)

| Sinyal | Arti | Level |
|---|---|---|
| `rx_env` (TP3) | amplop analog | tinggi = carrier ada |
| `rx_pause_n` (TP4 -> pin FPGA RX) | keluaran comparator | HIGH = carrier ada, LOW = pause (aktif LOW) |
| Saat tidak ada medan | - | `rx_pause_n` = LOW terus; RTL harus menganggapnya "tidak ada frame", bukan aliran Z |

Status: keputusan sepihak owner untuk latihan, belum dikonfirmasi dengan R1.

## 7. Kebutuhan desain AFE RX (turunan model)

- tau_total harus jauh lebih kecil dari lebar pause (target <= 0.5 us) tetapi jauh lebih besar dari periode carrier (74 ns) supaya riak 13.56 MHz tersaring.
- Threshold di sekitar 50% amplop paling tahan terhadap perubahan Q. Threshold tetap (absolut) berbahaya karena amplitudo antena berubah dengan jarak; usulan: threshold relatif terhadap amplop rata-rata. Status: USULAN.
- Hysteresis comparator dibutuhkan agar sisa riak carrier tidak menghasilkan glitch. Nilai: TBD.

## 8. Evidence yang belum tersedia

Lebar pause nyata reader RC522, waveform nyata di TP3/TP4, komponen comparator, tau detektor sebenarnya. Tidak ada klaim RF-PHYSICAL.

## 9. Falsification

Di simulasi (ngspice / d1_models.py): kalau pause di TP4 berubah lebar ketika hanya Q antena diubah (threshold tetap), model amplop ini benar arah. Kalau lebar pause tidak bergantung pada Q sama sekali, berarti detektor (bukan antena) yang mendominasi tau.

## 11. Perubahan Rev 0.3 (setelah dibandingkan dengan OpenPICC)

Referensi rangkaian: OpenPICC v0.4 (Meriac & Welte, 2007), skematik OpenPICC_Bm117_3_SCH.pdf, lisensi CC BY-SA 2.0 DE. Nilai komponen dibaca dari skematik; sebagian tidak terbaca jelas dan ditandai.

Rantai RX OpenPICC mengonfirmasi arsitektur D1:

| Tahap | OpenPICC v0.4 | Spec ini |
|---|---|---|
| Demodulator | dioda BAS216 | envelope detector RC |
| Filter | op-amp OPA4354: tahap non-inverting + low-pass, gain 1:1 (R 10 kohm, C 10 pF / 15 nF) | filter, tau_detektor 0.3 us (ASUMSI) |
| Digitalisasi | comparator LM211 | comparator, Vth sekitar 50% |
| Clock | PLL CD74HCT7046A memulihkan carrier | BELUM ADA di D1 -> ditambahkan |

Perubahan:
1. BARU: pemulihan clock carrier. Saat pause, carrier hilang, jadi tidak ada clock 13.56 MHz. Butuh PLL yang tetap berjalan selama pause, lalu bit clock = fc/128. Clock bit disejajarkan ulang oleh edge turun pertama dari data (cara OpenPICC). Kontrak antarmuka: IF-6 di afe_icd.md.
2. BARU: catatan output comparator. LM211 memiliki output open-collector, jadi butuh resistor pull-up ke rel IO FPGA (3.3 V). Level HIGH ditentukan pull-up, bukan suplai comparator.
3. BARU (fault tambahan W11): PLL drift / kehilangan lock selama pause panjang. OpenPICC mencatat drift PLL sebagai masalah nyata dan mengusulkan sample-and-hold di loop PLL.
4. Usulan kontrol: threshold atau offset diatur lewat DAC (OpenPICC memakai AD5300 lewat SPI, fungsi pastinya tidak terbaca jelas). Ini mendukung usulan threshold relatif di bagian 7.

## 12. Verifikasi tanpa hardware

Semua bukti A2 berasal dari simulasi: `d1_models.py` dan `plot_w01.py` (MODEL), lalu model ngspice rantai RX dengan komponen referensi OpenPICC (D2), lalu stimulus ke RTL RX dalam simulasi (D3, RTL-SIM). RF-PHYSICAL: NOT TESTED (tidak ada hardware).

## 10. Verdict reviewer

R1: **[diisi R1]**
