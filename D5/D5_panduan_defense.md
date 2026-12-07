# D5 - panduan defense (10 menit) dan diagnosis unseen fault

## 1. Cara mendiagnosis fault yang belum pernah dilihat (5 langkah)

1. Jangan menebak dulu. Kumpulkan pengamatan dari HULU ke HILIR: TP3 (amplop) -> TP4 (pause, edge palsu, lebar) -> RTL RX (status, simbol salah pertama) -> firmware -> reader (status, FDT).
2. Cari titik PERTAMA yang menyimpang dari normal (first divergence).
3. Tentukan bagian yang rusak = tahap tepat SEBELUM titik itu.
4. Usulkan satu tes yang membuktikan diagnosis (ubah satu variabel).
5. Tulis yang belum pasti.

Tabel gejala -> lokasi (dari latihan):

| Gejala pertama | Kemungkinan lokasi |
|---|---|
| TP3 = 0 V | antena/amplitudo (detuning besar, medan terlalu lemah) |
| TP3 normal, TP4 edge palsu / pause sangat sempit | detektor, filter, comparator, noise |
| TP4 normal, RTL "lebar pause tidak sah" sekitar 98 siklus | polaritas RX |
| TP4 normal, RTL simbol salah di tengah frame | grid bit RTL / jitter reader |
| Data benar, FDT jauh dari nominal | kompensasi FDT / timing TX |
| Data benar, reader "SOF bukan D" | subcarrier salah (frekuensi) |
| Data benar, reader timeout | TX tidak memodulasi (EN, Rmod putus) |
| Semua normal | tidak ada fault, atau fault di luar jangkauan model |

Latihan: `python d5_unseen_practice.py` (acak), lalu `--reveal`.

## 2. Struktur defense 10 menit

1. (1 menit) Apa yang dibuat: sisi analog kartu PICC (antena, RX, TX, verifikasi) untuk RC522, tanpa hardware, tier MODEL.
2. (2 menit) Benang merah: loaded Q 15 -> tahan detuning, amplop cukup cepat, subcarrier lolos 68%.
3. (3 menit) Bukti: percakapan REQA->ATQA, ANTICOLL->UID, SELECT->SAK lulus; 14 fault: tidak ada data salah yang lolos diam-diam.
4. (2 menit) Batas jujur: NOT TESTED di FPGA dan RF fisik; nilai ASUMSI; RTL pengganti.
5. (2 menit) Pertanyaan.

## 3. Pertanyaan viva resmi dan jawaban

A1 - Pengukuran fisik apa yang membuktikan hitungan matching salah?
> Sweep VNA. Kalau f0 terukur menyimpang lebih dari setengah BW (sekitar 450 kHz) dari hitungan padahal L dan Ctune sudah diukur, asumsi Cpar atau cara ukur yang salah. Untuk membedakan, ukur ulang lewat loop kopling tanpa probe: kalau f0 berubah, salahnya di pengukuran. Di simulasi, padanannya AC sweep ngspice vs rumus.

A2 - Bagaimana fault threshold bisa menyamar jadi error paritas RTL?
> Threshold menggeser lebar dan posisi pause yang dilihat RTL. Di modelku, kalau sinyal bersih, pergeseran itu sama di semua pause sehingga saling menghapus (RTL membaca posisi relatif ke SOF). Tetapi kalau ada noise, threshold rendah membuat glitch atau pause hilang (matriks D5: threshold 0.15-0.3 gagal di noise 20%), lalu bit salah dan paritas/CRC gagal. Di RTL terlihat seperti bug paritas, padahal sumbernya analog. Karena itu aku cek TP4 dulu: kalau TP4 sudah salah, masalahnya analog.

A3 - Kenapa load modulation harus OFF saat firmware reset?
> Kalau saklar ON, antena terbebani terus: tegangan ke kartu turun dan reader melihat beban permanen, bukan jawaban sah. Desainku: gerbang AND (MOD dan EN) + pull-down 2.2 kohm, jadi saat konfigurasi pin terbaca 0.6 V (LOW pasti) dan saklar OFF. Terbukti di model: bahkan kalau EN dibalik, saklar tetap OFF saat reset; kartu cuma diam.

A4 - Bagaimana membedakan kesalahan kalibrasi dari kesalahan desain?
> Ganti alat atau cara ukur, rangkaian tetap. Kalau hasil berubah, salahnya di pengukuran atau kalibrasi. Kalau tetap salah dengan alat lain, salahnya di desain. Sebelum itu, cek metadata: tanggal kalibrasi, sumber jam, selisih timestamp. Pengecekku menolak kalibrasi kedaluwarsa dan selisih jam lebih dari 1 s.


## 4. Pertanyaan tambahan yang mungkin muncul (dari hasil ngspice)

Kenapa ngspice dipakai kalau sudah ada model Python?
> Sebagai cek independen. Python memakai rumus dan clamp ideal; ngspice memakai rangkaian dan dioda nyata. Kalau dua simulator berbeda memberi hasil sama (f0 13.55 MHz, Q 15.0, lebar pause selisih maks 0.05 us), angka itu lebih bisa dipercaya. Kalau berbeda, itu first divergence yang harus dijelaskan.

Apa temuan terpenting dari ngspice?
> Di medan kuat, clamp menelan load modulation: kedalaman tinggal 0.7-4.9% dan reader tidak menemukan SOF. Prediksiku di D3 bilang reader mungkin masih lulus; ternyata gagal. Aku catat sebagai isu terbuka #7, bukan aku ubah spec. Tier-nya MODEL saja, karena clamp di model keras dan rangkaian nyata bisa berbeda.

Kenapa tegangan antena 3.355 V, bukan 3.3 V?
> Clamp memakai rail +-2.5 V ditambah drop dioda. Dioda nyata tidak setajam clamp ideal, jadi naik sedikit saat arusnya besar (82 mA). Masih di bawah batas asumsi pin 3.6 V, dan node antena tidak terhubung langsung ke pin FPGA.
