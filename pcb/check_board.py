"""Check every pin of the PCB against the version 2 circuit.

Usage:  python3 pcb/check_board.py
Reads pcb/singing_frame.kicad_pcb and compares its nets with the circuit as
written below. The expected list is written independently of
generate_pcb.py, from the v2 schematic (docs/v2/soft-power-latch.pdf, with Q1
as the AO3401A) and the module pinouts. It also checks that each module's
pins sit where the module's pins really are.
"""
import os
import sys
from collections import defaultdict

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))

# Nano pins by name, from the USB end (Arduino's Nano pinout: TX1 opposite
# VIN, D12 opposite D13 at the USB end).
# References checked:
#   Arduino Nano datasheet A000005, section 6: rows 15.24 mm apart, 2.54 mm
#   pitch, board 43.2 x 18 mm.
#   DFRobot DFR0299 dimension drawing and datasheet figure 5.1 (MP3-TF-16P):
#   board 20.32 mm (800 mil), pitch 2.54 mm, rows 18.03 mm (710 mil) apart.
NANO_D_ROW = ["D12", "D11", "D10", "D9", "D8", "D7", "D6", "D5", "D4", "D3",
              "D2", "GND", "RST", "RX0", "TX1"]
NANO_A_ROW = ["D13", "3V3", "REF", "A0", "A1", "A2", "A3", "A4", "A5", "A6",
              "A7", "5V", "RST", "GND", "VIN"]
# DFPlayer Mini, from the notch end
DF_LEFT = ["VCC", "RX", "TX", "DAC_R", "DAC_L", "SPK2", "GND", "SPK1"]  # datasheet table 2.2
DF_RIGHT = ["BUSY", "USB-", "USB+", "ADKEY2", "ADKEY1", "IO2", "GND", "IO1"]

pin = {}
pin.update({f"Nano.{n}": ("J1", str(i + 1)) for i, n in enumerate(NANO_D_ROW) if n not in ("GND", "RST")})
pin.update({f"Nano.{n}": ("J2", str(i + 1)) for i, n in enumerate(NANO_A_ROW) if n not in ("GND", "RST")})
pin["Nano.GND1"], pin["Nano.GND2"] = ("J1", "12"), ("J2", "14")
pin.update({f"DF.{n}": ("J3", str(i + 1)) for i, n in enumerate(DF_LEFT) if n != "GND"})
pin.update({f"DF.{n}": ("J4", str(i + 1)) for i, n in enumerate(DF_RIGHT) if n != "GND"})
pin["DF.GND1"], pin["DF.GND2"] = ("J3", "7"), ("J4", "7")

# The circuit: each net and everything on it.
# SOT-23: AO3401A 1=G 2=S 3=D; MMBT3904 1=B 2=E 3=C. SOD-123: 1=cathode.
# CP_Elec: 1=+.  Terminal J6: 1=+, 2=-.  SW1: pins "1" and "2" (2 legs each).
# J5 (2.54 mm header) and J8 (JST PH socket) are the speaker, in parallel.
CIRCUIT = {
    "battery +":   ["J6.1", "Q1.2", "R2.1"],
    "control":     ["Q1.1", "R2.2", "Q2.3", "D1.2"],
    "switched +":  ["Q1.3", "C1.1", "Nano.5V", "DF.VCC"],
    "hold":        ["Nano.A0", "R3.1"],
    "Q2 base":     ["R3.2", "R4.2", "Q2.1"],
    "button":      ["D1.1", "D2.1", "SW1.1", "J7.1"],
    "D3":          ["Nano.D3", "D2.2"],
    "Nano TX":     ["Nano.D11", "R5.1"],
    "DF RX":       ["R5.2", "DF.RX"],
    "DF TX":       ["DF.TX", "Nano.D10"],
    "speaker 1":   ["DF.SPK1", "J5.2", "J8.2"],
    "speaker 2":   ["DF.SPK2", "J5.1", "J8.1"],
    "ground":      ["J6.2", "Q2.2", "R4.1", "C1.2", "SW1.2", "J7.2",
                    "Nano.GND1", "Nano.GND2", "DF.GND1", "DF.GND2"],
}


def resolve(name):
    """Turn a pin name used in the net list, or "REF.number", into (ref, pad number)."""
    if name in pin:
        return pin[name]
    ref, num = name.rsplit(".", 1)
    return ref, num


board = pcbnew.LoadBoard(os.path.join(HERE, "singing_frame.kicad_pcb"))
pad_net = {}
pad_pos = {}
for fp in board.GetFootprints():
    for p in fp.Pads():
        key = (fp.GetReference(), p.GetNumber())
        pad_net.setdefault(key, set()).add(p.GetNetname())
        pos = p.GetPosition()
        pad_pos.setdefault(key, (pcbnew.ToMM(pos.x), pcbnew.ToMM(pos.y)))

# A pin with nothing connected sits alone on a net KiCad names
# "unconnected-(...)": count that as no net.
pads_on = {}
for key, ns in pad_net.items():
    for n in ns:
        pads_on[n] = pads_on.get(n, 0) + 1
for key, ns in pad_net.items():
    pad_net[key] = {"" if n.startswith("unconnected-(") and pads_on[n] == 1 else n
                    for n in ns}

errors = []

# 1. Each circuit net is one board net, and no two circuit nets share one.
seen = {}
for cname, members in CIRCUIT.items():
    boardnets = set()
    for m in members:
        key = resolve(m)
        if key not in pad_net:
            errors.append(f"{cname}: {m} ({key[0]} pad {key[1]}) not on the board")
            continue
        boardnets |= pad_net[key]
    if len(boardnets) != 1 or "" in boardnets:
        errors.append(f"{cname}: pins are on board nets {sorted(boardnets)}")
        continue
    bn = boardnets.pop()
    if bn in seen:
        errors.append(f"{cname} and {seen[bn]} are shorted (both on {bn})")
    seen[bn] = cname

# 2. Nothing else is connected: every pad with a net is in the circuit.
expected = {resolve(m) for ms in CIRCUIT.values() for m in ms}
for key, ns in pad_net.items():
    if ns - {""} and key not in expected:
        errors.append(f"{key[0]} pad {key[1]} is on net {sorted(ns)} but should be unconnected")

# 3. Module geometry: pin pitch, row spacing, and which end is which.
def dist(a, b):
    (x1, y1), (x2, y2) = pad_pos[a], pad_pos[b]
    return ((x1 - x2) ** 2 + (y1 - y2) ** 2) ** 0.5

geometry = [
    ("Nano row spacing 15.24 mm (0.6 in)", dist(("J1", "1"), ("J2", "1")), 15.24),
    ("Nano row length 35.56 mm", dist(("J1", "1"), ("J1", "15")), 35.56),
    # DFRobot: rows 710 mil (18.03 mm) apart; Arduino: Nano rows 15.24 mm
    ("DFPlayer row spacing 18.03 mm (710 mil)", dist(("J3", "1"), ("J4", "1")), 18.034),
    ("DFPlayer row length 17.78 mm", dist(("J3", "1"), ("J3", "8")), 17.78),
]
for label, got, want in geometry:
    if abs(got - want) > 0.01:
        errors.append(f"{label}: measured {got:.2f} mm")
# D12 and D13 face each other at the USB end, which is the board's left edge
if not (pad_pos[("J1", "1")][0] < pad_pos[("J1", "15")][0] and
        abs(pad_pos[("J1", "1")][0] - pad_pos[("J2", "1")][0]) < 0.01):
    errors.append("Nano: D12/D13 are not side by side at the left (USB) end")
# DFPlayer VCC and BUSY face each other at the notch end
if abs(pad_pos[("J3", "1")][0] - pad_pos[("J4", "1")][0]) > 0.01:
    errors.append("DFPlayer: VCC and BUSY are not opposite each other")

pins = sum(len(m) for m in CIRCUIT.values())
if errors:
    print("PROBLEMS:")
    for e in errors:
        print("  -", e)
    sys.exit(1)
print(f"OK: {len(CIRCUIT)} nets, {pins} pins, no shorts, no stray connections, "
      f"module geometry matches")
