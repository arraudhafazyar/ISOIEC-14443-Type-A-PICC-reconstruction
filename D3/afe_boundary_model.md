# afe_boundary_model.md - A1-D3 model batas antena/AFE dalam rantai gabungan

Owner: Arraudha Fazya Ramadhani | Work package: A1-D3 | Revision: 0.1 | Reviewer: R4
Evidence tier: MODEL. RTL dan firmware = pengganti buatan A-owner (bukan RTL R1/R2). RF-PHYSICAL: NOT TESTED.
Berkas: `d3_link.py`, `d3_run.py` -> `afe_boundary_model.csv`; ngspice: `d3_rx_link.cir`, `d3_tx_link.cir`. Tanggal: 2026-12-04

Spesifikasi D1/D2 tidak diubah.

## 1. Apa yang disambung

```
reader (REQA / ANTICOLL / SELECT)
  -> A1 antena + clamp -> A2 detektor + comparator -> rx_pause_n
  -> RTL RX pengganti (counter di clock carrier, cek lebar pause) -> firmware pengganti
  -> RTL TX pengganti (FDT + Manchester + subcarrier) -> gerbang AND -> A3 saklar 1 kohm -> antena
  -> reader (deteksi subcarrier 847.5 kHz) -> oracle A4 (paritas, CRC, BCC)
```

Hasil utama: ketiga pertukaran LULUS (ATQA 04 00, UID 04 A2 B3 C4 + BCC D1, SAK 08 + CRC B6 DD).

## 2. Budget delay (propagation budget)

| Tahap | Delay | Status |
|---|---|---|
| Antena (tau = Q/(pi fc), Q 15) | 352 ns tau; 244 ns sampai 50% | MODEL |
| RX analog: awal pause -> edge turun rx_pause_n | 373 ns | MODEL (D2) |
| RX analog: akhir pause -> edge naik rx_pause_n | 111 ns | MODEL |
| Sinkronisasi RTL (2 flip-flop) | 147 ns | ASUMSI |
| Gerbang AND + FET | 15 ns | ASUMSI |
| Total tambahan FDT tanpa kompensasi | 517 ns | MODEL |

Temuan: tanpa kompensasi, FDT di antena terlambat 517 ns, melebihi batas sementara 0.5 us (ASUMSI, cek ISO). Usulan: RTL TX memulai 7 siklus carrier (516 ns) lebih awal. Dengan itu error FDT menjadi 1 ns. Ini usulan untuk tim RTL, bukan perubahan spesifikasi analog.

## 3. Fault yang disuntik di batas

| ID | Fault | Prediksi | Hasil | Ditangkap oleh |
|---|---|---|---|---|
| F-B1 | polaritas RX terbalik (comparator -> FPGA) | gagal | GAGAL di REQA: "pause" 98 siklus (7.2 us) ditolak | RTL RX (cek lebar pause 1-4 us) |
| F-B2 | detuning C+20%, medan sedang | lulus (antena tetap di-clamp) | LULUS | - |
| F-B3 | detuning C+20%, medan lemah | mungkin gagal (amplitudo tinggal 31%) | LULUS | - (lihat catatan) |
| F-B4 | pull-up comparator ke 5 V | data benar, pin kelebihan tegangan | 5.0 V > 3.6 V | cek level IO |

Fault wajib A1 (detuning C+20%): prediksi D1/D2 = f0 turun 8.7%, amplitudo di carrier tinggal 31% (Q 15). Di rantai gabungan percakapan tetap lulus, karena threshold relatif menyesuaikan level sinyal. Revisi asumsi: detuning di medan lemah lebih mengancam jangkauan baca (jarak) daripada decoding. Catatan: dioda dimodelkan dengan drop tetap 0.6 V. Pada medan lemah plus detuning, antena hanya sekitar 0.95 V puncak, dekat drop dioda; model dioda nyata bisa gagal di sini. Ini kandidat first divergence di ngspice. (ngspice D3 tidak menjalankan kasus detuning; masih terbuka.)

## 4. Pelajaran

- Fault level (5 V) tidak terlihat di data: decoder tetap benar. Hanya cek level IO yang menangkapnya. Jadi cek data saja tidak cukup untuk keselamatan pin.
- Cek lebar pause di RTL menangkap polaritas terbalik dengan jelas. Rekomendasi untuk R1: tolak pause di luar 1-4 us.

## 5. Hasil ngspice

`ngspice -b d3_rx_link.cir`, `ngspice -b d3_tx_link.cir`, lalu `python3 d3_ngspice_check.py`. Dijalankan 2026-12-07, ngspice-47. Hasil: `d3_ngspice_result.csv`.

Prediksi ngspice (ditulis SEBELUM dijalankan): RX ketiga frame lulus. TX medan lemah lulus dengan kedalaman sekitar 55%. TX medan kuat: kedalaman lebih kecil karena clamp menutupi efek saklar; reader mungkin masih lulus.

| Bagian | Frame | Hasil ngspice | Kedalaman modulasi | Sesuai prediksi? |
|---|---|---|---|---|
| RX | REQA | ok, short frame `0x26`; firmware jawab `04 00` | - | YA |
| RX | ANTICOLL | ok, `93 20`; firmware jawab `04 A2 B3 C4 D1` | - | YA |
| RX | SELECT | ok, `93 70 04 A2 B3 C4 D1` + CRC; firmware jawab `08 B6 DD` | - | YA |
| TX medan lemah | ATQA / UID / SAK | LULUS / LULUS / LULUS | 52.4 / 52.3 / 52.2% | YA (prediksi 55%) |
| TX medan kuat | ATQA / UID / SAK | GAGAL / GAGAL / GAGAL (SOF tidak ditemukan) | 4.5 / 4.9 / 4.7% | TIDAK |

First divergence TX medan kuat: kedalaman modulasi di antena (TP1/TP2), sebelum reader. Clamp +-3.3 V aktif terus dan menahan tegangan antena, sehingga saat saklar beban menutup tegangan tidak bisa turun lagi. Konsisten dengan D2 tx01 (0.7-2.4%).

Revisi asumsi: clamp tidak hanya melindungi pin, tetapi juga membatasi TX di medan kuat. Dicatat sebagai isu terbuka #7 (bukan perubahan spec). Tier: MODEL saja; clamp di model keras, rangkaian nyata bisa berbeda.

Catatan:
- Peringatan ngspice "non-increasing PWL time points" pada d3_tx_link.cir berasal dari dua pulsa gate yang berdekatan (selisih 2 ns). Tidak mengubah hasil medan lemah.
- Baris "Reference value" di log ngspice adalah keluaran sumber noise, bukan hasil.

## 6. Jawaban pertanyaan reviewer

(a) Asumsi yang bisa salah: delay sinkronisasi RTL, delay gerbang, model dioda, batas FDT 0.5 us.
(b) Yang membuktikan model salah: ngspice memberi kegagalan di frame yang lulus di Python, atau delay RX berbeda lebih dari 100 ns.
(c) First divergence untuk polaritas terbalik: lebar pause pertama di RTL RX (simbol #0).
(d) Belum tersedia: RTL R1/R2 asli, batas FDT dari ISO, pengukuran fisik.
(e) Hasil cek (b): ngspice TIDAK memberi kegagalan di frame RX atau TX medan lemah yang lulus di Python. Kegagalan hanya di TX medan kuat, kasus yang di Python tidak dimodelkan (model TX linear, tanpa clamp).

## 7. Verdict reviewer

R4: (diisi R4)
