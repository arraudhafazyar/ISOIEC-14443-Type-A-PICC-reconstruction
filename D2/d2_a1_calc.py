"""A1-D2 - antena + matching + clamp: hitungan dan model independen (MODEL, tanpa hardware).

Spesifikasi D1 TIDAK diubah: f0 = 13.56 MHz, L = 2.0 uH, Cpar = 8 pF,
Ctune = 60.9 pF, loaded Q usulan 15 (rentang 10-20), clamp <= 3.3 V.
D2 menambah: Q coil (referensi NXP: > 30, dipakai 40), dan Rp beban yang
dibutuhkan supaya loaded Q = 15.

Jalankan: python3 d2_a1_calc.py
Kalau file hasil ngspice (ac_*.txt) ada di folder yang sama, script
ini juga membandingkannya (model Python vs ngspice).
"""
import cmath
import math
import os

FC = 13.56e6
W0 = 2 * math.pi * FC
L = 2.0e-6
CPAR = 8e-12
CTUNE = 60.9e-12
Q_COIL = 40.0          # ASUMSI dari referensi NXP (Q coil > 30)
Q_TARGET = 15.0        # usulan D1 (spesifikasi, tidak diubah)
V_CLAMP = 3.3          # batas TP2 (spesifikasi D1)

RS = W0 * L / Q_COIL                          # resistansi seri coil
Q_LOAD = 1 / (1 / Q_TARGET - 1 / Q_COIL)      # Q dari beban saja
RP_TARGET = Q_LOAD * W0 * L                   # resistor paralel yang dibutuhkan


def gain(f, ctot, rp):
    """V(ant) / V(induksi) untuk rangkaian: V_ind - Rs - L - [C || Rp]."""
    w = 2 * math.pi * f
    zc = 1 / (1j * w * ctot)
    zpar = zc if rp is None else (zc * rp) / (zc + rp)
    return abs(zpar / (zpar + RS + 1j * w * L))


def sweep(ctot, rp, f1=10e6, f2=17e6, n=20001):
    fs = [f1 + (f2 - f1) * k / (n - 1) for k in range(n)]
    gs = [gain(f, ctot, rp) for f in fs]
    return fs, gs


def peak_bw(fs, gs):
    i = max(range(len(gs)), key=gs.__getitem__)
    g3 = gs[i] / math.sqrt(2)
    lo = next(fs[k] for k in range(i, 0, -1) if gs[k] < g3)
    hi = next(fs[k] for k in range(i, len(gs)) if gs[k] < g3)
    return fs[i], gs[i], hi - lo


def clamp_transient(v_ind_pk, ctot, rp, t_end=30e-6, dt=0.2e-9):
    """Transient dengan clamp ideal +-V_CLAMP. Return (v puncak, i clamp puncak, P clamp rata2)."""
    i_l, v = 0.0, 0.0
    v_pk = i_pk = e_clamp = 0.0
    n = int(t_end / dt)
    t_avg0 = t_end / 2
    for k in range(n):
        t = k * dt
        vin = v_ind_pk * math.sin(W0 * t)
        i_l += (vin - RS * i_l - v) / L * dt
        i_c = i_l - (v / rp if rp else 0.0)
        v_new = v + i_c / ctot * dt
        i_cl = 0.0
        if abs(v_new) > V_CLAMP:
            v_new = math.copysign(V_CLAMP, v_new)
            i_cl = i_l - v_new / rp          # arus berlebih dibuang ke clamp
        v = v_new
        if t > t_avg0:
            v_pk = max(v_pk, abs(v))
            i_pk = max(i_pk, abs(i_cl))
            e_clamp += abs(i_cl * v) * dt
    return v_pk, i_pk, e_clamp / (t_end - t_avg0)


def read_ngspice(fn):
    fs, gs = [], []
    for line in open(fn):
        p = line.split()
        if len(p) >= 2:
            try:
                fs.append(float(p[0])); gs.append(float(p[-1]))
            except ValueError:
                pass
    return fs, gs


def main():
    ctot = CTUNE + CPAR
    print("== 1. Hitungan dasar ==")
    print("Ctotal = %.1f pF -> f0 = %.3f MHz" % (ctot * 1e12, 1 / (2 * math.pi * math.sqrt(L * ctot)) / 1e6))
    print("Q_coil = %.0f (ASUMSI, NXP > 30) -> Rs coil = %.2f ohm" % (Q_COIL, RS))
    print("Target loaded Q = %.0f -> Q_beban = %.1f -> Rp = %.0f ohm" % (Q_TARGET, Q_LOAD, RP_TARGET))

    print("\n== 2. Satu variabel terkontrol: Rp (model Python) ==")
    print("%-12s %10s %10s %10s %8s" % ("Rp", "f_puncak", "gain_pk", "BW", "Q"))
    cases = [("tanpa beban", None), ("10 kohm", 10e3), ("%.0f ohm" % RP_TARGET, RP_TARGET), ("2 kohm", 2e3)]
    for name, rp in cases:
        f, g, bw = peak_bw(*sweep(ctot, rp))
        print("%-12s %7.3f MHz %10.1f %7.0f kHz %8.1f" % (name, f / 1e6, g, bw / 1e3, f / bw))

    print("\n== 3. Fault C +20% (Rp target) ==")
    f, g, bw = peak_bw(*sweep(ctot * 1.2, RP_TARGET))
    print("f_puncak = %.3f MHz, gain di 13.56 MHz = %.2f (vs %.2f normal)"
          % (f / 1e6, gain(FC, ctot * 1.2, RP_TARGET), gain(FC, ctot, RP_TARGET)))

    print("\n== 4. Clamp +-%.1f V (transient, clamp ideal) ==" % V_CLAMP)
    for v_ind in (2.5, 12.7):   # dari D1: H = 1.5 dan 7.5 A/m
        v_pk, i_pk, p = clamp_transient(v_ind, ctot, RP_TARGET)
        print("V_ind = %4.1f Vpk -> V(ant) puncak = %.2f V, I clamp puncak = %.0f mA, P clamp rata2 = %.0f mW"
              % (v_ind, v_pk, i_pk * 1e3, p * 1e3))

    files = [fn for fn in sorted(os.listdir(".")) if fn.startswith("ac_") and fn.endswith(".txt")]
    if files:
        print("\n== 5. Bandingkan dengan ngspice ==")
        for fn in files:
            f, g, bw = peak_bw(*read_ngspice(fn))
            print("%-18s f_puncak=%.3f MHz gain_pk=%.1f BW=%.0f kHz Q=%.1f" % (fn, f / 1e6, g, bw / 1e3, f / bw))
    else:
        print("\n(belum ada ac_*.txt; jalankan dulu: ngspice -b a1_antenna_d2.cir)")


if __name__ == "__main__":
    main()
