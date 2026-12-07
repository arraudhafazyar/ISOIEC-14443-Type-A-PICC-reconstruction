# afe_icd.md - A1 antena / matching / AFE / FPGA boundary (D1)

Owner: Arraudha Fazya Ramadhani | Work package: A1-D1 | Revision: 0.3 draft (lihat bagian Perubahan Rev 0.3) | Reviewer: R4
Evidence tier: MODEL. Proyek ini tanpa hardware: semua nilai berasal dari referensi rangkaian orang lain atau hitungan, dan diverifikasi dengan simulasi. RF-PHYSICAL: NOT TESTED (tidak ada hardware).
Test ID: A1-D1-T01 | Source commit: belum di-commit | Tanggal: 2026-12-03

Cara membaca: teks **tebal dalam kurung siku** adalah bagian yang harus kamu isi atau putuskan sendiri.
Status tiap angka: `ASUMSI` / `MODEL` (dihitung) / `TERUKUR` / `DATASHEET` / `TBD`. Jangan menulis `TBD` atau `ASUMSI` sebagai fakta.

## 1. Boundary

![Diagram boundary A1: antena, matching, limiter, AFE, comparator, pin FPGA](a1_boundary.png)

Gambar: boundary antena / matching / AFE / FPGA. Sumber yang bisa diedit: `a1_boundary.dot` (Graphviz).

**Aturan keras: RF antena TIDAK BOLEH tersambung langsung ke pin FPGA.**

Gambar bagan kertasmu (rantai 4 tahap) dilampirkan di: a1_boundary.png (versi digital); sketsa tangan opsional

## 2. Model listrik antena

| Parameter | Simbol | Nilai | Status |
|---|---|---|---|
| Induktansi koil | L | 2.0 uH | ASUMSI (tidak diukur, tanpa hardware) |
| Hambatan seri | Rs | 11.4 ohm (ekuivalen, dari Q_loaded = 15) | ASUMSI |
| Kapasitor tuning | Ctune | 60.9 pF (= Ctotal 68.9 pF - Cpar); diwujudkan sebagai trimmer variabel 4.5-70 pF seperti C1 OpenPICC | MODEL + REFERENSI |
| Kapasitansi liar PCB/chip | Cpar | 8 pF | ASUMSI |
| Frekuensi resonansi | f0 = 1/(2*pi*sqrt(L*Ctotal)) | target 13.56 MHz | MODEL |
| Loaded Q | Q | 30 (nilai contoh untuk model) | ASUMSI |
| Bandwidth | BW = f0/Q | 452 kHz (f0 = 13.56 MHz, Q = 30) | MODEL |

Ctotal = Ctune + Cpar (+ kapasitansi input AFE). Semua hitungan di atas diverifikasi dengan simulasi AC sweep ngspice pada D2 (pengganti VNA, karena tidak ada hardware).

## 3. Hasil model D1 (MODEL, sumber: a1_detune_model.py)

### 3.1 Fault C +20% (L tetap)

f0_baru/f0_lama = 0.9129, geser -8.713%, f0 baru = 12.379 MHz.

| Q | BW (kHz) | Amplitudo relatif di 13.56 MHz | Daya relatif |
|---|---|---|---|
| 10 | 1238 | 0.48 | 23% |
| 30 | 413 | 0.18 | 3.2% |
| 60 | 206 | 0.09 | 0.8% |

### 3.2 Toleransi kecil (C +3%, geser -1.47%)

Q=10 -> 0.96; Q=30 -> 0.75; Q=60 -> 0.49.

### 3.3 Toleransi C yang diizinkan (kriteria: amplitudo >= 0.707, turun 3 dB)

| Q | C boleh naik maks |
|---|---|
| 10 | 10.5% |
| 30 | 3.4% |
| 60 | 1.7% |

Kriteria -3 dB adalah pilihan model, bukan angka dari standar. Dipakai sementara karena -3 dB adalah definisi bandwidth yang sama dengan BW = f0/Q, jadi konsisten dengan bagian 2. Kriteria final bergantung pada tegangan minimum chip agar menyala (TBD, datasheet); kalau margin tegangan besar, kriteria boleh dilonggarkan.

### 3.4 Asumsi model

Satu resonator RLC, Q tetap, L tetap, amplitudo dinormalisasi (puncak = 1). Karena dinormalisasi, kenaikan tegangan puncak akibat Q tinggi tidak terlihat di tabel ini.

### 3.5 Bukti eksekusi (dijalankan oleh owner)

Perintah: `python3 -I a1_detune_model.py` | Lingkungan: Windows PowerShell, Python 3 (cek `python --version`) | Waktu: 2026-12-03 pagi
Hasil sesuai dengan hitungan tangan setelah koreksi (lihat A1-D1_learning_card.md). Simpan tangkapan layar di: screenshot_a1_detune_model.png

## 4. Level listrik per sambungan

| ID | Dari -> ke | Jenis sinyal | Vmax (puncak) | Batas penerima | Pelindung | Polaritas | Status |
|---|---|---|---|---|---|---|---|
| IF-1 | Antena -> limiter | analog, sinus 13.56 MHz + amplop data | 2.5-12.7 Vpk induksi; batas atas tanpa limiter 38-191 Vpk (bagian 5) | tidak ada, dijaga tahap berikutnya | limiter | - | TBD |
| IF-2 | Limiter -> AFE/envelope | analog, sinus terpotong | harus <= batas input AFE | 3.3 V _(ASUMSI latihan)_ | dioda Schottky ke rel + shunt clamp 3.3 V _(ASUMSI latihan)_ | - | TBD |
| IF-3 | AFE/envelope -> comparator | analog (amplop) | harus <= batas input comparator | 0 s/d 3.3 V (suplai 3.3 V) _(ASUMSI latihan)_ | limiter | - | TBD (milik A2) |
| IF-4 | Comparator -> pin FPGA RX | digital 0/1 | <= Vmax pin FPGA | LVCMOS33, jaga <= 3.3 V _(ASUMSI latihan)_ | tahap sebelumnya, resistor seri | HIGH = carrier ada, LOW = pause (keputusan sepihak owner untuk latihan, belum dikonfirmasi) | TBD |
| IF-5 | Pin FPGA TX enable -> load switch | digital 0/1 | sesuai IO bank | N-MOSFET logic-level, VGS(th) < 2 V _(ASUMSI latihan)_ | - | aktif-HIGH (keputusan sepihak owner untuk latihan, belum dikonfirmasi); default OFF saat reset | TBD |
| IF-6 | Pemulih carrier (PLL) -> pin FPGA CLK | digital clock 13.56 MHz | sesuai IO bank | <= Vmax pin FPGA | buffer logika | - | TBD (BARU Rev 0.3) |
| IF-7 | Field strength -> ADC (opsional) | analog DC | 0 | <= input ADC | penskala/offset | - | TBD (BARU Rev 0.3, opsional) |

Chip yang dipakai: FPGA belum ditentukan (diasumsikan IO bank 3.3 V LVCMOS33), AFE/comparator belum ditentukan (diasumsikan suplai 3.3 V). Semua batas di tabel ini ASUMSI sampai ada datasheet.

## 5. Risiko tegangan

- Mekanisme: koil di medan reader menghasilkan tegangan induksi `V ~ 2*pi*f*N*A*B`. Saat resonansi tepat, tegangan puncak naik seiring Q.
- Kasus terburuk: antena dekat reader dan tepat resonansi (medan kuat, Q tinggi).
- Perkiraan tegangan puncak antena (antena CONTOH: N = 4, A = 70 x 40 mm, Q_loaded = 15, sumber `d1_models.py`):

| Medan H | V induksi (puncak) | Batas atas resonan tanpa limiter |
|---|---|---|
| 1.5 A/m | 2.5 V | 38 V |
| 7.5 A/m | 12.7 V | 191 V |

  Batas atas memakai model linear (V = Q x V_induksi). Nilai nyata lebih kecil karena chip dan limiter membebani antena, tapi angka ini menunjukkan tegangan bisa jauh di atas 3.3 V. Kesimpulan: limiter WAJIB. Status: MODEL dari ASUMSI; rentang H harus dicek dengan referensi Type-A terkontrol.
- Aturan: limiter harus aktif sebelum tegangan mencapai AFE, comparator, dan pin FPGA.
- Kalau limiter gagal, tahap tepat setelahnya (input AFE/comparator) rusak pertama, lalu bisa merambat ke pin FPGA.
- Q tinggi: tegangan puncak besar, tetapi detuning kecil saja sudah merusak sinyal (bagian 3.2 dan 3.3).

## 6. TP map (test point)

| TP | Lokasi | Yang diukur | Alat | Nilai harapan | Catatan keselamatan |
|---|---|---|---|---|---|
| TP1 | node antena | amplitudo, f0 | ngspice AC sweep (pengganti VNA) | f0 = 13.56 MHz, BW sekitar 900 kHz (Q = 15) | probe menambah C dan menggeser f0 (Ch 0, bagian probe); jangan sambung ke FPGA |
| TP2 | keluaran limiter | puncak setelah dipotong | ngspice transient | <= 3.3 V _(ASUMSI latihan)_ | ukur hanya saat bench aman (G0) |
| TP3 | masukan comparator | amplop analog | ngspice transient / d1_models.py | amplop 0-3.3 V, pause turun di bawah 50% | - |
| TP4 | keluaran comparator | level 0/1, polaritas | ngspice transient / d1_models.py | 0 / 3.3 V | - |
| TP5 | pin FPGA RX | level logika | simulasi RTL (waveform VCD) | HIGH >= 2.0 V, LOW <= 0.8 V (LVCMOS33, ASUMSI) | lewat resistor seri |
| TP9 | keluaran PLL (IF-6) | frekuensi clock, lock saat pause | model PLL (simulasi) | 13.56 MHz, tetap stabil selama pause 2.5 us | BARU Rev 0.3 |
| TP6 | GND referensi | referensi probe | - | 0 V | satu titik ground yang sama |

## 7. Detuning dan pilihan Q

- Toleransi C nyata: TBD. Sumbernya toleransi kapasitor di BOM (umumnya beberapa persen) ditambah pergeseran karena tangan/material. Tanpa hardware: dipakai toleransi kapasitor dari referensi OpenPICC (5%, NP0) dan disimulasikan sebagai sweep C (D2). Kalau toleransi nyata > 3.4%, Q = 30 terlalu rapuh (bagian 3.3).
- Pengaruh Q ke A2 dan A3 (sumber: d1_models.py):

| Q | BW (kHz) | tau amplop antena (us) | Amplitudo sideband +-847.5 kHz |
|---|---|---|---|
| 10 | 1356 | 0.23 | 0.64 |
| 20 | 678 | 0.47 | 0.38 |
| 30 | 452 | 0.70 | 0.26 |
| 60 | 226 | 1.41 | 0.14 |

- Usulan awal: loaded Q target sekitar 10-20, bukan 30 atau lebih. Alasan: (1) toleran detuning, (2) amplop cukup cepat untuk pause sekitar 2.5 us (A2), (3) sideband jawaban kartu tidak terlalu teredam (A3). Harga yang dibayar: tegangan puncak saat tepat resonansi lebih kecil, jadi jarak baca lebih pendek. Status: USULAN, harus disepakati dengan A2/A3 dan dicek dengan pengukuran D2.

## 8. Evidence yang belum tersedia

- L, Rs, Ctune, Cpar, Q asli: tidak bisa diukur (tanpa hardware). Dipakai nilai referensi/asumsi; RF-PHYSICAL: NOT TESTED (tidak ada hardware).
- Tegangan puncak antena nyata: hanya hitungan model. Batas komponen: dari datasheet komponen referensi (bagian 13).
- Tidak ada klaim RF-PHYSICAL.
- Datasheet FPGA, AFE, comparator, dan load switch belum ada; semua batas tegangan di bagian 4 adalah ASUMSI.
- Nilai medan H 1.5-7.5 A/m diambil sebagai rentang belajar; cek dengan referensi Type-A terkontrol.

## 9. Hal yang akan membuktikan modelku salah (falsification)

1. Simulasi ngspice (D2), dibuat terpisah dari rumus: kalau f0 hasil AC sweep menyimpang dari f0 rumus lebih dari setengah BW, berarti rumus atau asumsi rangkaian (Cpar, Rs) yang salah.
2. Membedakan model salah vs simulasi salah: tambahkan kapasitansi probe (misalnya 10 pF) di netlist. Kalau f0 bergeser, efek cara ukur terlihat dan bisa dikoreksi. Verifikasi fisik (VNA, loop kopling) adalah rencana kalau hardware tersedia; saat ini RF-PHYSICAL: NOT TESTED (tidak ada hardware).
3. Fault C +20%: pasang kapasitor tambahan sekitar 20% Ctune. Prediksi: f0 turun sekitar 8.7%. Kalau hasilnya jauh berbeda, rumus atau asumsi L tetap yang salah.

## 10. Catatan fault (C +20%)

Prediksi 09:23 (kualitatif): f0 turun; BW sempit dan sensitif. Model: f0 turun 8.7% ke 12.38 MHz; Q=30 amplitudo 0.18. Revisi: istilah "cutoff" menjadi "resonant frequency"; BW = f0/Q (Q turun, BW naik).

## 12. Perubahan Rev 0.3 (setelah dibandingkan dengan OpenPICC)

Referensi rangkaian: OpenPICC v0.4 (Meriac & Welte, 2007), skematik OpenPICC_Bm117_3_SCH.pdf, lisensi CC BY-SA 2.0 DE. Nilai komponen dibaca dari skematik; sebagian tidak terbaca jelas dan ditandai.

| # | Perubahan | Alasan |
|---|---|---|
| 1 | Ctune diwujudkan sebagai trimmer variabel (4.5-70 pF) | OpenPICC memakai C1 4.5-70 pF untuk tuning; cocok dengan langkah "retune and record" di Figure A1-02. Nilai 60.9 pF hasil model D1 masuk rentang ini |
| 2 | Antena tidak dipakai untuk memberi daya | OpenPICC (dan board FPGA kita) memakai suplai sendiri (5 V/3.3 V). Akibatnya: detuning tidak membuat "kartu mati", tetapi membuat sinyal RX terlalu lemah dan jawaban TX terlalu kecil. Diagnosis fault C +20% diperbarui dengan arti ini |
| 3 | Sambungan baru IF-6: clock carrier hasil PLL ke FPGA | Reader memakai ASK 100%, jadi carrier hilang saat pause. OpenPICC memakai PLL (CD74HCT7046A) supaya clock 13.56 MHz tetap ada. Tanpa ini, timing bit (fc/128) dan FDT tidak bisa dihitung |
| 4 | Sambungan baru IF-7 (opsional): field strength ke ADC | OpenPICC mengukur kuat medan lewat ADC; berguna untuk tes jarak (RF-06) |
| 5 | Rating dioda demodulator dicatat | OpenPICC memakai BAS216 (75 V). Tegangan antena tanpa limiter di bagian 5 (sampai sekitar 191 Vpk, model linear) melebihi rating ini, jadi limiter tetap wajib |

Yang tetap sama: model resonansi, hasil C +20%, toleransi C, usulan loaded Q, aturan "RF tidak boleh ke pin FPGA".

Keputusan: target resonansi tetap 13.56 MHz sesuai spesifikasi. Panduan coil NXP menyarankan resonansi berbeban sedikit di atas 13.56 MHz untuk chip kartu komersial (17 pF); dicatat sebagai informasi referensi saja, tidak mengubah spesifikasi ini.

## 13. Sumber nilai dan metode verifikasi tanpa hardware

| Item | Nilai di dokumen | Sumber | Diverifikasi dengan |
|---|---|---|---|
| Target f0 | 13.56 MHz | standar ISO 14443 (spesifikasi, tidak diubah) | rumus + ngspice AC sweep |
| L, Cpar | 2.0 uH, 8 pF | ASUMSI (tidak ada referensi nilai coil yang cocok) | ngspice AC sweep |
| Ctune | 60.9 pF, trimmer 4.5-70 pF | OpenPICC v0.4 (C1) | ngspice sweep posisi trimmer |
| Toleransi kapasitor | 5%, NP0 | OpenPICC v0.4 (C2, C6) | sweep C di d1_models.py / ngspice |
| Loaded Q | usulan 10-20 | hitungan D1; desain pembanding memakai Q rendah (laporan FPGA RFID MIT 2023: matching menurunkan Q ke sekitar 2) | d1_models.py |
| Dioda demodulator | BAS216 | OpenPICC v0.4 (D1) | model dioda ngspice |
| Filter RX | OPA4354, R 10 kohm, C 10 pF / 15 nF | OpenPICC v0.4 (lembar 2) | ngspice transient |
| Comparator | LM211 (open-collector, pull-up ke 3.3 V) | OpenPICC v0.4 (U7) | ngspice transient |
| Load switch | BSS123 x2, gerbang SN74LVC2G08 | OpenPICC v0.4 (Q1, Q2, U13) | ngspice switched-load |
| PLL | CD74HCT7046A | OpenPICC v0.4 (U14) | model perilaku PLL |
| Medan H | 1.5-7.5 A/m | rentang belajar (cek dokumen ISO terkontrol) | d1_models.py |

Semua tes fisik di rf_testplan.csv punya versi simulasi (kolom `metode_tanpa_hardware`).

## 11. Verdict reviewer

R4: **[diisi R4: PASS / CONDITIONAL / FAIL / NOT TESTED]**
