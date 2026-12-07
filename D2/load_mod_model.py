"""A3-D2 - model saklar beban (load modulation): kedalaman modulasi, stres, subcarrier, reset.

Evidence tier: MODEL (Python, tanpa hardware). Jalankan: python load_mod_model.py
Rangkaian antena dari A1-D2 (tidak diubah): Rs 4.26 ohm, L 2.0 uH, Ctotal 68.9 pF, Rp 4.09 kohm.
Saklar beban: 2x N-FET BSS123 (100 V, 170 mA) + gerbang AND (referensi OpenPICC v0.4).
Nilai Rmod per langkah TIDAK terbaca di skematik OpenPICC -> ASUMSI: LOAD1 2 kohm, LOAD2 1 kohm.
"""
import math

FC = 13.56e6
W = 2 * math.pi * FC
RS, L, CTOT, RP = 4.26, 2.0e-6, 68.9e-12, 4090.0
V_CLAMP = 3.3
F_SUB = FC / 16
Q = 15.0
TAU_ANT = Q / (math.pi * FC)
R_LOAD1, R_LOAD2 = 2000.0, 1000.0           # ASUMSI
FET_ID_MAX, FET_VDS_MAX = 0.170, 100.0      # BSS123 (referensi)


def par(*rs):
    return 1 / sum(1 / r for r in rs)


def card(rmod=None, v_ind=1.0):
    """Arus coil dan tegangan antena (linear, tanpa clamp) untuk V_ind 1 V."""
    rp = RP if rmod is None else par(RP, rmod)
    zc = 1 / (1j * W * CTOT)
    zpar = zc * rp / (zc + rp)
    i = v_ind / (RS + 1j * W * L + zpar)
    return abs(i), abs(i * zpar), rp


def steps():
    print("== 1. Kedalaman modulasi per langkah (medan lemah, linear) ==")
    i_off, v_off, _ = card()
    print("OFF        : I_coil = %.1f mA/V, V_ant = %.1f x V_ind" % (i_off * 1e3, v_off))
    rows = []
    for name, rmod in (("LOAD1", R_LOAD1), ("LOAD2", R_LOAD2), ("LOAD1+2", par(R_LOAD1, R_LOAD2))):
        i_on, v_on, rp = card(rmod)
        depth = abs(i_off - i_on) / (i_off + i_on)
        q_on = rp / (W * L)
        q_on = 1 / (1 / q_on + RS / (W * L))
        rows.append((name, rmod, depth, v_on, q_on))
        print("%-10s : Rmod = %6.0f ohm, Q saat ON = %4.1f, V_ant = %4.1f x V_ind, kedalaman = %4.1f %%"
              % (name, rmod, q_on, v_on, depth * 100))
    return rows


def stress(rows):
    print("\n== 2. Stres FET (kasus terburuk: tegangan antena = clamp %.1f V) ==" % V_CLAMP)
    ok = True
    for name, rmod, *_ in rows:
        i_pk = V_CLAMP / rmod
        p = (V_CLAMP / math.sqrt(2)) ** 2 / rmod
        good = i_pk < FET_ID_MAX and V_CLAMP < FET_VDS_MAX
        ok &= good
        print("%-8s: I puncak = %5.1f mA (batas 170), Vds = %.1f V (batas 100), P resistor = %4.1f mW -> %s"
              % (name, i_pk * 1e3, V_CLAMP, p * 1e3, "OK" if good else "MELEBIHI"))
    return ok


def subcarrier():
    print("\n== 3. Respons subcarrier 847.5 kHz (amplop antena orde-1, tau = %.2f us) ==" % (TAU_ANT * 1e6))
    half = 1 / F_SUB / 2
    ratio = math.tanh(half / (2 * TAU_ANT))
    print("Setengah periode subcarrier = %.2f us -> amplop hanya mencapai %.0f %% ayunan penuh" % (half * 1e6, ratio * 100))
    for q in (10, 15, 20, 30):
        tau = q / (math.pi * FC)
        print("  Q = %2d: tau = %.2f us, ayunan = %3.0f %%" % (q, tau * 1e6, math.tanh(half / (2 * tau)) * 100))
    return ratio


def gate(mod, en, pulldown=True, invert_en=False, use_and=True):
    """Level gate FET. Pin 'Z' = FPGA belum terkonfigurasi / reset (tri-state)."""
    res = lambda x: (0 if pulldown else "X") if x == "Z" else x
    m, e = res(mod), res(en)
    if invert_en and en != "Z":            # fault hanya terjadi di logika RTL (setelah konfigurasi)
        e = 1 - e
    if not use_and:                         # desain tanpa gerbang: FET digerakkan langsung oleh EN
        return e
    if "X" in (m, e):
        return "X"
    return m & e


def reset_proof():
    print("\n== 4. Bukti saklar OFF saat reset (fault: TX enable dibalik) ==")
    states = [("power-up / FPGA belum dikonfigurasi", "Z", "Z"),
              ("reset aktif (RTL tahan MOD=0, EN=0)", 0, 0),
              ("idle, menunggu FDT", 0, 0),
              ("transmisi, subcarrier ON", 1, 1)]
    designs = [("AND + pull-down, normal", dict()),
               ("AND + pull-down, EN dibalik (fault)", dict(invert_en=True)),
               ("tanpa AND, EN dibalik (fault)", dict(invert_en=True, use_and=False)),
               ("AND tanpa pull-down", dict(pulldown=False))]
    all_ok = {}
    for dname, kw in designs:
        print(" ", dname)
        ok = True
        for sname, mod, en in states:
            g = gate(mod, en, **kw)
            expect_on = sname.startswith("transmisi")
            bad = (g == 1 and not expect_on) or g == "X"
            ok &= not bad
            print("    %-40s gate = %-2s %s" % (sname, g, "<- BAHAYA" if bad else ""))
        all_ok[dname] = ok
    return all_ok


def pullup_divider():
    print("\n== 5. Pull-down vs pull-up internal FPGA saat konfigurasi (ASUMSI pull-up 10-50 kohm) ==")
    print("   ambang LVC: LOW pasti <= 0.8 V, HIGH pasti >= 2.0 V")
    for rpd in (10e3, 4.7e3, 2.2e3):
        cells = []
        for rpu in (10e3, 20e3, 50e3):
            v = 3.3 * rpd / (rpd + rpu)
            cells.append("Rpu %2.0fk -> %.2f V %s" % (rpu / 1e3, v, "OK" if v <= 0.8 else "TIDAK PASTI"))
        print("   pull-down %4.1fk: %s" % (rpd / 1e3, " | ".join(cells)))


def main():
    rows = steps()
    stress(rows)
    subcarrier()
    reset_proof()
    pullup_divider()


if __name__ == "__main__":
    main()
