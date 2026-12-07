"""YEKVO D1 - model independen untuk A1 s/d A4 (evidence tier: MODEL).

Semua angka protokol adalah angka belajar. Cocokkan dengan dokumen
ISO/IEC 14443 terkontrol sebelum dipakai sebagai kontrak final.
Jalankan: python3 d1_models.py
"""
import math

FC = 13.56e6                 # Hz, carrier
T_BIT = 128 / FC             # durasi 1 bit di 106 kbps (detik)
F_SUB = FC / 16              # subcarrier 847.5 kHz
T_PAUSE_NOM = 2.5e-6         # lebar pause nominal (ASUMSI, cek spesifikasi)


def amp(f, f0, q):
    """Amplitudo relatif resonator (puncak = 1) di frekuensi f."""
    x = f / f0 - f0 / f
    return 1 / math.sqrt(1 + (q * x) ** 2)


# ---------------- A2: Modified Miller ----------------
def miller_encode(bits):
    """Urutan X/Y/Z untuk Type-A 106 kbps (aturan belajar).

    SOF = Z; '1' = X; '0' = Y, kecuali sesudah SOF atau sesudah '0' -> Z.
    EOF = '0' (pakai aturan sama) lalu Y.
    """
    seq, prev = ["Z"], "start"
    for b in list(bits) + [0]:          # +[0] = bagian pertama EOF
        if b:
            seq.append("X"); prev = "1"
        else:
            seq.append("Z" if prev in ("start", "0") else "Y"); prev = "0"
    seq.append("Y")
    return seq


def pause_starts(seq):
    """Waktu mulai tiap pause (detik). X: pause di tengah bit, Z: di awal."""
    out = []
    for i, s in enumerate(seq):
        if s == "X":
            out.append(i * T_BIT + 64 / FC)
        elif s == "Z":
            out.append(i * T_BIT)
    return out


def min_carrier_gap(seq, t_pause=T_PAUSE_NOM):
    p = pause_starts(seq)
    gaps = [p[i + 1] - (p[i] + t_pause) for i in range(len(p) - 1)]
    return min(gaps) if gaps else None


def measured_pause(t_pause, tau, vth):
    """Lebar pause yang 'dilihat' comparator (model 1 kutub, tau total)."""
    v_end = math.exp(-t_pause / tau)
    if v_end >= vth:
        return 0.0                      # amplop tidak pernah turun di bawah threshold
    t_fall = tau * math.log(1 / vth)
    t_rise = tau * math.log((1 - v_end) / (1 - vth))
    return t_pause - t_fall + t_rise


def tau_antenna(q, f0=FC):
    """Konstanta waktu amplop antena: tau = Q / (pi * f0)."""
    return q / (math.pi * f0)


def bits_lsb(byte, n=8):
    return [(byte >> i) & 1 for i in range(n)]


# ---------------- A3: Manchester + subcarrier ----------------
def manchester_seq(bits):
    """D = logika 1 (modulasi paruh pertama), E = logika 0 (paruh kedua),
    F = tanpa modulasi. SOF = D, EOF = F (aturan belajar)."""
    return ["D"] + ["D" if b else "E" for b in bits] + ["F"]


def example_antenna(L=2e-6, cpar=8e-12, q_loaded=15, n=4, area=0.070 * 0.040):
    """Antena CONTOH (ASUMSI latihan, bukan hasil ukur).

    Tegangan induksi: V = 2*pi*f*N*A*mu0*H (rms, medan tegak lurus).
    Batas atas tanpa limiter: V_res ~ Q * V_induksi (model linear).
    """
    mu0 = 4e-7 * math.pi
    w = 2 * math.pi * FC
    c_total = 1 / (w * w * L)
    print("\n== Antena contoh (ASUMSI latihan) ==")
    print("L=%.1f uH  Ctotal=%.1f pF  Cpar=%.0f pF  Ctune=%.1f pF  Q_loaded=%d  Rs_ekuiv=%.1f ohm"
          % (L * 1e6, c_total * 1e12, cpar * 1e12, (c_total - cpar) * 1e12,
             q_loaded, w * L / q_loaded))
    for h in (1.5, 7.5):
        v = w * n * area * mu0 * h
        print("H=%.1f A/m: V_induksi=%.2f Vrms (%.2f Vpk)  batas atas resonan tanpa limiter=%.0f Vpk"
              % (h, v, v * math.sqrt(2), q_loaded * v * math.sqrt(2)))


def main():
    us = 1e6
    print("== Angka dasar ==")
    print("T_bit = %.3f us | subcarrier = %.1f kHz | 1 bit = %d siklus subcarrier"
          % (T_BIT * us, F_SUB / 1e3, round(T_BIT * F_SUB)))
    print("FDT (bit terakhir 1) = %.2f us | (bit terakhir 0) = %.2f us"
          % (1236 / FC * us, 1172 / FC * us))

    print("\n== A1: tegangan relatif di carrier dan sideband subcarrier ==")
    for q in (10, 20, 30, 60):
        a_sb = amp(FC + F_SUB, FC, q)
        print("Q=%2d  BW=%4.0f kHz  tau_antena=%.2f us  sideband +-847.5kHz=%.2f"
              % (q, FC / q / 1e3, tau_antenna(q) * us, a_sb))

    print("\n== A2: 10 kasus waveform Modified Miller ==")
    cases = [
        ("W01 REQA 0x26 (7 bit)", bits_lsb(0x26, 7)),
        ("W02 satu bit 1", [1]),
        ("W03 satu bit 0 (Z sesudah SOF)", [0]),
        ("W04 dua 0 berturut", [1, 0, 0]),
        ("W05 1 lalu 0 (Y)", [1, 0]),
        ("W06 selang-seling 1010", [1, 0, 1, 0]),
        ("W07 semua 1 (0xFF)", bits_lsb(0xFF)),
        ("W08 semua 0 (0x00)", bits_lsb(0x00)),
    ]
    for name, b in cases:
        s = miller_encode(b)
        print("%-32s bits=%s  seq=%s  gap_min=%.2f us"
              % (name, "".join(map(str, b)), "".join(s), min_carrier_gap(s) * us))
    print("W09/W10 = threshold & Q (lihat tabel di bawah)")

    print("\n== A2: lebar pause terukur vs threshold (pause asli %.1f us) ==" % (T_PAUSE_NOM * us))
    tau_det = 0.3e-6                    # ASUMSI detektor RC
    for q in (10, 30, 60):
        tau = tau_antenna(q) + tau_det  # pendekatan kasar: 2 kutub -> 1 kutub
        row = ["Vth=%.1f: %.2f us" % (v, measured_pause(T_PAUSE_NOM, tau, v) * us)
               for v in (0.3, 0.5, 0.7)]
        print("Q=%2d tau_total=%.2f us | %s" % (q, tau * us, " | ".join(row)))

    print("\n== A3: contoh Manchester ==")
    print("ATQA byte 0x04 ->", "".join(manchester_seq(bits_lsb(0x04))))

    example_antenna()


if __name__ == "__main__":
    main()
