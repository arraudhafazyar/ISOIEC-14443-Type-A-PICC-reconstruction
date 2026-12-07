"""D3 - rantai percakapan ujung ke ujung: reader -> A1/A2 -> RTL RX -> firmware -> RTL TX -> A3 -> reader.

Evidence tier: MODEL. RTL dan firmware di sini adalah PENGGANTI (stand-in) sederhana buatan A-owner,
karena RTL R1/R2 dan firmware F* tidak tersedia. Bukan RTL-SIM.

Pemakaian sebagai modul: handshake(...) dipanggil oleh d3_run.py.
"""
import math
import random

from d1_models import FC, T_BIT, T_PAUSE_NOM, miller_encode, pause_starts, bits_lsb
import afe_rx_model as rx
import load_mod_model as lm
import rf_oracle as orc

CYC = 1 / FC
T_LEAD = rx.T_LEAD
UID = [0x04, 0xA2, 0xB3, 0xC4]
BCC = 0xD1
SAK = 0x08                                     # ASUMSI (nilai umum kartu MIFARE 1K)
FDT_BIT1, FDT_BIT0 = 1236 * CYC, 1172 * CYC    # angka belajar; acuan: akhir pause terakhir reader (ASUMSI)
RTL_SYNC = 2 * CYC                             # sinkronisasi 2 flip-flop di FPGA
T_GATE = 15e-9                                 # gerbang AND + saklar FET (ASUMSI)
FDT_TOL = 0.5e-6                               # batas error FDT sementara (ASUMSI, cek ISO)


def frames():
    """Tiga pertukaran: (nama, bit reader, short_frame?)"""
    return [("REQA", bits_lsb(0x26, 7)),
            ("ANTICOLL", orc.frame_bits([0x93, 0x20])),
            ("SELECT", orc.frame_bits(orc.SELECT))]


# ---------------- RTL RX pengganti (berbasis counter di clock carrier) ----------------
PAUSE_MIN, PAUSE_MAX = 14, 54        # lebar pause yang diterima RTL, dalam siklus carrier (1.0-4.0 us, ASUMSI)


def rtl_rx(falls, rises, invert=False):
    """Pengganti RTL RX: sampel rx_pause_n di clock carrier, pakai counter.

    Langkah: (1) pasangkan edge turun-naik jadi pause, tolak lebar di luar PAUSE_MIN..MAX;
    (2) edge turun pertama = SOF, grid bit 128 siklus; (3) posisi pause -> X/Y/Z; (4) tabel -> bit.
    invert=True: RTL membaca polaritas terbalik (level HIGH dianggap pause).
    Return (bits, simbol, status, waktu edge naik terakhir).
    """
    if invert:
        falls, rises = list(rises), list(falls)
    nf = [int(round(t / CYC)) for t in falls]
    nr = [int(round(t / CYC)) for t in rises]
    pauses = []
    for f in nf:
        r = next((x for x in nr if x > f), None)
        if r is None:
            continue
        if not PAUSE_MIN <= r - f <= PAUSE_MAX:
            return None, [], "lebar pause tidak sah (%d siklus)" % (r - f), None
        pauses.append((f, r))
    if not pauses:
        return None, [], "tidak ada pause", None
    n0 = pauses[0][0]
    starts = [p[0] for p in pauses]
    n_slots = (starts[-1] - n0) // 128 + 3
    syms = []
    for k in range(n_slots):
        lo, hi = n0 + 128 * k - 32, n0 + 128 * (k + 1) - 32
        hit = [n - (n0 + 128 * k) for n in starts if lo <= n < hi]
        syms.append("?" if len(hit) > 1 else "Y" if not hit else ("Z" if abs(hit[0]) < 32 else "X"))
    table = {("start", "X"): (1, "1"), ("1", "X"): (1, "1"), ("0", "X"): (1, "1"),
             ("start", "Z"): (0, "0"), ("0", "Z"): (0, "0"), ("1", "Y"): (0, "0")}
    bits, prev, status = [], "start", "EOF tidak ditemukan"
    for s in syms[1:]:
        if (prev, s) in table:
            b, prev = table[(prev, s)]
            bits.append(b)
        elif prev == "0" and s == "Y":
            bits, status = bits[:-1], "ok"
            break
        else:
            status = "simbol %s tidak sah sesudah %s" % (s, prev)
            break
    last_rise = pauses[-1][1] * CYC
    return bits, syms, status, last_rise


def first_bad_symbol(syms, bits_true):
    exp = miller_encode(bits_true)
    for i, (a, b) in enumerate(zip(syms, exp)):
        if a != b:
            return i
    return None if len(syms) >= len(exp) else len(syms)


# ---------------- firmware pengganti ----------------
def firmware(data):
    if data == [0x26]:
        return [0x04, 0x00]                                   # ATQA
    if data == [0x93, 0x20]:
        return UID + [BCC]                                    # UID + BCC
    if data == orc.SELECT:
        return [SAK] + orc.crc_a([SAK])                       # SAK + CRC
    return None


# ---------------- RTL TX pengganti + A3 analog ----------------
DT = CYC / 4


def tx_gate(resp, t_start, reset_at=None, en_inverted=False, tx_polarity_inverted=False):
    """Waktu-waktu gate FET (list (t_on, t_off)). Subcarrier = fc/16, Manchester per setengah bit."""
    halves = orc.manchester_halves(orc.frame_bits(resp))
    if tx_polarity_inverted:
        halves = halves[:2] + [1 - h if i < len(halves) - 4 else h for i, h in enumerate(halves[2:])]
    if en_inverted:                                           # AND + pull-down: gate tidak pernah ON
        return [], halves
    out = []
    for i, h in enumerate(halves):
        if not h:
            continue
        a = t_start + i * 64 * CYC
        for c in range(4):                                    # 4 periode subcarrier per setengah bit
            on, off = a + c * 16 * CYC, a + c * 16 * CYC + 8 * CYC
            if reset_at is not None and on >= reset_at:
                return out, halves
            if reset_at is not None and off > reset_at:
                off = reset_at + RTL_SYNC
            out.append((on + T_GATE, off + T_GATE))
    return out, halves


def antenna_current(gates, t0, t1):
    """Amplop arus coil (orde-1, tau tergantung keadaan saklar). Saklar = LOAD2 (1 kohm)."""
    i_off = lm.card()[0]
    i_on = lm.card(1000.0)[0]
    q_on = 1 / (1 / (lm.par(lm.RP, 1000.0) / (lm.W * lm.L)) + lm.RS / (lm.W * lm.L))
    tau_off, tau_on = 15 / (math.pi * FC), q_on / (math.pi * FC)
    n = int((t1 - t0) / DT)
    env, y, g = [], i_off, 0
    gi = 0
    for k in range(n):
        t = t0 + k * DT
        while gi < len(gates) and t >= gates[gi][1]:
            gi += 1
        on = gi < len(gates) and gates[gi][0] <= t < gates[gi][1]
        target, tau = (i_on, tau_on) if on else (i_off, tau_off)
        y += (target - y) * DT / tau
        env.append(y)
    return env, i_off, i_on


def parity_bytes(bits):
    if len(bits) % 9:
        return None, "panjang %d bit tidak sah" % len(bits)
    out = []
    for k in range(0, len(bits), 9):
        byte = bits[k:k + 8]
        if (sum(byte) + bits[k + 8]) % 2 != 1:
            return None, "paritas salah di byte %d" % (k // 9)
        out.append(sum(b << i for i, b in enumerate(byte)))
    return out, "ok"


def reader_demod(env, t0, noise=0.0, seed=3, check="crc"):
    """Reader: cari subcarrier 847.5 kHz di amplop arus, lalu baca setengah bit -> Manchester."""
    rng = random.Random(seed)
    if noise:
        env = [e + rng.gauss(0, noise * env[0]) for e in env]
    per = int(round(16 * CYC / DT))                           # sampel per periode subcarrier
    w = 2 * math.pi / per
    amp = [0.0] * len(env)
    for k in range(per, len(env)):
        seg = env[k - per:k]
        m = sum(seg) / per
        i_ = sum((s - m) * math.cos(w * j) for j, s in enumerate(seg))
        q_ = sum((s - m) * math.sin(w * j) for j, s in enumerate(seg))
        amp[k] = 2 * math.hypot(i_, q_) / per
    peak = max(amp)
    if peak < 1e-4 * env[0]:
        return None, "tidak ada balasan (timeout)", None
    thr = 0.5 * peak
    k_s = next(k for k, a in enumerate(amp) if a > thr)
    t_seen = t0 + k_s * DT
    t_sof = t_seen - per * DT * 0.5                           # koreksi setengah jendela korelasi
    hb = int(round(64 * CYC / DT))
    k0 = int(round((t_sof - t0) / DT))
    halves = []
    for h in range(0, 2 * 200):
        a, b = k0 + h * hb + per, k0 + (h + 1) * hb      # lewati 1 jendela korelasi (ekor setengah bit sebelumnya)
        if b >= len(amp):
            break
        halves.append(1 if sum(amp[a:b]) / (b - a) > thr else 0)
        if len(halves) >= 4 and halves[-4:] == [0, 0, 0, 0]:
            break
    bits, st = orc.manchester_decode(halves)
    if st != "ok":
        return None, st, t_sof
    if check == "bcc":                                        # UID + BCC, tanpa CRC
        data, st2 = parity_bytes(bits)
        if data and len(data) == 5 and data[0] ^ data[1] ^ data[2] ^ data[3] != data[4]:
            st2 = "BCC salah"
        return data, st2, t_sof
    data, st2 = orc.check_frame(bits)
    return data, st2, t_sof


# ---------------- satu pertukaran dan percakapan lengkap ----------------
def exchange(name, bits, rx_kw, rx_invert=False, en_inverted=False, reset_frac=None, tx_pol=False,
             tx_noise=0.0, fdt_comp=0):
    """fdt_comp: RTL memulai TX lebih awal sebanyak fdt_comp siklus untuk mengompensasi delay analog."""
    pauses, falls, rises, _ = rx.simulate(bits=bits, **rx_kw)
    a = rx.analyse(pauses, falls, rises)
    rbits, syms, st, last_rise = rtl_rx(falls, rises, invert=rx_invert)
    bad = first_bad_symbol(syms, bits)
    res = dict(frame=name, analog_missed=a["missed"], analog_false=a["false_edges"],
               rx_status=st, first_bad_symbol=bad, rx_ok=False, response=None, tx_status="-",
               fdt_nom_us=None, fdt_meas_us=None, fdt_err_ns=None, delays={})
    if st != "ok":
        return res
    data, fst = orc.check_frame(rbits)
    res["rx_ok"] = fst in ("ok", "short frame")
    resp = firmware(data) if res["rx_ok"] else None
    res["response"] = resp
    if resp is None:
        res["tx_status"] = "firmware tidak menjawab"
        return res
    true_end = pauses[-1][1]
    fdt = FDT_BIT1 if bits[-1] == 1 else FDT_BIT0
    t_rtl = last_rise + RTL_SYNC
    t_start = t_rtl + fdt - fdt_comp * CYC
    reset_at = None
    if reset_frac is not None:
        reset_at = t_start + reset_frac * len(orc.frame_bits(resp)) * T_BIT
    gates, _ = tx_gate(resp, t_start, reset_at, en_inverted, tx_pol)
    t0 = true_end
    t1 = t_start + (len(orc.frame_bits(resp)) + 3) * T_BIT
    env, i_off, i_on = antenna_current(gates, t0, t1)
    got, tst, t_sof = reader_demod(env, t0, noise=tx_noise, check="bcc" if name == "ANTICOLL" else "crc")
    res["tx_status"] = tst
    res["tx_ok"] = got == resp and tst == "ok"
    res["fdt_nom_us"] = round(fdt * 1e6, 3)
    if gates:
        t_ant = gates[0][0] + (15 / (math.pi * FC)) * math.log(2)
        res["fdt_meas_us"] = round((t_ant - true_end) * 1e6, 3)
        res["fdt_err_ns"] = round((t_ant - true_end - fdt) * 1e9, 1)
        res["delays"] = dict(rx_analog_ns=round((last_rise - true_end) * 1e9, 1),
                             rtl_sync_ns=round(RTL_SYNC * 1e9, 1), gate_ns=round(T_GATE * 1e9, 1),
                             antenna_50pct_ns=round(15 / (math.pi * FC) * math.log(2) * 1e9, 1))
    return res


def handshake(rx_kw=None, **kw):
    rx_kw = rx_kw or {}
    out = [exchange(n, b, rx_kw, **kw) for n, b in frames()]
    ok = all(r["rx_ok"] and r.get("tx_ok") for r in out)
    return ok, out
