"""Plot W01 (REQA) - amplop dan keluaran comparator (MODEL). Jalankan: python3 plot_w01.py"""
import math
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from d1_models import miller_encode, pause_starts, bits_lsb, tau_antenna, T_PAUSE_NOM, T_BIT

seq = miller_encode(bits_lsb(0x26, 7))
starts = pause_starts(seq)
tau = tau_antenna(30) + 0.3e-6
dt = 10e-9
n = int(len(seq) * T_BIT / dt)
t = [i * dt for i in range(n)]
carrier_on = [not any(s <= ti < s + T_PAUSE_NOM for s in starts) for ti in t]
env, v = [], 1.0
for on in carrier_on:
    v += ((1.0 if on else 0.0) - v) * dt / tau
    env.append(v)

fig, ax = plt.subplots(3, 1, figsize=(10, 6), sharex=True)
us = [x * 1e6 for x in t]
ax[0].plot(us, [1 if c else 0 for c in carrier_on], color="#185FA5")
ax[0].set_ylabel("carrier\n(ON=1)")
ax[0].set_title("W01 REQA 0x26: urutan " + "".join(seq) + "  (MODEL, Q=30, pause 2.5 us)")
for k in range(len(seq)):
    ax[0].text((k + 0.5) * T_BIT * 1e6, 1.12, seq[k], ha="center", fontsize=9)
ax[0].set_ylim(-0.1, 1.3)
ax[1].plot(us, env, color="#0F6E56")
for vth, col in ((0.3, "#BA7517"), (0.5, "#A32D2D"), (0.7, "#534AB7")):
    ax[1].axhline(vth, color=col, ls="--", lw=1, label="Vth=%.1f" % vth)
ax[1].set_ylabel("amplop")
ax[1].legend(loc="lower right", fontsize=8)
for off, (vth, col) in enumerate(((0.3, "#BA7517"), (0.5, "#A32D2D"), (0.7, "#534AB7"))):
    ax[2].plot(us, [(1 if e > vth else 0) + off * 1.5 for e in env], color=col, label="Vth=%.1f" % vth)
ax[2].set_ylabel("rx_pause_n\n(digeser vertikal)")
ax[2].set_xlabel("waktu (us)")
ax[2].legend(loc="upper right", fontsize=8)
for a in ax:
    for k in range(len(seq) + 1):
        a.axvline(k * T_BIT * 1e6, color="#B4B2A9", lw=0.5)
plt.tight_layout()
plt.savefig("a2_w01_waveform.png", dpi=130)
print("a2_w01_waveform.png tersimpan")
