"""A1-D1 independent model: antena resonan, detuning akibat perubahan C.

Model: satu resonator RLC sederhana. Amplitudo dinormalisasi (puncak = 1).
Asumsi: Q tetap, L tetap, tidak ada efek beban chip selain yang sudah
termasuk di Q (loaded Q). Evidence tier: MODEL.
"""
import math

FC = 13.56  # MHz, carrier


def f0_after(c_change_pct, f0_old=FC):
    """f0 baru kalau C berubah c_change_pct persen (L tetap)."""
    return f0_old / math.sqrt(1.0 + c_change_pct / 100.0)


def amp_exact(f, f0, q):
    """Amplitudo relatif di frekuensi f untuk resonator beresonansi di f0."""
    x = f / f0 - f0 / f
    return 1.0 / math.sqrt(1.0 + (q * x) ** 2)


def amp_approx(f0_new, q, f0_old=FC):
    """Rumus perkiraan yang dihitung tangan: delta = 2Q * (df/f0)."""
    d = 2.0 * q * (f0_new - f0_old) / f0_old
    return 1.0 / math.sqrt(1.0 + d * d)


def tol_c_up(q, a_min=1.0 / math.sqrt(2.0)):
    """Kenaikan C maksimum (%) supaya amplitudo di carrier >= a_min.

    Default a_min = 0.707 (turun 3 dB). Dari Q*(r - 1/r) = sqrt(1/a_min^2 - 1),
    dengan r = FC/f0_baru, dan C_baru/C_lama = r^2.
    """
    k = math.sqrt(1.0 / (a_min * a_min) - 1.0) / q
    r = (k + math.sqrt(k * k + 4.0)) / 2.0
    return (r * r - 1.0) * 100.0


def main():
    print("== Toleransi C naik untuk amplitudo >= 0.707 (-3 dB) ==")
    for q in (10, 30, 60):
        print("Q=%2d  C boleh naik maks %.1f %%" % (q, tol_c_up(q)))
    print()
    print("== Fault C +20% ==")
    f0 = f0_after(20)
    print("rasio f0_baru/f0_lama = %.4f" % (f0 / FC))
    print("geser                 = %.3f %%" % ((f0 / FC - 1) * 100))
    print("f0 baru               = %.3f MHz" % f0)
    for q in (10, 30, 60):
        print("Q=%2d  BW=%4.0f kHz  A_exact=%.3f  A_approx=%.3f  power=%.1f %%"
              % (q, f0 / q * 1000, amp_exact(FC, f0, q),
                 amp_approx(f0, q), amp_exact(FC, f0, q) ** 2 * 100))

    print()
    print("== C +3% (toleransi kecil) ==")
    f0 = f0_after(3)
    print("geser = %.2f %%, f0 = %.3f MHz" % ((f0 / FC - 1) * 100, f0))
    for q in (10, 30, 60):
        print("Q=%2d  A_exact=%.2f" % (q, amp_exact(FC, f0, q)))


if __name__ == "__main__":
    main()
