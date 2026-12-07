"""Baca hasil ngspice D2 (A2, A3), bandingkan dengan model Python, dan cek dengan oracle A4.

Jalankan SETELAH:  ngspice -b a2_rx_chain.cir ; ngspice -b a2_rx_select.cir ; ngspice -b a3_load_mod.cir
Lalu:              python d2_ngspice_check.py      -> layar + d2_ngspice_compare.csv
(A1: hasil ac_*.txt dibandingkan oleh d2_a1_calc.py)
"""
import contextlib
import csv
import io
import math
import os

from d1_models import T_BIT, T_PAUSE_NOM, miller_encode, pause_starts, bits_lsb
import afe_rx_model as rx
import load_mod_model as lm
import rf_oracle as orc

T_LEAD = 10e-6
SELECT = orc.SELECT


def read_wrdata(fn):
    cols = None
    for line in open(fn):
        p = line.split()
        if not p:
            continue
        try:
            vals = [float(x) for x in p]
        except ValueError:
            continue
        if cols is None:
            cols = [[] for _ in vals]
        for c, v in zip(cols, vals):
            c.append(v)
    return cols


def edges(t, v, level=1.65):
    falls, rises = [], []
    for k in range(1, len(v)):
        if v[k - 1] >= level > v[k]:
            falls.append(t[k - 1] + (t[k] - t[k - 1]) * (v[k - 1] - level) / (v[k - 1] - v[k]))
        elif v[k - 1] < level <= v[k]:
            rises.append(t[k - 1] + (t[k] - t[k - 1]) * (level - v[k - 1]) / (v[k] - v[k - 1]))
    return falls, rises


def true_pauses(bits):
    return [(T_LEAD + s, T_LEAD + s + T_PAUSE_NOM) for s in pause_starts(miller_encode(bits))]


def window_pp(t, y, a, b):
    seg = [yy for tt, yy in zip(t, y) if a <= tt <= b]
    return (max(seg) - min(seg)) if seg else float("nan")


def check_a2(rows):
    py = {r["case_id"].lower().replace("-", ""): r for r in csv.DictReader(open("afe_rx_results.csv"))}
    pauses = true_pauses(bits_lsb(0x26, 7))
    print("== A2: ngspice vs Python (REQA) ==")
    print("%-6s %8s %8s %10s %10s %10s %10s   first change (ngspice)" % ("kasus", "miss", "false", "lebar_ng", "lebar_py", "dfall_ng", "dfall_py"))
    base = None
    for i in range(9):
        cid = "rx%02d" % i
        fn = "a2_%s.txt" % cid
        if not os.path.exists(fn):
            continue
        t, vout = read_wrdata(fn)[:2]
        f, r = edges(t, vout)
        a = rx.analyse(pauses, f, r)
        ev = rx.edge_list(f, r)
        base = base or ev
        fc = "-" if i == 0 else rx.first_changed(base, ev)
        p = py.get(cid, {})
        w_py = float(p.get("pause_width_us", "nan")); d_py = float(p.get("delay_fall_ns", "nan"))
        print("%-6s %8d %8d %8.2f us %8.2f us %7.0f ns %7.0f ns   %s"
              % (cid, a["missed"], a["false_edges"], a["width"] * 1e6, w_py, a["d_fall"] * 1e9, d_py, fc))
        rows.append(dict(card="A2", case=cid, metric="lebar pause (us)", ngspice=round(a["width"] * 1e6, 3),
                         python=w_py, beda=round(a["width"] * 1e6 - w_py, 3)))
        rows.append(dict(card="A2", case=cid, metric="delay edge turun (ns)", ngspice=round(a["d_fall"] * 1e9, 1),
                         python=d_py, beda=round(a["d_fall"] * 1e9 - d_py, 1)))
    if os.path.exists("a2_sel00.txt"):
        t, vout = read_wrdata("a2_sel00.txt")[:2]
        f, _ = edges(t, vout)
        bits, st = orc.miller_decode(orc.miller_symbols(f))
        data, st2 = orc.check_frame(bits) if st == "ok" else (None, st)
        ok = data == SELECT and st2 == "ok"
        print("SELECT lewat ngspice -> oracle: %s (%s) %s" % ("PASS" if ok else "FAIL", st2, data))
        rows.append(dict(card="A2/A4", case="sel00", metric="decode SELECT+CRC oleh oracle",
                         ngspice="PASS" if ok else "FAIL", python="PASS", beda="-"))


def check_a3(rows):
    print("\n== A3: ngspice vs Python ==")
    i_off_ref = None
    for cid, desc in (("tx00", "normal, medan lemah"), ("tx01", "normal, medan kuat"),
                      ("tx02", "FAULT EN dibalik + AND"), ("tx03", "FAULT EN dibalik tanpa AND"),
                      ("tx04", "FET tunggal (body diode)")):
        fn = "a3_%s.txt" % cid
        if not os.path.exists(fn):
            continue
        t, i_c, g1, g2, vant = read_wrdata(fn)[:5]
        g_reset = max(max(gg for tt, gg in zip(t, g1) if tt < 30e-6), max(gg for tt, gg in zip(t, g2) if tt < 30e-6))
        i_off = window_pp(t, i_c, 25.5e-6, 29.5e-6)
        i_on = {k: window_pp(t, i_c, a, b) for k, (a, b) in
                dict(LOAD1=(45.5e-6, 49.5e-6), LOAD2=(65.5e-6, 69.5e-6), BOTH=(85.5e-6, 89.5e-6)).items()}
        depth = {k: abs(i_off - v) / (i_off + v) * 100 for k, v in i_on.items()}
        print("%s (%s): gate maks saat reset/idle = %.2f V -> %s"
              % (cid, desc, g_reset, "OFF (aman)" if g_reset < 0.8 else "ON (BAHAYA)"))
        print("     kedalaman: LOAD1 %.1f%%, LOAD2 %.1f%%, LOAD1+2 %.1f%%" % (depth["LOAD1"], depth["LOAD2"], depth["BOTH"]))
        rows.append(dict(card="A3", case=cid, metric="gate maks saat reset (V)", ngspice=round(g_reset, 2),
                         python="0 (tx00/tx02) atau 3.3 (tx03)", beda="-"))
        if cid == "tx00":
            i_off_ref = i_off
            with contextlib.redirect_stdout(io.StringIO()):
                ref = dict(zip(("LOAD1", "LOAD2", "BOTH"), (r[2] * 100 for r in lm.steps())))
            for k in depth:
                rows.append(dict(card="A3", case=cid, metric="kedalaman %s (%%)" % k, ngspice=round(depth[k], 1),
                                 python=round(ref[k], 1), beda=round(depth[k] - ref[k], 1)))
            seg_t = [tt for tt in t if 100e-6 <= tt <= 130e-6]
            amp = []
            n = 0
            per = 1 / 13.56e6
            while 100e-6 + (n + 1) * per <= 130e-6:
                a = 100e-6 + n * per
                amp.append(window_pp(t, i_c, a, a + per))
                n += 1
            swing = (max(amp) - min(amp)) / (i_off - i_on["BOTH"]) * 100 if seg_t else float("nan")
            print("     ayunan subcarrier 847.5 kHz = %.0f%% dari ayunan penuh (Python: %.0f%%)"
                  % (swing, math.tanh((1 / lm.F_SUB / 2) / (2 * lm.TAU_ANT)) * 100))
            rows.append(dict(card="A3", case=cid, metric="ayunan subcarrier (%)", ngspice=round(swing, 1),
                             python=round(math.tanh((1 / lm.F_SUB / 2) / (2 * lm.TAU_ANT)) * 100, 1), beda="-"))
        if cid == "tx04" and i_off_ref:
            loss = (1 - i_off / i_off_ref) * 100
            print("     arus coil saat OFF turun %.1f%% dibanding saklar dua arah (efek body diode)" % loss)
            rows.append(dict(card="A3", case=cid, metric="penurunan arus OFF akibat body diode (%)",
                             ngspice=round(loss, 1), python="tidak dimodelkan", beda="-"))


def main():
    rows = []
    check_a2(rows)
    check_a3(rows)
    if rows:
        with open("d2_ngspice_compare.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["card", "case", "metric", "ngspice", "python", "beda"])
            w.writeheader(); w.writerows(rows)
        print("\nd2_ngspice_compare.csv tersimpan (%d baris)." % len(rows))
    else:
        print("Belum ada file hasil ngspice. Jalankan dulu ketiga netlist dengan ngspice -b.")


if __name__ == "__main__":
    main()
