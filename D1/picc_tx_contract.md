# picc_tx_contract.md - A3 PICC TX dan load modulation (draft D1)

Owner: Arraudha Fazya Ramadhani | Work package: A3-D1 | Revision: 0.5 (lihat bagian Perubahan Rev 0.3 dan Rev 0.5) | Reviewer: R2
Evidence tier: MODEL | Sumber angka: `d1_models.py` | Tanggal: 2026-12-03

Catatan: parameter protokol adalah angka belajar; cocokkan dengan ISO/IEC 14443-2/-3 terkontrol sebelum G1.

## 1. Jalur dari bit ke reader

```
Firmware 8051 (F*) -> TX FIFO + CRC (R3) -> FDT scheduler (R2/R4) -> Manchester + subcarrier (RTL)
   -> pin FPGA TX_MOD -> load switch (A3) -> antena (A1) -> medan reader "tersedot" -> reader mendeteksi
```

Kartu tidak memancarkan apa pun. Load switch menyambungkan beban ke antena, sehingga kartu menyedot sedikit lebih banyak energi. Reader melihat perubahan kecil ini.

## 2. Angka dasar (106 kbps)

| Parameter | Nilai | Status |
|---|---|---|
| Subcarrier | fc/16 = 847.5 kHz | MODEL |
| Durasi 1 bit | 128/fc = 9.44 us = 8 siklus subcarrier | MODEL |
| FDT (bit terakhir dari reader = 1) | 1236/fc = 91.15 us | MODEL, cek spesifikasi |
| FDT (bit terakhir dari reader = 0) | 1172/fc = 86.43 us | MODEL, cek spesifikasi |
| Sideband di antena | fc +- 847.5 kHz | MODEL |

## 3. Pengodean Manchester (versi belajar)

- D (logika 1): subcarrier ON di paruh pertama bit, OFF di paruh kedua.
- E (logika 0): OFF di paruh pertama, ON di paruh kedua.
- F: tanpa modulasi sepanjang bit.
- Start of frame = D, end of frame = F.
- Contoh ATQA byte 0x04 (LSB dulu): DEEDEEEEEF. Bit paritas belum dimasukkan (milik RTL, R2).

## 4. Keterkaitan dengan antena (A1)

Amplitudo sideband +-847.5 kHz setelah melewati antena (puncak = 1):

| Loaded Q | Sideband relatif |
|---|---|
| 10 | 0.64 |
| 20 | 0.38 |
| 30 | 0.26 |
| 60 | 0.14 |

Q tinggi meredam jawaban kartu. Ini salah satu alasan usulan loaded Q sekitar 10-20 di afe_icd.md bagian 7.

## 5. Kontrak polaritas T/R (USULAN, sepakati dengan R2 dan A1)

| Sinyal | Arah | Arti | Polaritas |
|---|---|---|---|
| `TX_MOD` | FPGA -> load switch | gerbang beban | HIGH = beban tersambung (modulasi ON) |
| `TX_EN` | FPGA -> load switch (opsional) | izin transmisi | HIGH = boleh modulasi |
| Aturan T/R | - | kartu tidak boleh memodulasi saat reader sedang mengirim (RX aktif) | RTL menahan `TX_MOD` = LOW sampai FDT tercapai |

Status: keputusan sepihak owner untuk latihan, belum dikonfirmasi dengan R2.

## 6. Kontrak safe disable

Load switch harus OFF pada semua kondisi berikut:

| Kondisi | Kenapa berbahaya kalau ON | Mekanisme yang menjamin OFF |
|---|---|---|
| Power-up, FPGA belum terkonfigurasi | pin FPGA bisa mengambang atau ber-pull-up internal | resistor pull-down eksternal 2.2 kohm di setiap pin FPGA ke gerbang (Rev 0.5) |
| Reset (global/firmware) | RTL bisa menahan state lama | register `TX_MOD` direset ke 0 secara sinkron |
| Firmware hang / watchdog | modulasi bisa macet ON | `TX_MOD` hanya bisa ON di dalam jendela waktu dari FDT scheduler; ada batas durasi frame |
| Medan reader hilang | - | tidak perlu modulasi; OFF |

Pastikan pull-up internal pin FPGA saat konfigurasi tidak mengalahkan pull-down eksternal: ASUMSI: sebagian FPGA bisa mengaktifkan pull-up lemah saat konfigurasi. Karena itu dipakai pull-down eksternal 2.2 kohm (Rev 0.5; sebelumnya ASUMSI sekitar 10 kohm) dan polaritas aktif-HIGH, sehingga pin mengambang/lemah = OFF. Wajib dicek di datasheet FPGA yang dipakai (RF-13).

## 7. Fault A3: TX enable dibalik

Prediksi: kalau polaritas dibalik, saat reset `TX_MOD` = 0 justru menyalakan load switch. Akibat:
1. Antena terbebani terus -> tegangan yang masuk ke kartu turun -> kartu bisa tidak menyala atau terus reset.
2. Reader melihat medan "tersedot" permanen, bukan pola modulasi -> tidak ada jawaban sah, dan bisa mengganggu deteksi kartu lain.
3. First divergence: level gate load switch (TP7) saat reset, sebelum ada frame apa pun. Bukan di log reader.

Bukti yang diharapkan saat D2-D3 (simulasi): TP7 = OFF selama reset, dilihat di simulasi RTL dan model ngspice saklar beban.

## 8. Test point tambahan

| TP | Lokasi | Yang diukur | Nilai harapan |
|---|---|---|---|
| TP7 | gate load switch | level kontrol | LOW saat reset/power-up |
| TP8 | node antena saat modulasi | kedalaman modulasi | dari simulasi switched-load ngspice (D2) |

## 9. Evidence yang belum tersedia

Komponen load switch, nilai beban modulasi, kedalaman modulasi nyata, perilaku pin FPGA sebelum konfigurasi. Tidak ada klaim RF-PHYSICAL.

## 11. Perubahan Rev 0.3 (setelah dibandingkan dengan OpenPICC)

Referensi rangkaian: OpenPICC v0.4 (Meriac & Welte, 2007), skematik OpenPICC_Bm117_3_SCH.pdf, lisensi CC BY-SA 2.0 DE. Nilai komponen dibaca dari skematik; sebagian tidak terbaca jelas dan ditandai.

| Bagian | OpenPICC v0.4 | Kontrak ini |
|---|---|---|
| Saklar beban | 2x N-FET BSS123 (100 V, 170 mA) | 1x N-MOSFET logic-level (ASUMSI) |
| Gerbang logika | SN74LVC2G08 (gerbang AND ganda), sinyal MOD, CARRIER, LOAD1, LOAD2 | belum ada |
| Kedalaman modulasi | 3 langkah, dipilih 2 pin GPIO | satu level |
| Subcarrier | dibuat digital: pola 1010 pada 2 x 847.5 kHz = 1.695 MHz | dibuat RTL (sama) |

Perubahan:
1. Kedalaman modulasi bisa diatur (LOAD1/LOAD2, 2 FET paralel = 3 langkah). Alasan: modulasi terlalu kecil -> reader tidak mendeteksi; terlalu besar -> menarik energi berlebih dari medan. Kedalaman dipilih di bench (D2-D4).
2. Safe disable diperkuat dengan gerbang AND: FET hanya ON kalau MOD = 1 DAN sinyal izin = 1. Kalau salah satu 0 (termasuk saat reset), FET OFF. Pull-down eksternal di bagian 6 tetap dipakai.
3. Catatan: di OpenPICC, sinyal CARRIER ikut masuk gerbang. Fungsi pastinya (apakah saklar disinkronkan dengan carrier) tidak terbaca jelas dari skematik; ditandai TBD.
4. BARU (fault tambahan): salah satu jalur LOAD macet ON -> kedalaman modulasi permanen salah. Dideteksi di TP7/TP8.

## 12. Verifikasi tanpa hardware

Bukti A3 berasal dari simulasi: model ngspice saklar beban (BSS123, referensi OpenPICC) untuk kedalaman modulasi, dan simulasi RTL untuk polaritas, reset, dan FDT. RF-PHYSICAL: NOT TESTED (tidak ada hardware).

## 13. Perubahan Rev 0.5 (keputusan pull-down)

| Item | Sebelum | Sesudah | Dasar |
|---|---|---|---|
| Pull-down eksternal pin FPGA -> gerbang | sekitar 10 kohm (ASUMSI) | 2.2 kohm | Model A3-D2 (`load_mod_model.py` bagian 5): dengan pull-up internal FPGA 10-50 kohm, 10 kohm memberi 0.55-1.65 V (bisa di atas batas LOW 0.8 V), sedangkan 2.2 kohm memberi paling tinggi 0.60 V (selalu LOW). Harga: arus 1.5 mA saat pin HIGH (3.3 V / 2.2 kohm), masih jauh di bawah kemampuan pin LVCMOS33 |

Diputuskan oleh owner (didelegasikan), 2026-12-04. Tetap wajib dicek dengan datasheet FPGA yang dipakai (RF-13).

## 10. Verdict reviewer

R2: **[diisi R2]**
