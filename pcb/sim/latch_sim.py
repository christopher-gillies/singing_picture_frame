"""SPICE simulation of the version 2 PCB's soft-power latch.

Usage:  python3 pcb/sim/latch_sim.py           the four cases below
        python3 pcb/sim/latch_sim.py --kicad   the KiCad simulation schematic
Uses ngspice's shared library (libngspice, installed with KiCad); no other
install needed. Prints a pass/fail table and writes latch_sim.csv (a trace of the first case).

--kicad exports pcb/sim/latch_sim.kicad_sch as a SPICE netlist with
kicad-cli and runs the same checks on it (the fresh-battery case), to show
the schematic you simulate in KiCad behaves like this script's circuit.
Both use the models in latch_models.lib.

The circuit matches pcb/generate_pcb.py: Q1 AO3401A (P-MOSFET), Q2 MMBT3904,
R2 100k, R3 10k, R4 100k, D1/D2 1N4148W, C1 470 uF. The Nano and DFPlayer
are modelled as a load on the switched rail; the Nano's A0 (hold) pin is a
"firmware" command that only drives once the rail is up, and D3 has the
Nano's internal pull-up.

Timeline (seconds):
  0.0-0.2  off
  0.2      button pressed           (held for `press` seconds)
  +0.08    Nano has booted: A0 high (hold)
  1.20     second press while playing, 0.1 s  (Nano should see D3 LOW)
  2.00     song ends: A0 low        (everything should switch off)
  2.5-3.0  off again
"""
import ctypes
import ctypes.util
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))

MODELS = f"""
.include {os.path.join(HERE, "latch_models.lib")}
.model SWMOD SW (VT=0.5 VH=0.1 RON=0.1 ROFF=1e9)
"""


def netlist(vbat, press, load_ohms):
    t_on = 0.2
    t_hold = t_on + 0.08          # Nano boot time before setup() runs
    return f"""latch
{MODELS}
* Battery: 3 x AA with internal resistance, through the holder's switch
VBAT bat_raw 0 DC {vbat}
RBAT bat_raw bat 0.3

* Q1 AO3401A (with its body diode): drain=vsw, gate=ctrl, source=bat
XQ1 vsw ctrl bat AO3401A_SIM
R2 bat ctrl 100k

* Q2 MMBT3904 holds the gate low when A0 is high
Q2 ctrl q2b 0 Q2N3904
R3 a0 q2b 10k
R4 q2b 0 100k

* Button (SW1 / BUTTON header): BTN node to ground
SW1 btn 0 btn_cmd 0 SWMOD
VBTN btn_cmd 0 PWL(0 0 {t_on} 0 {t_on + 0.001} 1 {t_on + press} 1 {t_on + press + 0.001} 0
+ 1.2 0 1.201 1 1.3 1 1.301 0)
D1 ctrl btn D1N4148
D2 d3 btn D1N4148

* Switched rail: C1, plus the Nano and DFPlayer as a load
C1 vsw 0 470u
RLOAD vsw 0 {load_ohms}

* Nano D3: internal pull-up (about 35k) to its supply, protection diodes
RPU vsw d3 35k
DCL1 d3 vsw DCLAMP
DCL2 0 d3 DCLAMP

* Nano A0 "firmware": HIGH from boot until the song ends, but only driven
* while the Nano is powered (rail above 2.7 V); 25 ohm pin resistance.
VCMD hold_cmd 0 PWL(0 0 {t_hold} 0 {t_hold + 0.001} 1 2.0 1 2.001 0)
BA0 a0_drv 0 V = (V(hold_cmd) > 0.5 && V(vsw) > 2.7) ? V(vsw) : 0
RA0 a0_drv a0 25
DCL3 a0 vsw DCLAMP

.tran 0.5m 3.0 0 1m
.end
"""


# ---- tiny libngspice driver -----------------------------------------------
lib = ctypes.CDLL(ctypes.util.find_library("ngspice") or "libngspice.so.0")
CB = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
_quiet = CB(lambda *a: 0)
lib.ngSpice_Init(_quiet, _quiet, None, None, None, None, None)
lib.ngSpice_Command.argtypes = [ctypes.c_char_p]


def simulate(text, out, vsource="vbat"):
    lines = text.strip().splitlines()
    arr = (ctypes.c_char_p * (len(lines) + 1))(*[l.encode() for l in lines], None)
    lib.ngSpice_Command(b"remcirc")
    lib.ngSpice_Circ(arr)
    lib.ngSpice_Command(b"run")
    lib.ngSpice_Command(
        f"wrdata {out} v(vsw) v(ctrl) v(d3) v(a0) i({vsource})".encode())
    rows = []
    with open(out + ".data" if os.path.exists(out + ".data") else out) as f:
        for line in f:
            v = [float(x) for x in line.split()]
            # wrdata writes "t value" pairs per vector
            rows.append({"t": v[0], "vsw": v[1], "ctrl": v[3], "d3": v[5],
                         "a0": v[7], "ibat": -v[9]})
    return rows


def at(rows, t):
    return min(rows, key=lambda r: abs(r["t"] - t))


def check(name, rows, vbat, press):
    expect_latch = press > 0.1
    tp = 0.2 + press / 2  # middle of the first press
    vbat_on = at(rows, 1.0)
    res = []
    res.append(("off current before press", at(rows, 0.15)["ibat"] < 1e-6,
                f"{at(rows, 0.15)['ibat'] * 1e6:.3f} uA"))
    r = at(rows, tp)
    res.append(("rail up while button held", r["vsw"] > 3.0, f"{r['vsw']:.2f} V"))
    res.append(("D3 reads LOW while pressed", r["d3"] < 0.3 * r["vsw"], f"{r['d3']:.2f} V"))
    if expect_latch:
        res.append(("stays on after release", vbat_on["vsw"] > 3.0,
                    f"{vbat_on['vsw']:.2f} V"))
        res.append(("D3 reads HIGH when released", vbat_on["d3"] > 0.6 * vbat_on["vsw"],
                    f"{vbat_on['d3']:.2f} V"))
        r = at(rows, 1.25)
        res.append(("2nd press: D3 LOW, still on", r["d3"] < 0.3 * r["vsw"] and r["vsw"] > 3.0,
                    f"D3 {r['d3']:.2f} V, rail {r['vsw']:.2f} V"))
        drop = vbat - 0.3 * vbat_on["ibat"] - vbat_on["vsw"]
        res.append(("Q1 voltage drop when on", drop < 0.1, f"{1000 * drop:.0f} mV"))
    else:
        res.append(("switches off after short tap", vbat_on["vsw"] < 0.5,
                    f"{vbat_on['vsw']:.2f} V"))
    res.append(("switches off after song ends", at(rows, 2.4)["vsw"] < 0.5,
                f"{at(rows, 2.4)['vsw']:.2f} V"))
    res.append(("off current at the end", at(rows, 2.95)["ibat"] < 1e-6,
                f"{at(rows, 2.95)['ibat'] * 1e6:.3f} uA"))
    print(f"\n{name}")
    ok = True
    for label, passed, value in res:
        ok &= passed
        print(f"  {'PASS' if passed else 'FAIL'}  {label:<32} {value}")
    return ok


CASES = [
    # name, battery V, button hold time, load (ohms; 4.4 V / 40 mA idle about 110)
    ("Fresh batteries (4.8 V), 0.3 s press, 40 mA load", 4.8, 0.3, 110),
    ("Tired batteries (3.6 V), 0.3 s press, 40 mA load", 3.6, 0.3, 90),
    ("Fresh batteries, loud playback (250 mA load)", 4.8, 0.3, 18),
    ("Too-short tap (30 ms): should not latch", 4.8, 0.03, 110),
]

def run_kicad():
    """Simulate the KiCad schematic, as KiCad's simulator would."""
    import subprocess
    with tempfile.TemporaryDirectory() as tmp:
        cir = os.path.join(tmp, "latch.cir")
        subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "spice",
                        "-o", cir, os.path.join(HERE, "latch_sim.kicad_sch")],
                       check=True, stdout=subprocess.DEVNULL)
        with open(cir) as f:
            text = f.read()
        rows = simulate(text, os.path.join(tmp, "kicad.txt"), vsource="v1")
    name, vbat, press, _load = CASES[0]
    ok = check("KiCad schematic (latch_sim.kicad_sch): " + name, rows, vbat, press)
    print("\nALL PASS" if ok else "\nSOME CHECKS FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    if "--kicad" in sys.argv:
        run_kicad()
    all_ok = True
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        for i, (name, vbat, press, load) in enumerate(CASES):
            rows = simulate(netlist(vbat, press, load), os.path.join(tmp, f"case{i}.txt"))
            results[name] = rows
            all_ok &= check(name, rows, vbat, press)

    # Trace of the first case, for plotting in a spreadsheet if wanted
    with open(os.path.join(HERE, "latch_sim.csv"), "w") as f:
        f.write("time_s,switched_V,ctrl_V,d3_V,a0_V,battery_mA\n")
        for r in results[CASES[0][0]][::10]:
            f.write(f"{r['t']:.4f},{r['vsw']:.3f},{r['ctrl']:.3f},{r['d3']:.3f},"
                    f"{r['a0']:.3f},{r['ibat'] * 1000:.3f}\n")

    print("\nALL PASS" if all_ok else "\nSOME CHECKS FAILED")
    sys.exit(0 if all_ok else 1)
