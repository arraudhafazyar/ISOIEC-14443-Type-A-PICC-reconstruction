"""Bangun rf_testplan.csv (A4-D1). Jalankan: python3 make_rf_testplan.py"""
import csv

COLS = ["test_id", "owner", "objective", "stimulus", "setup", "prediction",
        "pass_criterion", "independent_oracle", "instrument", "probe_or_coupler",
        "calibration_due", "timestamp_source", "evidence_tier", "safety_note", "status"]

O_MODEL = "d1_models.py (A4, terpisah dari implementasi A1-A3)"
O_SPEC = "dokumen ISO/IEC 14443 terkontrol"
O_VEC = "golden/reference_vectors.json"
SAFE_RF = "G0 wajib; RF tidak ke pin FPGA; daya reader minimum dulu"

rows = [
 ("RF-01","A1","Ukur L dan Rs koil","sinyal uji LCR 13.56 MHz","koil lepas dari rangkaian","L dan Rs sesuai perkiraan geometri","dicatat dengan ketidakpastian",O_MODEL,"LCR meter","fixture 4-wire","TBD","jam PC NTP","RF-PHYSICAL","tanpa daya reader","NOT RUN"),
 ("RF-02","A1","Ukur f0 dan Q antena","sweep 10-17 MHz","loop kopling longgar","f0 dekat 13.56 MHz","|f0-13.56| < BW/2",O_MODEL,"VNA","loop kopling","TBD","jam VNA","RF-PHYSICAL","tanpa daya reader","NOT RUN"),
 ("RF-03","A1","Fault C +20%","tambah C 20% Ctune","sama RF-02","f0 turun sekitar 8.7%","selisih prediksi vs ukur dicatat",O_MODEL,"VNA","loop kopling","TBD","jam VNA","RF-PHYSICAL","tanpa daya reader","NOT RUN"),
 ("RF-04","A1","Pengaruh probe pada f0","sweep dengan dan tanpa probe di node","RF-02 + probe","probe menurunkan f0","pergeseran dicatat; dipakai koreksi",O_MODEL,"VNA + osiloskop probe","probe 10x","TBD","jam VNA","RF-PHYSICAL","tanpa daya reader","NOT RUN"),
 ("RF-05","A1","Pengaruh tangan/material","sweep dengan benda dekat antena","RF-02","f0 bergeser; arah tergantung material","pergeseran < toleransi bagian 3.3 ICD",O_MODEL,"VNA","loop kopling","TBD","jam VNA","RF-PHYSICAL","tanpa daya reader","NOT RUN"),
 ("RF-06","A1","Tegangan puncak antena vs jarak","reader ON, jarak 0-5 cm","antena + limiter","tegangan turun saat jarak naik","puncak di TP2 <= batas input AFE",O_SPEC,"osiloskop","probe diferensial","TBD","jam osiloskop","RF-PHYSICAL",SAFE_RF,"NOT RUN"),
 ("RF-07","A1","Limiter bekerja","reader ON, jarak minimum","antena + limiter","TP2 terpotong di level clamp","TP2 <= batas input AFE",O_SPEC,"osiloskop","probe diferensial","TBD","jam osiloskop","RF-PHYSICAL",SAFE_RF,"NOT RUN"),
 ("RF-08","A2","REQA nominal (W01)","reader kirim REQA","rantai RX lengkap","urutan ZZXXYZXYZY","bit terdekode = 0110010",O_VEC,"osiloskop TP3/TP4 + ILA","probe 10x","TBD","trigger bersama osiloskop-ILA","RF-PHYSICAL",SAFE_RF,"NOT RUN"),
 ("RF-09","A2","Lebar pause di TP4","REQA","RF-08","sekitar 2.4 us (Q=30, Vth 0.5)","lebar dalam rentang spesifikasi",O_MODEL,"osiloskop","probe 10x","TBD","jam osiloskop","RF-PHYSICAL",SAFE_RF,"NOT RUN"),
 ("RF-10","A2","Fault threshold naik","Vth 0.5 -> 0.7","RF-08","pause melebar sekitar 0.8 us; edge turun bergeser dulu","first divergence di TP4, bukan di decoder",O_MODEL,"osiloskop","probe 10x","TBD","jam osiloskop","RF-PHYSICAL",SAFE_RF,"NOT RUN"),
 ("RF-11","A2","Fault threshold turun","Vth 0.5 -> 0.3","RF-08","pause menyempit; bisa hilang pada Q tinggi","sama RF-10",O_MODEL,"osiloskop","probe 10x","TBD","jam osiloskop","RF-PHYSICAL",SAFE_RF,"NOT RUN"),
 ("RF-12","A2","Medan hilang di tengah frame","matikan reader","RF-08","rx_pause_n LOW terus","RTL melapor frame error, bukan data",O_SPEC,"osiloskop + ILA","probe 10x","TBD","trigger bersama","RF-PHYSICAL",SAFE_RF,"NOT RUN"),
 ("RF-13","A3","Load switch OFF saat power-up","nyalakan board, FPGA belum dikonfigurasi","TP7","TP7 LOW","TP7 LOW sepanjang konfigurasi",O_SPEC,"osiloskop","probe 10x","TBD","jam osiloskop","FPGA-DIGITAL","tanpa reader","NOT RUN"),
 ("RF-14","A3","Load switch OFF saat reset","assert reset","TP7","TP7 LOW","TP7 LOW selama reset",O_SPEC,"osiloskop","probe 10x","TBD","jam osiloskop","FPGA-DIGITAL","tanpa reader","NOT RUN"),
 ("RF-15","A3","Fault TX enable dibalik","balik polaritas TX_MOD","RF-14","TP7 HIGH saat reset","harus TERTANGKAP sebagai FAIL",O_SPEC,"osiloskop","probe 10x","TBD","jam osiloskop","FPGA-DIGITAL","tanpa reader","NOT RUN"),
 ("RF-16","A3","ATQA terlihat di reader","REQA -> kartu jawab","rantai lengkap","DEEDEEEEEF + paritas","reader membaca ATQA 0x0004",O_VEC,"log reader + osiloskop TP8","probe 10x","TBD","trigger bersama","RF-PHYSICAL",SAFE_RF,"NOT RUN"),
 ("RF-17","A3","FDT jawaban","REQA","RF-16","86.43 atau 91.15 us sesuai bit terakhir","FDT sesuai spesifikasi",O_SPEC,"osiloskop 2 kanal","probe 10x","TBD","satu osiloskop untuk kedua sinyal","RF-PHYSICAL",SAFE_RF,"NOT RUN"),
 ("RF-18","A4","Fault metadata: kalibrasi kedaluwarsa","pakai instrumen yang cal_due sudah lewat","sembarang tes di atas","checker metadata menolak hasil","hasil ditandai INVALID",O_SPEC,"semua","-","SENGAJA LEWAT","-","MODEL","-","NOT RUN"),
 ("RF-19","A4","Fault metadata: timestamp tidak cocok","geser jam ILA 1 detik dari osiloskop","RF-08","korelasi event gagal","selisih jam > batas -> ditolak",O_SPEC,"osiloskop + ILA","-","TBD","SENGAJA BEDA","MODEL","-","NOT RUN"),
 ("RF-20","A4","Ulangi 5 kali (repeatability)","ulang RF-08 lima kali","RF-08","hasil konsisten","sebaran dicatat; 5/5 lulus",O_VEC,"osiloskop + ILA","probe 10x","TBD","trigger bersama","RF-PHYSICAL",SAFE_RF,"NOT RUN"),
 # Tambahan Rev 0.3 (setelah dibandingkan dengan OpenPICC v0.4)
 ("RF-21","A2","PLL tetap lock selama pause","REQA dengan pause 2.5 us","PLL + TP9","clock 13.56 MHz tidak hilang saat pause","jitter/drift dicatat; FPGA tidak kehilangan clock",O_SPEC,"osiloskop / frequency counter","probe 10x","TBD","jam osiloskop","RF-PHYSICAL",SAFE_RF,"NOT RUN"),
 ("RF-22","A3","Tiga langkah kedalaman modulasi","LOAD1/LOAD2 = 01, 10, 11","rantai TX + reader","modulasi makin dalam tiap langkah","reader membaca ATQA di minimal satu langkah; langkah dicatat",O_SPEC,"osiloskop TP8 + log reader","probe 10x","TBD","trigger bersama","RF-PHYSICAL",SAFE_RF,"NOT RUN"),
 ("RF-23","A1","Retune dengan trimmer","putar trimmer Ctune, sweep tiap posisi","RF-02","f0 bergeser sesuai rumus 1/sqrt(C)","f0 akhir tercatat bersama posisi trimmer",O_MODEL,"VNA","loop kopling","TBD","jam VNA","RF-PHYSICAL","tanpa daya reader","NOT RUN"),
]

# Tanpa hardware: versi simulasi tiap tes + tier bukti yang bisa dicapai.
NOHW = {
 "RF-01": ("hitung L dari geometri coil (rumus) dan bandingkan dengan asumsi 2 uH", "MODEL"),
 "RF-02": ("ngspice AC sweep rangkaian RLC antena", "MODEL"),
 "RF-03": ("ngspice AC sweep dengan C x 1.2; bandingkan dengan a1_detune_model.py", "MODEL"),
 "RF-04": ("tambah 10 pF (kapasitansi probe) di netlist, ulangi AC sweep", "MODEL"),
 "RF-05": ("sweep C +-5% (toleransi referensi OpenPICC) di ngspice", "MODEL"),
 "RF-06": ("d1_models.py: V induksi vs H 1.5-7.5 A/m", "MODEL"),
 "RF-07": ("ngspice transient: antena + clamp, cek TP2 <= 3.3 V", "MODEL"),
 "RF-08": ("stimulus W01 dari model analog ke RTL RX (simulasi)", "RTL-SIM"),
 "RF-09": ("d1_models.py / ngspice transient rantai RX OpenPICC", "MODEL"),
 "RF-10": ("ulangi RF-09 dengan Vth 0.7", "MODEL"),
 "RF-11": ("ulangi RF-09 dengan Vth 0.3", "MODEL"),
 "RF-12": ("stimulus medan hilang di tengah frame ke RTL RX", "RTL-SIM"),
 "RF-13": ("simulasi RTL: pin TX tri-state + pull-down di model", "RTL-SIM"),
 "RF-14": ("simulasi RTL: assert reset, cek TX_MOD = 0", "RTL-SIM"),
 "RF-15": ("simulasi RTL dengan polaritas dibalik; checker harus FAIL", "RTL-SIM"),
 "RF-16": ("keluaran TX RTL -> model saklar beban -> decoder Manchester independen", "RTL-SIM"),
 "RF-17": ("ukur FDT di waveform simulasi RTL", "RTL-SIM"),
 "RF-18": ("checker metadata dengan baris log berisi cal_due lewat", "MODEL"),
 "RF-19": ("checker metadata dengan dua log berbeda jam", "MODEL"),
 "RF-20": ("ulangi RF-08 lima kali dengan seed noise berbeda", "RTL-SIM"),
 "RF-21": ("model perilaku PLL: input carrier dengan pause 2.5 us", "MODEL"),
 "RF-22": ("ngspice switched-load: 3 langkah beban, ukur kedalaman modulasi", "MODEL"),
 "RF-23": ("ngspice sweep trimmer 4.5-70 pF", "MODEL"),
}

with open("rf_testplan.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(COLS + ["metode_tanpa_hardware", "tier_dicapai"])
    for r in rows:
        assert len(r) == len(COLS), r[0]
        w.writerow(list(r) + list(NOHW[r[0]]))
print("rf_testplan.csv: %d kasus" % len(rows))
