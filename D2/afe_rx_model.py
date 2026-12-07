"""A2-D2 - model perilaku rantai RX: antena -> clamp -> dioda -> filter -> comparator.

Evidence tier: MODEL (Python, tanpa hardware, tanpa ngspice). Jalankan: python d2/afe_rx_model.py
Output: tabel di layar + afe_rx_results.csv

Spesifikasi yang dipakai (tidak diubah):
- f0 13.56 MHz, loaded Q 15 (A1), clamp 3.3 V (A1), pause 2.5 us (A2, ASUMSI belajar),
  tau detektor 0.3 us (A2 D1), threshold relatif sekitar 50% (A2 D1, usulan),
  polaritas rx_pause_n: 1 = carrier ada, 0 = pause.
Referensi komponen: dioda BAS216 (drop sekitar 0.6 V), filter R16 10k / C6 10p = 100 ns,
comparator LM211 dengan hysteresis (OpenPICC v0.4).
"""
import csv
import math
import random

from d1_models import FC, T_BIT, T_PAUSE_NOM, miller_encode, pause_starts, bits_lsb

Q = 15.0
TAU_ANT = Q / (math.pi * FC)     # 0.352 us
V_CLAMP = 3.3
V_DIODE = 0.6
TAU_CHARGE = 10e-9
TAU_DET = 0.3e-6
TAU_FILT = 10e3 * 10e-12         # 100 ns
HYST = 0.05                      # hysteresis = 5% dari level stabil
DT = 1 / (FC * 20)               # 20 sampel per siklus carrier
T_LEAD = 10e-6                   # carrier stabil sebelum frame


def simulate(bits=None, v_ind=2.5, k_th=0.5, noise=0.0, phase_deg=0.0, seed=1, t_pause=T_PAUSE_NOM,
             jitter=0.0, amp_scale=1.0):
    """Return (true_pauses[(start,end)], fall_edges, rise_edges, v_steady).

    jitter: deviasi standar acak waktu mulai tiap pause (detik), default 0 (D3).
    amp_scale: pengali amplitudo antena, misalnya karena detuning (D3), default 1.
    """
    if bits is None:
        bits = bits_lsb(0x26, 7)
    seq = miller_encode(bits)
    shift = phase_deg / 360.0 / FC
    jr = random.Random(seed + 1000)
    pauses = []
    for s in pause_starts(seq):
        j = jr.gauss(0.0, jitter) if jitter else 0.0
        pauses.append((T_LEAD + s + shift + j, T_LEAD + s + shift + j + t_pause))
    v_ind = v_ind * amp_scale
    t_end = T_LEAD + len(seq) * T_BIT + 5e-6
    rng = random.Random(seed)
    w = 2 * math.pi * FC

    env = Q * v_ind            # mulai dari keadaan stabil
    env = min(env, V_CLAMP)
    v_det = max(env - V_DIODE, 0.0)
    v_f = v_det
    out, falls, rises = 1, [], []
    v_steady = None
    p_idx = 0
    n = int(t_end / DT)
    for k in range(n):
        t = k * DT
        while p_idx < len(pauses) and t >= pauses[p_idx][1]:
            p_idx += 1
        in_pause = p_idx < len(pauses) and pauses[p_idx][0] <= t < pauses[p_idx][1]
        target = 0.0 if in_pause else Q * v_ind
        env += (target - env) * DT / TAU_ANT
        env = min(env, V_CLAMP)                  # clamp membatasi energi antena
        v_ant = env * math.sin(w * t)
        if noise:
            v_ant += rng.gauss(0.0, noise * V_CLAMP)
        v_ant = max(-V_CLAMP, min(V_CLAMP, v_ant))
        if v_ant - V_DIODE > v_det:              # dioda konduksi
            v_det += (v_ant - V_DIODE - v_det) * DT / TAU_CHARGE
        else:
            v_det -= v_det * DT / TAU_DET
        v_f += (v_det - v_f) * DT / TAU_FILT
        if v_steady is None and t >= T_LEAD - 1e-6:
            v_steady = v_f                       # level referensi threshold relatif
        if v_steady is None:
            continue
        vth, h = k_th * v_steady, HYST * v_steady
        if out == 1 and v_f < vth - h / 2:
            out = 0; falls.append(t)
        elif out == 0 and v_f > vth + h / 2:
            out = 1; rises.append(t)
    return pauses, falls, rises, v_steady


def analyse(pauses, falls, rises, win=1.5e-6):
    """Cocokkan edge terdeteksi dengan pause sebenarnya."""
    d_fall, d_rise, widths, missed = [], [], [], 0
    used = set()
    for (s, e) in pauses:
        cand = [i for i, tf in enumerate(falls) if abs(tf - s) < win and i not in used]
        if not cand:
            missed += 1
            continue
        i = cand[0]; used.add(i)
        d_fall.append(falls[i] - s)
        r = [tr for tr in rises if tr > falls[i]]
        if r:
            d_rise.append(r[0] - e); widths.append(r[0] - falls[i])
    false_edges = len(falls) - len(used)
    m = lambda xs: sum(xs) / len(xs) if xs else float("nan")
    return dict(missed=missed, false_edges=false_edges, d_fall=m(d_fall), d_rise=m(d_rise), width=m(widths))


def edge_list(falls, rises):
    ev = [(t, "turun") for t in falls] + [(t, "naik") for t in rises]
    return sorted(ev)


def first_changed(base, other, tol=10e-9):
    for i, ((tb, kb), (to, ko)) in enumerate(zip(base, other)):
        if kb != ko or abs(tb - to) > tol:
            return "edge #%d (%s), geser %+.0f ns" % (i + 1, kb, (to - tb) * 1e9)
    if len(base) != len(other):
        return "jumlah edge beda (%d vs %d)" % (len(base), len(other))
    return "tidak ada"


CASES = [
    # id, variabel yang diubah, v_ind, k_th, noise, phase
    ("RX-00", "baseline", 2.5, 0.5, 0.0, 0),
    ("RX-01", "threshold 0.3", 2.5, 0.3, 0.0, 0),
    ("RX-02", "threshold 0.7", 2.5, 0.7, 0.0, 0),
    ("RX-03", "noise 2%", 2.5, 0.5, 0.02, 0),
    ("RX-04", "noise 10%", 2.5, 0.5, 0.10, 0),
    ("RX-05", "fase 90 derajat", 2.5, 0.5, 0.0, 90),
    ("RX-06", "fase 180 derajat", 2.5, 0.5, 0.0, 180),
    ("RX-07", "medan lemah (tanpa clipping)", 0.2, 0.5, 0.0, 0),
    ("RX-08", "medan kuat (clipping)", 12.7, 0.5, 0.0, 0),
]


def main():
    rows, base_edges = [], None
    print("%-6s %-30s %6s %6s %9s %9s %9s" % ("ID", "variabel", "miss", "false", "d_fall", "d_rise", "lebar"))
    for cid, name, v_ind, k_th, noise, ph in CASES:
        pauses, falls, rises, vst = simulate(v_ind=v_ind, k_th=k_th, noise=noise, phase_deg=ph)
        a = analyse(pauses, falls, rises)
        edges = edge_list(falls, rises)
        if base_edges is None:
            base_edges = edges
        fc = first_changed(base_edges, edges) if cid != "RX-00" else "-"
        print("%-6s %-30s %6d %6d %6.0f ns %6.0f ns %6.2f us   first change: %s"
              % (cid, name, a["missed"], a["false_edges"], a["d_fall"] * 1e9, a["d_rise"] * 1e9, a["width"] * 1e6, fc))
        rows.append(dict(case_id=cid, variable=name, v_ind_pk=v_ind, k_threshold=k_th, noise_rel=noise,
                         phase_deg=ph, n_pause=len(pauses), missed=a["missed"], false_edges=a["false_edges"],
                         delay_fall_ns=round(a["d_fall"] * 1e9, 1), delay_rise_ns=round(a["d_rise"] * 1e9, 1),
                         pause_width_us=round(a["width"] * 1e6, 3), first_changed_edge=fc,
                         v_steady=round(vst, 3), tier="MODEL"))
    with open("afe_rx_results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    print("\nafe_rx_results.csv tersimpan (%d kasus). Lebar pause asli = %.2f us." % (len(rows), T_PAUSE_NOM * 1e6))


if __name__ == "__main__":
    main()
