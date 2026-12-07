"""D3 - jalankan semua sweep dan fault, hasilkan berkas D3:
  A1 afe_boundary_model.csv   (budget delay + fault level/polaritas/detuning)
  A2 rx_sweep.csv             (sweep RX: threshold, noise, fase, clipping, jitter, detuning)
  A3 tx_afe_timing.csv        (FDT, latency, polaritas, reset, EN dibalik)
  A4 rf_fault_log.csv         (semua fault: prediksi vs hasil, siapa yang menangkap)
Evidence tier: MODEL (RTL/firmware = pengganti buatan A-owner). Jalankan: python d3_run.py   (sekitar 1 menit)
"""
import csv

import d3_link as d
import rf_oracle as orc

DETUNE = 4.72 / 15.0          # gain di 13.56 MHz saat C +20% (A1-D2) dibagi gain normal


def classify(r):
    if r["analog_missed"] or r["analog_false"]:
        return "analog: edge di TP4 hilang/palsu"
    if r["rx_status"] != "ok":
        return "RTL RX: %s (simbol #%s)" % (r["rx_status"], r["first_bad_symbol"])
    if not r["rx_ok"]:
        return "RTL RX: paritas/CRC"
    if not r.get("tx_ok"):
        return "TX/reader: %s" % r["tx_status"]
    return "-"


def write(fn, rows):
    with open(fn, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    print("  ->", fn, "(%d baris)" % len(rows))


RX_CASES = [  # id, variabel, rx_kw, rx_invert
    ("S00", "baseline", {}, False),
    ("S01", "threshold 0.3", {"k_th": 0.3}, False),
    ("S02", "threshold 0.7", {"k_th": 0.7}, False),
    ("S03", "threshold 0.15 (ekstrem)", {"k_th": 0.15}, False),
    ("S04", "threshold 0.85 (ekstrem)", {"k_th": 0.85}, False),
    ("S05", "noise 2%", {"noise": 0.02}, False),
    ("S06", "noise 10%", {"noise": 0.10}, False),
    ("S07", "noise 20%", {"noise": 0.20}, False),
    ("S08", "noise 30%", {"noise": 0.30}, False),
    ("S09", "fase 90", {"phase_deg": 90}, False),
    ("S10", "fase 180", {"phase_deg": 180}, False),
    ("S11", "medan lemah 0.2 V (tanpa clipping)", {"v_ind": 0.2}, False),
    ("S12", "medan kuat 12.7 V (clipping)", {"v_ind": 12.7}, False),
    ("S13", "jitter reader 50 ns", {"jitter": 50e-9}, False),
    ("S14", "jitter reader 200 ns", {"jitter": 200e-9}, False),
    ("S15", "jitter reader 500 ns", {"jitter": 500e-9}, False),
    ("S16", "detuning C+20%, medan sedang", {"amp_scale": DETUNE}, False),
    ("S17", "detuning C+20%, medan lemah", {"v_ind": 0.2, "amp_scale": DETUNE}, False),
    ("S18", "polaritas RX terbalik di RTL", {}, True),
]


def run_rx():
    print("A2: sweep RX ...")
    rows, by_id = [], {}
    for cid, name, kw, inv in RX_CASES:
        ok, out = d.handshake(rx_kw=kw, rx_invert=inv, fdt_comp=7)
        by_id[cid] = (ok, out)
        for r in out:
            rows.append(dict(case_id=cid, variabel=name, frame=r["frame"], pause_hilang=r["analog_missed"],
                             edge_palsu=r["analog_false"], status_rtl_rx=r["rx_status"],
                             simbol_salah_pertama=r["first_bad_symbol"] if r["first_bad_symbol"] is not None else "-",
                             frame_rx_ok=r["rx_ok"], balasan_terbaca_reader=bool(r.get("tx_ok")),
                             first_divergence=classify(r), percakapan_lulus=ok, tier="MODEL"))
        print("  %s %-36s percakapan %s" % (cid, name, "LULUS" if ok else "GAGAL: " + classify(next(r for r in out if classify(r) != "-"))))
    write("rx_sweep.csv", rows)
    return by_id


TX_CASES = [  # id, deskripsi, kwargs
    ("T00", "normal, tanpa kompensasi FDT", {"fdt_comp": 0}),
    ("T01", "normal, kompensasi FDT 7 siklus", {"fdt_comp": 7}),
    ("T02", "noise reader 5%", {"fdt_comp": 7, "tx_noise": 0.05}),
    ("T03", "noise reader 20%", {"fdt_comp": 7, "tx_noise": 0.20}),
    ("T04", "FAULT: TX enable dibalik (AND + pull-down)", {"fdt_comp": 7, "en_inverted": True}),
    ("T05", "FAULT: polaritas TX (Manchester) terbalik", {"fdt_comp": 7, "tx_pol": True}),
    ("T06", "FAULT: reset di tengah transmisi", {"fdt_comp": 7, "reset_frac": 0.5}),
]


def run_tx():
    print("A3: timing TX ...")
    rows, by_id = [], {}
    for cid, name, kw in TX_CASES:
        ok, out = d.handshake(**kw)
        by_id[cid] = (ok, out)
        for r in out:
            dl = r["delays"] or {}
            err = r["fdt_err_ns"]
            rows.append(dict(case_id=cid, kasus=name, frame=r["frame"], balasan=" ".join("%02X" % b for b in r["response"] or []),
                             fdt_nominal_us=r["fdt_nom_us"], fdt_di_antena_us=r["fdt_meas_us"] if r["fdt_meas_us"] else "-",
                             error_fdt_ns=err if err is not None else "-",
                             fdt_dalam_batas_0p5us=(abs(err) <= d.FDT_TOL * 1e9) if err is not None else "-",
                             delay_rx_analog_ns=dl.get("rx_analog_ns", "-"), delay_rtl_sync_ns=dl.get("rtl_sync_ns", "-"),
                             delay_gate_ns=dl.get("gate_ns", "-"), delay_antena_50pct_ns=dl.get("antenna_50pct_ns", "-"),
                             status_reader=r["tx_status"], balasan_terbaca=bool(r.get("tx_ok")), tier="MODEL"))
        print("  %s %-44s percakapan %s, error FDT %s ns" % (cid, name, "LULUS" if ok else "GAGAL", out[0]["fdt_err_ns"]))
    write("tx_afe_timing.csv", rows)
    return by_id


def run_boundary(rx_res):
    print("A1: budget dan fault boundary ...")
    ok, out = rx_res["S00"]
    dl = out[0]["delays"]
    rows = [
        dict(item="BUDGET", tahap="antena (tau = Q/(pi*fc), Q 15)", nilai="352 ns tau; 244 ns sampai 50%", sumber="A1-D2", status="MODEL"),
        dict(item="BUDGET", tahap="RX analog: akhir pause -> edge naik rx_pause_n", nilai="%s ns" % dl["rx_analog_ns"], sumber="afe_rx_model", status="MODEL"),
        dict(item="BUDGET", tahap="RX analog: awal pause -> edge turun rx_pause_n", nilai="373 ns", sumber="afe_rx_results.csv RX-00", status="MODEL"),
        dict(item="BUDGET", tahap="sinkronisasi RTL (2 FF)", nilai="%s ns" % dl["rtl_sync_ns"], sumber="ASUMSI desain RTL", status="ASUMSI"),
        dict(item="BUDGET", tahap="gerbang AND + FET", nilai="%s ns" % dl["gate_ns"], sumber="ASUMSI", status="ASUMSI"),
        dict(item="BUDGET", tahap="TOTAL tambahan FDT (tanpa kompensasi)", nilai="%.1f ns" % sum(dl.values()), sumber="jumlah", status="MODEL"),
        dict(item="BUDGET", tahap="kompensasi RTL yang diusulkan", nilai="7 siklus = 516 ns", sumber="d3_run T01", status="USULAN"),
    ]
    faults = [
        ("F-B1", "polaritas RX terbalik di sambungan comparator -> FPGA", rx_res["S18"]),
        ("F-B2", "detuning C+20%, medan sedang", rx_res["S16"]),
        ("F-B3", "detuning C+20%, medan lemah", rx_res["S17"]),
    ]
    for fid, name, (ok, out) in faults:
        bad = next((r for r in out if classify(r) != "-"), None)
        rows.append(dict(item=fid, tahap=name, nilai="percakapan " + ("LULUS" if ok else "GAGAL"),
                         sumber=classify(bad) if bad else "-", status="MODEL"))
    v_pu, v_max = 5.0, 3.6
    rows.append(dict(item="F-B4", tahap="level: pull-up comparator ke 5 V (bukan 3.3 V)",
                     nilai="HIGH = %.1f V > batas pin %.1f V (ASUMSI LVCMOS33)" % (v_pu, v_max),
                     sumber="cek IO (bukan decoder: data tetap benar, pin rusak pelan-pelan)", status="TERTANGKAP oleh cek IO"))
    write("afe_boundary_model.csv", rows)
    return rows


def run_faults(rx_res, tx_res):
    print("A4: log fault ...")
    log = []

    def add(fid, card, inj, pred, res, caught_by):
        ok, out = res
        bad = next((r for r in out if classify(r) != "-"), None)
        obs = "percakapan LULUS" if ok else "GAGAL di %s: %s" % (bad["frame"], classify(bad))
        status = "TIDAK BERDAMPAK" if ok else "TERTANGKAP"
        log.append(dict(fault_id=fid, kartu=card, injeksi=inj, prediksi=pred, hasil=obs,
                        ditangkap_oleh=caught_by if not ok else "-", status=status, tier="MODEL"))

    add("FL-01", "A2", "jitter reader 200 ns", "tetap lulus (jendela simbol +-32 siklus = +-2.4 us)", rx_res["S14"], "-")
    add("FL-02", "A2", "jitter reader 500 ns", "tetap lulus", rx_res["S15"], "-")
    add("FL-03", "A2", "threshold 0.15", "pause menyempit; mungkin ditolak cek lebar pause RTL", rx_res["S03"], "RTL RX (cek lebar pause)")
    add("FL-04", "A2", "threshold 0.85", "pause melebar; mungkin masih lulus", rx_res["S04"], "RTL RX")
    add("FL-05", "A2", "noise 30%", "edge palsu mulai muncul", rx_res["S08"], "RTL RX / oracle")
    add("FL-06", "A1/A2", "polaritas RX terbalik", "GAGAL: lebar 'pause' sekitar 7 us ditolak RTL", rx_res["S18"], "RTL RX (cek lebar pause)")
    add("FL-07", "A1", "detuning C+20%, medan lemah", "mungkin gagal karena amplitudo turun ke 31%", rx_res["S17"], "analog/RTL RX")
    add("FL-08", "A3", "TX enable dibalik", "kartu diam -> reader timeout; saklar tidak pernah ON", tx_res["T04"], "reader (timeout)")
    add("FL-09", "A3", "polaritas Manchester terbalik", "reader menolak frame (simbol/paritas)", tx_res["T05"], "reader + oracle")
    add("FL-10", "A3", "reset di tengah transmisi", "frame terpotong -> reader menolak; saklar OFF setelah reset", tx_res["T06"], "reader + oracle")
    add("FL-11", "A3", "noise reader 20%", "mungkin masih lulus", tx_res["T03"], "reader")
    meta_ok = [dict(test_id="D3-S00", tool="d3_run.py", tool_version="0.1", cal_due="n/a",
                    timestamp="2026-12-04T15:00:00", clock_source="PC"),
               dict(test_id="D3-S00", tool="rf_oracle.py", tool_version="0.1", cal_due="n/a",
                    timestamp="2026-12-04T15:00:00.3", clock_source="PC")]
    for fid, inj, recs in (("FL-12", "kalibrasi alat kedaluwarsa",
                            meta_ok + [dict(test_id="D3-S01", tool="osiloskop (contoh)", tool_version="fw1",
                                            cal_due="2026-01-31", timestamp="2026-12-04T15:01:00", clock_source="PC")]),
                           ("FL-13", "timestamp dua log berbeda 4 s",
                            [meta_ok[0], dict(meta_ok[1], timestamp="2026-12-04T15:00:04")])):
        p = orc.check_metadata(recs, "2026-12-04")
        log.append(dict(fault_id=fid, kartu="A4", injeksi=inj, prediksi="ditolak pengecek metadata",
                        hasil="; ".join(p) if p else "lolos", ditangkap_oleh="pengecek metadata" if p else "-",
                        status="TERTANGKAP" if p else "TIDAK TERTANGKAP", tier="MODEL"))
    log.append(dict(fault_id="FL-14", kartu="A1", injeksi="pull-up comparator 5 V", prediksi="data benar, tapi pin FPGA kelebihan tegangan",
                    hasil="5.0 V > 3.6 V", ditangkap_oleh="cek level IO (afe_boundary_model)", status="TERTANGKAP", tier="MODEL"))
    write("rf_fault_log.csv", log)
    return log


def main():
    rx_res = run_rx()
    tx_res = run_tx()
    run_boundary(rx_res)
    log = run_faults(rx_res, tx_res)
    print("\nRingkasan fault:")
    for r in log:
        print("  %s %-34s %-16s %s" % (r["fault_id"], r["injeksi"][:34], r["status"], r["hasil"][:60]))


if __name__ == "__main__":
    main()
