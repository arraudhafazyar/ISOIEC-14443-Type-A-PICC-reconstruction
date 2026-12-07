# Cara menjalankan D3

Semua berkas di satu folder.

## Di Windows (Python saja, sekitar 1 menit)
```
python d3_run.py
```
Menghasilkan: afe_boundary_model.csv (A1), rx_sweep.csv (A2), tx_afe_timing.csv (A3), rf_fault_log.csv (A4).

## Di Ubuntu (ngspice)
```
python3 make_ngspice_d3.py       # (opsional) bangun ulang netlist
ngspice -b d3_rx_link.cir        # RX: 3 frame reader, sekitar 1.5 ms simulasi (bisa beberapa menit)
ngspice -b d3_tx_link.cir        # TX: 3 balasan kartu, medan lemah dan kuat
python3 d3_ngspice_check.py      # -> d3_ngspice_result.csv
```
Isi tabel "Hasil ngspice" di afe_boundary_model.md bagian 5.

Netlist ini belum pernah dijalankan di ngspice. Script pembaca hasil sudah diuji dengan data tiruan berformat ngspice.
Kalau ada error, kirim pesannya.
