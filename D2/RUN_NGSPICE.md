# Cara menjalankan D2 di Ubuntu (iic-osic-tools)

Semua berkas di satu folder. Jalankan berurutan:

```
python3 make_ngspice.py          # (opsional) bangun ulang netlist A2/A3

ngspice -b a1_antenna_d2.cir     # A1: AC sweep + fault C+20% + transient clamp
ngspice -b a2_rx_chain.cir       # A2: 9 kasus REQA (threshold, noise, fase, kuat medan)
ngspice -b a2_rx_select.cir      # A2: frame SELECT golden (agak lama, sekitar 800 us simulasi)
ngspice -b a3_load_mod.cir       # A3: 5 kasus saklar beban dan reset

python3 d2_a1_calc.py            # A1: bandingkan ngspice vs Python (bagian 5 output)
python3 d2_ngspice_check.py      # A2/A3: bandingkan ngspice vs Python + oracle A4 -> d2_ngspice_compare.csv
python3 rf_oracle.py             # A4: self-check oracle (harus 14/14)
```

Simpan screenshot tiap output untuk mengisi tabel "Hasil ngspice" di:
antenna_matching_calc.md (bagian 4), afe_rx_model.md (bagian 8), load_mod_schematic_model.md (bagian 8).

