"""Bangun netlist ngspice D3 (percakapan ujung ke ujung, bagian analog di ngspice).

  d3_rx_link.cir : reader mengirim REQA, ANTICOLL, SELECT berurutan -> antena -> clamp -> detektor -> comparator
  d3_tx_link.cir : balasan kartu (ATQA, UID+BCC, SAK+CRC) dari RTL TX pengganti -> gate -> saklar 1 kohm -> antena
Jalankan: python make_ngspice_d3.py ; ngspice -b d3_rx_link.cir ; ngspice -b d3_tx_link.cir ; python d3_ngspice_check.py
"""
from d1_models import T_BIT, T_PAUSE_NOM, miller_encode, pause_starts
import make_ngspice as mk
import d3_link as d

GAP = 150e-6
T0 = 10e-6


def reader_schedule():
    """Waktu mulai tiap frame reader dan daftar pause absolut."""
    t, out = T0, []
    for name, bits in d.frames():
        seq = miller_encode(bits)
        ps = [(t + s, t + s + T_PAUSE_NOM) for s in pause_starts(seq)]
        out.append((name, bits, t, ps))
        t += len(seq) * T_BIT + GAP
    return out, t


def pwl(name, node, pts):
    lines, cur = [], "%s %s 0 PWL(" % (name, node)
    for t, v in pts:
        item = "%.5e %g " % (t, v)
        if len(cur) + len(item) > 90:
            lines.append(cur); cur = "+ "
        cur += item
    lines.append(cur.rstrip() + ")")
    return "\n".join(lines)


def rx_netlist():
    sched, t_end = reader_schedule()
    pts = [(0.0, 1.0)]
    for _, _, _, ps in sched:
        for a, b in ps:
            pts += [(a, 1.0), (a + 10e-9, 0.0), (b, 0.0), (b + 10e-9, 1.0)]
    pts.append((t_end, 1.0))
    head = """* d3_rx_link.cir - D3 RX: tiga frame reader berurutan lewat rantai analog A1/A2 (MODEL, tanpa hardware)
* Frame: REQA mulai {t0} us, lalu ANTICOLL dan SELECT, jeda {gap} us. Analisis: python d3_ngspice_check.py
.param Vpk=2.5 ph=0 nz=0 vth=1 hy=0.05
""".format(t0=T0 * 1e6, gap=GAP * 1e6)
    ctl = """
.control
set wr_singlescale
set wr_vecnames
option numdgt=7
tran 5n 9.5u 0 5n
meas tran vst AVG v(filt) from=8u to=9.5u
let vthv = 0.5*vst
let hyv = 0.05*vst
alterparam vth = $&vthv
alterparam hy = $&hyv
reset
tran 5n {tend}u 0 5n
wrdata d3_rx_out.txt v(out)
quit
.endc
.end
""".format(tend="%.1f" % (t_end * 1e6))
    open("d3_rx_link.cir", "w").write(head + pwl("Venv", "env", pts) + "\n" + mk.ANT + mk.RX + ctl)
    print("d3_rx_link.cir (%.0f us simulasi)" % (t_end * 1e6))


def tx_schedule():
    """Balasan kartu dijadwalkan berurutan; return [(nama, bytes, t_start)] dan t_end."""
    resp = [("ATQA", [0x04, 0x00]), ("UID+BCC", d.UID + [d.BCC]), ("SAK+CRC", [d.SAK] + d.orc.crc_a([d.SAK]))]
    t, out = T0, []
    for name, b in resp:
        out.append((name, b, t))
        t += (len(d.orc.frame_bits(b)) + 3) * T_BIT + 40e-6
    return out, t


def tx_netlist():
    sched, t_end = tx_schedule()
    pts = [(0.0, 0.0)]
    for _, b, t in sched:
        gates, _ = d.tx_gate(b, t)
        for on, off in gates:
            pts += [(on, 0.0), (on + 2e-9, 3.3), (off, 3.3), (off + 2e-9, 0.0)]
    pts.append((t_end, 0.0))
    head = """* d3_tx_link.cir - D3 TX: balasan kartu dari RTL TX pengganti -> saklar beban -> antena (MODEL, tanpa hardware)
* Saklar: LOAD2 1 kohm, S-switch dua arah Ron 5 ohm (lihat A3-D2). Dua run: medan lemah (0.1 V) dan kuat (12.7 V).
.param Vpk=0.1 ph=0
Venv env 0 DC 1
"""
    body = mk.ANT + """Rdet_eq ant 0 15k
Rmod ant m 1k
S1 m 0 g 0 SWMOD
.model SWMOD SW(VT=1.65 VH=0.2 RON=5 ROFF=1e9)
"""
    ctl = """
.control
set wr_singlescale
set wr_vecnames
option numdgt=7
alterparam Vpk=0.1
reset
tran 5n {tend}u 0 5n
wrdata d3_tx_weak.txt i(Bind) v(g)
alterparam Vpk=12.7
reset
tran 5n {tend}u 0 5n
wrdata d3_tx_strong.txt i(Bind) v(g)
quit
.endc
.end
""".format(tend="%.1f" % (t_end * 1e6))
    open("d3_tx_link.cir", "w").write(head + pwl("Vg", "g", pts) + "\n" + body + ctl)
    print("d3_tx_link.cir (%.0f us simulasi, %d titik PWL)" % (t_end * 1e6, len(pts)))


if __name__ == "__main__":
    rx_netlist()
    tx_netlist()
