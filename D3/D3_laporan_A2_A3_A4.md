# D3 - laporan A2, A3, A4 (rantai percakapan gabungan)

Owner: Arraudha Fazya Ramadhani | Tanggal: 2026-12-04 | Evidence tier: MODEL
RTL dan firmware = pengganti buatan A-owner, karena RTL R1/R2 dan firmware tidak tersedia. Bukan RTL-SIM.
Semua angka dari `python d3_run.py`. Spesifikasi D1/D2 tidak diubah.

Percakapan yang diuji: REQA -> ATQA (04 00); ANTICOLL (93 20) -> UID + BCC (04 A2 B3 C4 D1); SELECT (golden) -> SAK + CRC (08 B6 DD).

---

## A2-D3: rx_sweep.csv (reviewer R1)

Instruksi: beri stimulus independen ke RX, cek bit yang terbaca, variasikan fase, clipping, threshold, lalu klasifikasikan first divergence.

| ID | Variabel | Percakapan | First divergence |
|---|---|---|---|
| S00 | baseline | LULUS | - |
| S01/S02 | threshold 0.3 / 0.7 | LULUS | - |
| S03/S04 | threshold 0.15 / 0.85 (ekstrem) | LULUS | - |
| S05-S07 | noise 2 / 10 / 20% | LULUS | - |
| S08 | noise 30% | GAGAL | analog: edge palsu/hilang di TP4 |
| S09/S10 | fase 90 / 180 | LULUS | - |
| S11/S12 | medan lemah / kuat | LULUS | - |
| S13-S15 | jitter reader 50 / 200 / 500 ns | LULUS | - |
| S16/S17 | detuning C+20% (sedang / lemah) | LULUS | - |
| S18 | polaritas RX terbalik | GAGAL | RTL RX: lebar pause tidak sah, simbol #0 |

Fault wajib (geser threshold, prediksi edge digital pertama yang berubah): di D2 terbukti edge turun pertama (SOF) bergeser lebih dulu. Di D3, bahkan threshold 0.15 dan 0.85 tetap lulus. Alasannya, RTL membaca POSISI pause relatif terhadap pause pertama (SOF), sehingga pergeseran yang sama di semua pause saling menghapus. Batas margin RX yang terlihat ada di noise (gagal di 30%), bukan di threshold.

Prediksi vs hasil yang berbeda: threshold 0.15 diprediksi mungkin ditolak cek lebar pause, ternyata lulus (pause 2.05 us masih di dalam jendela 1-4 us).

## A3-D3: tx_afe_timing.csv (reviewer R2)

Instruksi: sambungkan TX dan FDT ke model saklar, ukur latency, polaritas salah, dan kegagalan saat reset.

| ID | Kasus | Percakapan | Error FDT di antena |
|---|---|---|---|
| T00 | normal, tanpa kompensasi | LULUS | +517 ns (melebihi batas sementara 0.5 us) |
| T01 | normal, kompensasi 7 siklus | LULUS | +1 ns |
| T02 | noise reader 5% | LULUS | +1 ns |
| T03 | noise reader 20% | GAGAL (reader menolak frame) | - |
| T04 | FAULT: TX enable dibalik | GAGAL: kartu diam, reader timeout | - |
| T05 | FAULT: polaritas Manchester terbalik | GAGAL: paritas salah | - |
| T06 | FAULT: reset di tengah transmisi | GAGAL: frame terpotong (8 bit) | - |

Latency (dari akhir pause terakhir reader ke modulasi 50% di antena, di luar FDT nominal): RX analog 111 ns + sinkronisasi RTL 147 ns + gerbang 15 ns + antena 244 ns = 517 ns.
FDT nominal: REQA dan ANTICOLL 86.43 us (bit terakhir 0), SELECT 91.15 us (bit terakhir 1). Acuan waktu FDT = akhir pause terakhir reader (ASUMSI, cek ISO).

Fault wajib (TX enable dibalik, buktikan saklar tetap OFF saat reset): dengan gerbang AND + pull-down, gate tidak pernah ON (D2), dan di rantai gabungan kartu hanya diam, reader timeout. Gagal aman, tidak ada beban permanen. Reset di tengah transmisi: saklar OFF dalam 2 siklus setelah reset, dan reader menolak frame terpotong. Tidak ada data salah yang diterima.

## A4-D3: rf_fault_log.csv (reviewer F4)

Instruksi: cek silang A1/A2/A3 secara independen, jalankan fault jitter, threshold, polaritas tidak cocok, dan metadata.

| ID | Fault | Status | Ditangkap oleh |
|---|---|---|---|
| FL-01/02 | jitter 200 / 500 ns | tidak berdampak | - |
| FL-03/04 | threshold 0.15 / 0.85 | tidak berdampak | - |
| FL-05 | noise 30% | TERTANGKAP | RTL RX / oracle |
| FL-06 | polaritas RX terbalik | TERTANGKAP | RTL RX (cek lebar pause) |
| FL-07 | detuning C+20% medan lemah | tidak berdampak (di model ini) | - |
| FL-08 | TX enable dibalik | TERTANGKAP | reader (timeout) |
| FL-09 | polaritas Manchester terbalik | TERTANGKAP | reader + oracle (paritas) |
| FL-10 | reset di tengah TX | TERTANGKAP | reader + oracle (panjang frame) |
| FL-11 | noise reader 20% | TERTANGKAP | reader |
| FL-12 | kalibrasi kedaluwarsa | TERTANGKAP | pengecek metadata |
| FL-13 | timestamp berbeda 4 s | TERTANGKAP | pengecek metadata |
| FL-14 | pull-up comparator 5 V | TERTANGKAP | cek level IO |

Kesimpulan A4: dari 14 fault, 9 tertangkap dan 5 tidak berdampak. TIDAK ADA fault yang menghasilkan data salah yang diterima diam-diam. Fault "tidak berdampak" bukan berarti aman selamanya: itu menunjukkan margin model, yang harus dikonfirmasi ngspice dan hardware.

---

## Hasil ngspice D3

Dijalankan 2026-12-07 (ngspice-47). Detail di `afe_boundary_model.md` bagian 5 dan `d3_ngspice_result.csv`.
- RX (A2): REQA, ANTICOLL, SELECT lewat rantai analog ngspice lalu RTL pengganti: 3/3 ok, firmware menjawab benar.
- TX (A3) medan lemah: ATQA, UID+BCC, SAK+CRC terbaca reader tiruan, kedalaman sekitar 52%: 3/3 LULUS.
- TX (A3) medan kuat: 0/3, kedalaman 4.5-4.9%, SOF tidak ditemukan. Prediksi "reader mungkin masih lulus" SALAH. Isu terbuka #7.
- A4: ngspice adalah cek independen kedua (simulator berbeda dari Python). Fault "tidak berdampak" di Python tidak dibantah oleh ngspice; temuan baru hanya di medan kuat.

## Keterbatasan

- RTL/firmware pengganti dibuat oleh pemilik analog; independensinya terbatas (decoder RTL pengganti berbasis counter, oracle berbasis waktu edge).
- Model TX linear: efek clamp pada kedalaman modulasi baru terlihat di ngspice (medan kuat), dan ternyata membuat TX gagal (isu #7).
- ngspice D3 tidak menjalankan kasus fault (detuning, polaritas, noise 20%); fault tersebut masih hanya dari Python.
- Batas FDT 0.5 us dan acuan waktunya ASUMSI.

## Verdict reviewer

R1 (A2): ... | R2 (A3): ... | F4 (A4): ...
