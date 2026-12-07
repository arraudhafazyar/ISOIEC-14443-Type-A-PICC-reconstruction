"""Analisis hasil ngspice D3: RX (rx_pause_n) -> RTL RX pengganti -> firmware; TX (arus coil) -> reader -> oracle.

Jalankan setelah: ngspice -b d3_rx_link.cir ; ngspice -b d3_tx_link.cir
"""
import csv
import math
import os

import d3_link as d
import make_ngspice_d3 as m3


def read_cols(fn):
    cols = None
    for line in open(fn):
        try:
            vals = [float(x) for x in line.split()]
        except ValueError:
            continue
        if not vals:
            continue
        if cols is None:
            cols = [[] for _ in vals]
        for c, v in zip(cols, vals):
            c.append(v)
    return cols


def edges(t, v, level=1.65):
    f, r = [], []
    for k in range(1, len(v)):
        if v[k - 1] >= level > v[k]:
            f.append(t[k])
        elif v[k - 1] < level <= v[k]:
            r.append(t[k])
    return f, r


def check_rx(rows):
    if not os.path.exists("d3_rx_out.txt"):
        print("d3_rx_out.txt belum ada"); return
    t, v = read_cols("d3_rx_out.txt")[:2]
    falls, rises = edges(t, v)
    sched, _ = m3.reader_schedule()
    print("== RX lewat ngspice ==")
    for name, bits, t0, ps in sched:
        t1 = t0 + len(d.miller_encode(bits)) * d.T_BIT + 5e-6
        f = [x for x in falls if t0 - 1e-6 <= x < t1]
        r = [x for x in rises if t0 - 1e-6 <= x < t1]
        b, syms, st, _ = d.rtl_rx(f, r)
        data, fst = (d.orc.check_frame(b) if st == "ok" else (None, st))
        resp = d.firmware(data) if data else None
        ok = resp is not None
        print("  %-9s RTL RX: %-6s data %s -> firmware jawab %s" % (name, fst, data, resp))
        rows.append(dict(bagian="RX", frame=name, status=fst, data=str(data), hasil="LULUS" if ok else "GAGAL"))


def envelope(t, i):
    """Amplitudo arus per siklus carrier, lalu sampel ulang ke grid d.DT."""
    per = d.CYC
    tt, aa, k0 = [], [], 0
    w0 = t[0]
    while w0 + per <= t[-1]:
        seg = []
        while k0 < len(t) and t[k0] < w0 + per:
            if t[k0] >= w0:
                seg.append(abs(i[k0]))
            k0 += 1
        if seg:
            tt.append(w0 + per / 2); aa.append(max(seg))
        w0 += per
    out, j = [], 0
    x = tt[0]
    while x <= tt[-1]:
        while j + 1 < len(tt) and tt[j + 1] < x:
            j += 1
        out.append(aa[j])
        x += d.DT
    return out, tt[0]


def check_tx(rows):
    sched, _ = m3.tx_schedule()
    for fn, label in (("d3_tx_weak.txt", "medan lemah"), ("d3_tx_strong.txt", "medan kuat")):
        if not os.path.exists(fn):
            print(fn, "belum ada"); continue
        t, i = read_cols(fn)[:2]
        env, t_env0 = envelope(t, i)
        print("== TX lewat ngspice (%s) ==" % label)
        for name, b, ts in sched:
            a = int((ts - 5e-6 - t_env0) / d.DT)
            n = int(((len(d.orc.frame_bits(b)) + 3) * d.T_BIT + 10e-6) / d.DT)
            seg = env[max(a, 0):a + n]
            got, st, _ = d.reader_demod(seg, t_env0 + a * d.DT, check="bcc" if name == "UID+BCC" else "crc")
            ok = got == b and st == "ok"
            depth = (max(seg) - min(seg)) / (max(seg) + min(seg)) * 100 if seg else float("nan")
            print("  %-8s reader: %-6s %s  (kedalaman modulasi %.1f%%) -> %s" % (name, st, got, depth, "LULUS" if ok else "GAGAL"))
            rows.append(dict(bagian="TX " + label, frame=name, status=st, data=str(got),
                             hasil="LULUS" if ok else "GAGAL", kedalaman_pct=round(depth, 1)))


def main():
    rows = []
    check_rx(rows)
    check_tx(rows)
    if rows:
        keys = ["bagian", "frame", "status", "data", "hasil", "kedalaman_pct"]
        with open("d3_ngspice_result.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=keys, restval="-")
            w.writeheader(); w.writerows(rows)
        print("\nd3_ngspice_result.csv tersimpan.")


if __name__ == "__main__":
    main()
