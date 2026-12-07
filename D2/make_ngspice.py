"""Bangun netlist ngspice D2 untuk A2 dan A3 (A1 sudah ada: a1_antenna_d2.cir).

Jalankan sekali: python make_ngspice.py  -> a2_rx_chain.cir, a2_rx_select.cir, a3_load_mod.cir
Spesifikasi D1/D2 tidak diubah (lihat header tiap netlist).
"""
from d1_models import FC, T_BIT, T_PAUSE_NOM, miller_encode, pause_starts, bits_lsb

T_LEAD = 10e-6
SELECT = [0x93, 0x70, 0x04, 0xA2, 0xB3, 0xC4, 0xD1, 0x2F, 0x60]


def frame_bits(data):
    out = []
    for b in data:
        bits = bits_lsb(b)
        out += bits + [1 - (sum(bits) & 1)]
    return out


def pwl_env(bits, t_edge=10e-9):
    pts = [(0.0, 1.0)]
    for s in pause_starts(miller_encode(bits)):
        a, b = T_LEAD + s, T_LEAD + s + T_PAUSE_NOM
        pts += [(a, 1.0), (a + t_edge, 0.0), (b, 0.0), (b + t_edge, 1.0)]
    t_end = T_LEAD + len(miller_encode(bits)) * T_BIT + 5e-6
    pts.append((t_end, 1.0))
    lines, cur = [], "Venv env 0 PWL("
    for t, v in pts:
        item = "%.4e %g " % (t, v)
        if len(cur) + len(item) > 90:
            lines.append(cur); cur = "+ "
        cur += item
    lines.append(cur.rstrip() + ")")
    return "\n".join(lines), t_end


ANT = """* --- antena (A1-D2, tidak diubah): Rs 4.26, L 2u, Ctot 68.9p, beban total 4.09k ---
Bind in 0 V = {Vpk}*v(env)*sin(2*3.14159265*13.56e6*time + {ph})
Rcoil in n1 4.26
Lcoil n1 ant 2u
Ctune ant 0 60.9p
Cpar  ant 0 8p
* Beban total 4.09k = resistor peredam 5.62k || beban AC detektor (sekitar 15k, = Rdet/2)
Rdamp ant 0 5.62k
* --- clamp +-3.3 V (A1-D2) ---
Dcp ant vcp DCL
Vcp vcp 0 DC 2.5
Dcn vcn ant DCL
Vcn vcn 0 DC -2.5
.model DCL D(IS=2.5n N=1.8 RS=0.6 CJO=0)
"""

RX = """* --- noise (opsional) di depan detektor ---
Vnz ant antn DC 0 TRNOISE({nz} 5n 0 0)
* --- detektor: dioda (generik, mewakili BAS216) + RC 0.3 us (A2-D1) ---
Ddet antn det DDET
Cdet det 0 10p
Rdet det 0 30k
.model DDET D(IS=5n N=1.9 RS=1 CJO=0)
* --- buffer op-amp (mewakili OPA4354) + filter 10k/10p = 100 ns (OpenPICC R16/C6) ---
Ebuf buf 0 det 0 1
Rf buf filt 10k
Cf filt 0 10p
* --- comparator dengan hysteresis (mewakili LM211 + pull-up 3.3 V) ---
* out = rx_pause_n: 3.3 V = carrier ada, 0 V = pause
Bcmp out 0 V = 1.65 + 1.65*tanh((v(filt) - {vth} + {hy}*(v(fb)/3.3 - 0.5))/0.002)
Rfb out fb 100
Cfb fb 0 10p
"""


def rx_block(cid, kth, vpk, nz, ph, t_end):
    return """
echo "=== {cid}: k={kth} Vpk={vpk} noise={nz} fase={ph} ==="
alterparam Vpk={vpk}
alterparam nz={nz}
alterparam ph={ph}
reset
tran 5n 9.5u 0 5n
meas tran vst_{cid} AVG v(filt) from=8u to=9.5u
let vthv = {kth}*vst_{cid}
let hyv = 0.05*vst_{cid}
alterparam vth = $&vthv
alterparam hy = $&hyv
reset
tran 5n {tend}u 0 5n
wrdata a2_{cid}.txt v(out) v(filt)
""".format(cid=cid, kth=kth, vpk=vpk, nz=nz, ph=ph, tend="%.1f" % (t_end * 1e6))


RX_CASES = [  # sama dengan afe_rx_model.py
    ("rx00", 0.5, 2.5, 0, 0), ("rx01", 0.3, 2.5, 0, 0), ("rx02", 0.7, 2.5, 0, 0),
    ("rx03", 0.5, 2.5, 0.066, 0), ("rx04", 0.5, 2.5, 0.33, 0),
    ("rx05", 0.5, 2.5, 0, 1.5708), ("rx06", 0.5, 2.5, 0, 3.14159),
    ("rx07", 0.5, 0.2, 0, 0), ("rx08", 0.5, 12.7, 0, 0),
]

HEAD_RX = """* {name} - A2-D2 rantai RX di ngspice (MODEL, tanpa hardware)
* Jalankan: ngspice -b {name}   lalu: python d2_ngspice_check.py
* Spesifikasi: Q 15, clamp 3.3 V, pause 2.5 us, tau detektor 0.3 us, threshold relatif k x level stabil,
* hysteresis 5%, polaritas out: 3.3 V = carrier ada, 0 V = pause. Dioda/op-amp/comparator = model generik.
* Stimulus: {stim}. Frame mulai di t = 10 us.
.param Vpk=2.5 ph=0 nz=0 vth=1 hy=0.05
"""


def write_rx(fn, bits, stim, cases):
    env, t_end = pwl_env(bits)
    body = HEAD_RX.format(name=fn, stim=stim) + env + "\n" + ANT + RX
    body += "\n.control\nset wr_singlescale\nset wr_vecnames\noption numdgt=7\n"
    for c in cases:
        body += rx_block(*c, t_end=t_end)
    body += "quit\n.endc\n.end\n"
    open(fn, "w").write(body)
    print(fn, "(%d kasus, %.0f us)" % (len(cases), t_end * 1e6))


A3 = """* a3_load_mod.cir - A3-D2 saklar beban di ngspice (MODEL, tanpa hardware)
* Jalankan: ngspice -b a3_load_mod.cir   lalu: python d2_ngspice_check.py
* Antena A1-D2 (tidak diubah). Saklar: S-switch dua arah (mewakili pasangan FET), Ron 5 ohm.
* Rmod: LOAD1 2k, LOAD2 1k (ASUMSI). Gerbang: AND(LOADx, TX_EN) (referensi OpenPICC SN74LVC2G08).
* Linimasa: 0-10us konfigurasi FPGA (pin tri-state -> pull-down 0 V); 10-20 reset; 20-30 idle;
* 30-50 LOAD1; 50-70 LOAD2; 70-90 LOAD1+2; 90-130 subcarrier 847.5 kHz di LOAD1+2.
.param Vpk=0.1 ph=0 inv=0 useand=1 rbd=1e9
Venv env 0 DC 1
""" + ANT + """Rdet_eq ant 0 15k
* --- sinyal digital dari RTL (setelah konfigurasi) ---
Bcfg cfg 0 V = 3.3*u(time-10u)
Ben_rtl en_rtl 0 V = 3.3*u(time-30u)
Bl1 l1 0 V = 3.3*(u(time-30u)*u(50u-time) + u(time-70u)*u(90u-time) + u(time-90u)*u(sin(2*3.14159265*847.5e3*(time-90u))))
Bl2 l2 0 V = 3.3*(u(time-50u)*u(90u-time) + u(time-90u)*u(sin(2*3.14159265*847.5e3*(time-90u))))
* pin EN: saat konfigurasi = pull-down (0 V); sesudahnya = keluaran RTL (bisa dibalik oleh fault)
Ben_pin en 0 V = u(v(cfg)-1.65)*(v(en_rtl)*(1-{inv}) + (3.3-v(en_rtl))*{inv})
Bl1_pin l1p 0 V = u(v(cfg)-1.65)*v(l1)
Bl2_pin l2p 0 V = u(v(cfg)-1.65)*v(l2)
* gerbang: AND (useand=1) atau EN langsung ke FET (useand=0)
Bg1 g1 0 V = {useand}*3.3*u(v(l1p)-1.65)*u(v(en)-1.65) + (1-{useand})*v(en)
Bg2 g2 0 V = {useand}*3.3*u(v(l2p)-1.65)*u(v(en)-1.65) + (1-{useand})*v(en)
* --- saklar beban ---
Rmod1 ant m1 2k
S1 m1 0 g1 0 SWMOD
Rmod2 ant m2 1k
S2 m2 0 g2 0 SWMOD
.model SWMOD SW(VT=1.65 VH=0.2 RON=5 ROFF=1e9)
* body diode FET tunggal (aktif kalau rbd kecil): anoda GND, katoda m1/m2
Dbd1 0 bd1 DCL
Rbd1 bd1 m1 {rbd}
Dbd2 0 bd2 DCL
Rbd2 bd2 m2 {rbd}

.control
set wr_singlescale
set wr_vecnames
option numdgt=7
""" + "".join("""
echo "=== {cid}: {desc} ==="
alterparam Vpk={vpk}
alterparam inv={inv}
alterparam useand={ua}
alterparam rbd={rbd}
reset
tran 5n 130u 0 5n
meas tran g1_reset_{cid} MAX v(g1) from=0 to=30u
meas tran g2_reset_{cid} MAX v(g2) from=0 to=30u
meas tran ipp_off_{cid} PP i(Bind) from=25u to=30u
meas tran ipp_load1_{cid} PP i(Bind) from=45u to=50u
meas tran ipp_load2_{cid} PP i(Bind) from=65u to=70u
meas tran ipp_both_{cid} PP i(Bind) from=85u to=90u
wrdata a3_{cid}.txt i(Bind) v(g1) v(g2) v(ant)
""".format(cid=c[0], desc=c[1], vpk=c[2], inv=c[3], ua=c[4], rbd=c[5]) for c in [
    ("tx00", "normal, medan lemah", 0.1, 0, 1, "1e9"),
    ("tx01", "normal, medan kuat (clamp aktif)", 12.7, 0, 1, "1e9"),
    ("tx02", "FAULT EN dibalik, dengan AND", 0.1, 1, 1, "1e9"),
    ("tx03", "FAULT EN dibalik, tanpa AND", 0.1, 1, 0, "1e9"),
    ("tx04", "varian FET tunggal (body diode)", 0.1, 0, 1, "0.1"),
]) + """quit
.endc
.end
"""


def main():
    write_rx("a2_rx_chain.cir", bits_lsb(0x26, 7), "REQA 0x26 (W01)", RX_CASES)
    write_rx("a2_rx_select.cir", frame_bits(SELECT), "SELECT 93 70 04 A2 B3 C4 D1 2F 60 (golden)",
             [("sel00", 0.5, 2.5, 0, 0)])
    open("a3_load_mod.cir", "w").write(A3)
    print("a3_load_mod.cir (5 kasus)")


if __name__ == "__main__":
    main()
