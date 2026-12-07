"""A4-D2 - harness pembanding RF yang memeriksa dirinya sendiri (self-checking oracle).

Evidence tier: MODEL. Jalankan: python rf_oracle.py   (exit code 0 = semua tes sesuai harapan)
Isi:
  1. CRC-A independen, dicek terhadap golden/reference_vectors.json (disalin di bawah).
  2. Decoder Modified Miller independen (dari waktu edge turun rx_pause_n).
  3. Decoder Manchester independen (dari pola modulasi per setengah bit).
  4. Tes dengan cacat model yang disengaja (harus TERTANGKAP).
  5. Pengecek metadata (kalibrasi kedaluwarsa, timestamp tidak cocok).
  6. Worksheet tuning antena -> antenna_tuning_worksheet.csv
Decoder di sini ditulis terpisah dari encoder d1_models.py; encoder hanya dipakai untuk membuat stimulus.
"""
import csv
import datetime as dt
import math
import sys

from d1_models import FC, T_BIT, miller_encode, pause_starts, bits_lsb, manchester_seq
import afe_rx_model as rx

GOLDEN_CRC = [("93 70 04 A2 B3 C4 D1", "2F 60"), ("50 00", "57 CD"), ("30 04", "26 EE")]  # reference_vectors.json
SELECT = [0x93, 0x70, 0x04, 0xA2, 0xB3, 0xC4, 0xD1, 0x2F, 0x60]


# ---------- 1. CRC-A ----------
def crc_a(data):
    crc = 0x6363
    for b in data:
        b ^= crc & 0xFF
        b = (b ^ (b << 4)) & 0xFF
        crc = ((crc >> 8) ^ (b << 8) ^ (b << 3) ^ (b >> 4)) & 0xFFFF
    return [crc & 0xFF, crc >> 8]


def frame_bits(data):
    """Byte -> bit LSB dulu + paritas ganjil per byte."""
    out = []
    for b in data:
        bits = bits_lsb(b)
        out += bits + [1 - (sum(bits) & 1)]
    return out


# ---------- 2. Decoder Miller ----------
def miller_symbols(fall_times, n_max=200):
    """Waktu edge turun -> simbol X/Y/Z. Edge pertama = SOF (Z) dan jadi acuan grid."""
    t0 = fall_times[0]
    rel = [t - t0 for t in fall_times]
    syms = []
    for i in range(n_max):
        lo, hi = i * T_BIT - T_BIT / 4, (i + 1) * T_BIT - T_BIT / 4
        hit = [r - i * T_BIT for r in rel if lo <= r < hi]
        if len(hit) > 1:
            syms.append("?")
        elif not hit:
            syms.append("Y")
        else:
            syms.append("Z" if abs(hit[0]) < T_BIT / 4 else "X")
        if i > len(rel) + 2 and all(s == "Y" for s in syms[-2:]):
            break
    return syms


def miller_decode(syms):
    if not syms or syms[0] != "Z":
        return None, "SOF bukan Z"
    bits, prev = [], "start"
    for s in syms[1:]:
        if s == "?":
            return bits, "dua pause dalam satu bit"
        if s == "X":
            bits.append(1); prev = "1"
        elif s == "Z":
            if prev == "1":
                return bits, "Z sesudah 1 (tidak sah)"
            bits.append(0); prev = "0"
        else:  # Y
            if prev == "1":
                bits.append(0); prev = "0"
            elif prev == "0":
                return bits[:-1], "ok"          # 0 lalu Y = EOF; 0 terakhir milik EOF
            else:
                return bits, "Y sesudah SOF (tidak sah)"
    return bits, "EOF tidak ditemukan"


def check_frame(bits):
    """Return (bytes, status). 7 bit = short frame; kelipatan 9 = frame standar + paritas."""
    if len(bits) == 7:
        return [sum(b << i for i, b in enumerate(bits))], "short frame"
    if len(bits) % 9:
        return None, "panjang %d bit tidak sah" % len(bits)
    data = []
    for k in range(0, len(bits), 9):
        byte = bits[k:k + 8]
        if (sum(byte) + bits[k + 8]) % 2 != 1:
            return None, "paritas salah di byte %d" % (k // 9)
        data.append(sum(b << i for i, b in enumerate(byte)))
    if len(data) >= 3 and crc_a(data[:-2]) != data[-2:]:
        return data, "CRC salah"
    return data, "ok"


# ---------- 3. Decoder Manchester ----------
def manchester_halves(bits):
    """Stimulus: pola modulasi per setengah bit (1 = subcarrier ON)."""
    m = {"D": (1, 0), "E": (0, 1), "F": (0, 0)}
    out = []
    for s in manchester_seq(bits):
        out += m[s]
    return out


def manchester_decode(halves):
    pairs = [tuple(halves[i:i + 2]) for i in range(0, len(halves) - 1, 2)]
    if not pairs or pairs[0] != (1, 0):
        return None, "SOF bukan D"
    bits = []
    for p in pairs[1:]:
        if p == (1, 0):
            bits.append(1)
        elif p == (0, 1):
            bits.append(0)
        elif p == (0, 0):
            return bits, "ok"
        else:
            return bits, "simbol tidak sah %s" % (p,)
    return bits, "EOF tidak ditemukan"


# ---------- 5. Metadata ----------
def check_metadata(records, test_date, max_skew_s=1.0):
    problems = []
    for r in records:
        for f in ("test_id", "tool", "tool_version", "timestamp", "clock_source", "cal_due"):
            if not r.get(f):
                problems.append("%s: field %s kosong" % (r.get("test_id"), f))
        if r.get("cal_due") not in (None, "", "n/a") and r["cal_due"] < test_date:
            problems.append("%s: kalibrasi %s kedaluwarsa" % (r["test_id"], r["tool"]))
    by_id = {}
    for r in records:
        by_id.setdefault(r["test_id"], []).append(r)
    for tid, rs in by_id.items():
        if len(rs) < 2:
            continue
        ts = [dt.datetime.fromisoformat(r["timestamp"]) for r in rs]
        skew = (max(ts) - min(ts)).total_seconds()
        if skew > max_skew_s:
            problems.append("%s: selisih timestamp %.1f s > %.1f s" % (tid, skew, max_skew_s))
        if len({r["clock_source"] for r in rs}) > 1:
            problems.append("%s: sumber jam berbeda" % tid)
    return problems


# ---------- 6. Worksheet tuning ----------
def tuning_worksheet(fn="antenna_tuning_worksheet.csv"):
    w0 = 2 * math.pi * FC
    with open(fn, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["L_uH", "Cpar_pF", "Ctotal_pF", "Ctune_pF", "dalam_trimmer_4.5-70pF", "status"])
        for l_uh in (1.5, 2.0, 2.5, 3.0):
            for cpar in (5, 8, 12):
                ctot = 1 / (w0 * w0 * l_uh * 1e-6) * 1e12
                ct = ctot - cpar
                w.writerow([l_uh, cpar, round(ctot, 1), round(ct, 1), "ya" if 4.5 <= ct <= 70 else "TIDAK",
                            "spesifikasi D1" if (l_uh, cpar) == (2.0, 8) else "variasi"])
    return fn


# ---------- runner ----------
def rx_edges(bits, **kw):
    _, falls, _, _ = rx.simulate(bits=bits, **kw)
    return falls


def main():
    results = []

    def record(tid, desc, expect, got, detail):
        ok = expect == got
        results.append((tid, desc, expect, got, ok, detail))

    # CRC golden
    for i, (inp, crc) in enumerate(GOLDEN_CRC):
        data = [int(x, 16) for x in inp.split()]
        got = " ".join("%02X" % b for b in crc_a(data))
        record("OR-%02d" % (i + 1), "CRC-A golden %s" % inp, "PASS", "PASS" if got == crc else "FAIL", "CRC %s" % got)

    # RX path, lewat model A2
    sel_bits = frame_bits(SELECT)
    cases = [
        ("OR-04", "REQA lewat model RX (baseline)", bits_lsb(0x26, 7), {}, "PASS"),
        ("OR-05", "SELECT+CRC lewat model RX", sel_bits, {}, "PASS"),
        ("OR-06", "SELECT, threshold 0.3", sel_bits, {"k_th": 0.3}, "PASS"),
        ("OR-07", "SELECT, noise 10%", sel_bits, {"noise": 0.10}, "PASS"),
    ]
    for tid, desc, bits, kw, expect in cases:
        data, st = check_frame(miller_decode(miller_symbols(rx_edges(bits, **kw)))[0])
        good = st in ("ok", "short frame") and (data == SELECT or data == [0x26])
        record(tid, desc, expect, "PASS" if good else "FAIL", "%s %s" % (st, data))

    # Cacat yang disengaja: oracle HARUS menolak
    bad = list(sel_bits); bad[20] ^= 1
    data, st = check_frame(miller_decode(miller_symbols(rx_edges(bad)))[0])
    record("OR-08", "CACAT: 1 bit dibalik", "DETECTED", "DETECTED" if st != "ok" else "MISSED", st)

    falls = rx_edges(sel_bits)
    del falls[5]
    bits, st1 = miller_decode(miller_symbols(falls))
    data, st2 = check_frame(bits) if st1 == "ok" else (None, st1)
    record("OR-09", "CACAT: satu pause hilang", "DETECTED", "DETECTED" if st2 != "ok" else "MISSED", st2)

    # TX path: Manchester
    atqa = frame_bits([0x04, 0x00])
    bits, st = manchester_decode(manchester_halves(atqa))
    data, st2 = check_frame(bits)
    record("OR-10", "ATQA 04 00 Manchester", "PASS", "PASS" if data == [0x04, 0x00] and st2 == "ok" else "FAIL", st2)

    inv = [1 - h for h in manchester_halves(atqa)]
    inv[0:2] = [1, 0]                                   # SOF tetap, data terbalik (polaritas salah)
    bits, st = manchester_decode(inv)
    data, st2 = check_frame(bits) if st == "ok" else (None, st)
    record("OR-11", "CACAT: polaritas TX terbalik", "DETECTED", "DETECTED" if st2 != "ok" else "MISSED", st2)

    # Metadata
    today = "2026-12-04"
    good_meta = [dict(test_id="RF-08", tool="d2/afe_rx_model.py", tool_version="0.1", cal_due="n/a",
                      timestamp="2026-12-04T13:40:00", clock_source="PC"),
                 dict(test_id="RF-08", tool="rf_oracle.py", tool_version="0.1", cal_due="n/a",
                      timestamp="2026-12-04T13:40:00.4", clock_source="PC")]
    p = check_metadata(good_meta, today)
    record("OR-12", "metadata bersih", "PASS", "PASS" if not p else "FAIL", "; ".join(p) or "ok")
    bad_cal = good_meta + [dict(test_id="RF-09", tool="osiloskop (contoh)", tool_version="fw1", cal_due="2026-06-30",
                                timestamp="2026-12-04T13:41:00", clock_source="PC")]
    p = check_metadata(bad_cal, today)
    record("OR-13", "CACAT: kalibrasi kedaluwarsa", "DETECTED", "DETECTED" if p else "MISSED", "; ".join(p))
    bad_ts = [dict(good_meta[0]), dict(good_meta[1], timestamp="2026-12-04T13:40:05", clock_source="ILA")]
    p = check_metadata(bad_ts, today)
    record("OR-14", "CACAT: timestamp/jam tidak cocok", "DETECTED", "DETECTED" if p else "MISSED", "; ".join(p))

    ws = tuning_worksheet()

    print("%-6s %-36s %-9s %-9s %s" % ("ID", "tes", "harapan", "hasil", "detail"))
    for tid, desc, expect, got, ok, detail in results:
        print("%-6s %-36s %-9s %-9s %s%s" % (tid, desc, expect, got, detail[:70], "" if ok else "   <-- TIDAK SESUAI"))
    with open("rf_oracle_results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["test_id", "deskripsi", "harapan", "hasil", "sesuai", "detail", "tier"])
        for r in results:
            w.writerow(list(r) + ["MODEL"])
    n_ok = sum(r[4] for r in results)
    print("\n%d/%d tes sesuai harapan. Worksheet: %s. Hasil: rf_oracle_results.csv" % (n_ok, len(results), ws))
    sys.exit(0 if n_ok == len(results) else 1)


if __name__ == "__main__":
    main()
