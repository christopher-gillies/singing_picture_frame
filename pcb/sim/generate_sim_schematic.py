"""Generate a KiCad simulation schematic of the version 2 power latch.

Usage:  python3 pcb/sim/generate_sim_schematic.py
Writes pcb/sim/latch_sim.kicad_sch and latch_sim.kicad_pro. Open that
project in KiCad and use Inspect -> Simulator -> Run.

It's the latch from the board schematic (Q1, Q2, R2-R4, D1, D2, C1), plus
stand-ins for what the simulator can't run: a battery, a button that a
timed source presses, and the Nano and DFPlayer (a load, D3's pull-up, the
input-protection diodes, and "firmware" driving A0). Models are in
latch_models.lib, shared with latch_sim.py, which runs the same checks on
this schematic with `python3 pcb/sim/latch_sim.py --kicad`.

The timeline is the fresh-battery case of latch_sim.py: press at 0.2 s for
0.3 s, a second press at 1.2 s, song ends at 2.0 s.
"""
import os
import sys
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from kicad_sch import (G, Q, dump, effects, key, lib_symbol, on_segment,  # noqa: E402
                       pins_of, place, stroke)

OUT = os.path.join(HERE, "latch_sim.kicad_sch")
PROJECT = "latch_sim"
NS = uuid.UUID("0b7c9a44-3f1e-4d2a-8c6b-2a9e5d7f1c30")


def uid(*parts):
    return str(uuid.uuid5(NS, "/".join(parts)))


ROOT_UUID = uid("root")
MODELS = "latch_models.lib"          # found next to the schematic

# Timeline (seconds), as latch_sim.py's fresh-battery case
T_ON, PRESS, BOOT = 0.2, 0.3, 0.08
BTN_PWL = (f"0 0 {T_ON} 0 {T_ON + 0.001} 1 {T_ON + PRESS} 1 {T_ON + PRESS + 0.001} 0 "
           "1.2 0 1.201 1 1.3 1 1.301 0")
# A0: high from boot until the song ends, but only while the Nano has power
A0_EXPR = f"V = (time > {T_ON + BOOT} && time < 2.0 && V(VSW) > 2.7) ? V(VSW) : 0"


def lib(name, pins):
    return {"Sim.Library": MODELS, "Sim.Name": name, "Sim.Pins": pins}


# ref: (lib_id, value, (x, y), rotation, mirror, {sim fields},
#       {field: text centre relative to (x, y)})
RAIL, CTRL_Y, BTN_Y = 38.1, 55.88, 101.6
PARTS = {
    # Battery: 3 x AA, 4.8 V fresh, 0.3 ohm inside
    "V1": ("Simulation_SPICE:VDC", "4.8", (25.4, 55.88), 0, None,
             {"Sim.Device": "V", "Sim.Type": "DC", "Sim.Pins": "1=+ 2=-", "Sim.Params": "dc=4.8"},
             {"Reference": (-5.08, -1.27), "Value": (-5.08, 1.27)}),
    "R6": ("Device:R", "0.3", (30.48, RAIL), 90, None, {},
             {"Reference": (0, -2.54), "Value": (0, 2.54)}),
    # The latch, as on the board
    "Q1": ("Transistor_FET:AO3401A", "AO3401A", (76.2, 40.64), 270, "x",
           lib("AO3401A_SIM", "1=G 2=S 3=D"),
           {"Reference": (8.89, 3.81), "Value": (10.16, 6.35)}),
    "R2": ("Device:R", "100k", (55.88, 46.99), 0, None, {},
           {"Reference": (3.81, -1.27), "Value": (3.81, 1.27)}),
    "D1": ("Device:D", "1N4148W", (40.64, 66.04), 90, None,
           lib("D1N4148", "1=K 2=A"),
           {"Reference": (5.08, -1.27), "Value": (6.35, 1.27)}),
    "Q2": ("Transistor_BJT:MMBT3904", "MMBT3904", (96.52, 71.12), 0, "y",
           lib("Q2N3904", "1=B 2=E 3=C"),
           {"Reference": (-6.35, -1.27), "Value": (-10.16, 1.27)}),
    "R3": ("Device:R", "10k", (114.3, 71.12), 270, None, {},
           {"Reference": (0, -2.54), "Value": (0, 2.54)}),
    "R4": ("Device:R", "100k", (106.68, 81.28), 180, None, {},
           {"Reference": (3.81, -1.27), "Value": (3.81, 1.27)}),
    "D2": ("Device:D", "1N4148W", (124.46, BTN_Y), 0, None,
           lib("D1N4148", "1=K 2=A"),
           {"Reference": (0, -2.54), "Value": (0, 2.54)}),
    "C1": ("Device:C_Polarized", "470u", (152.4, 46.99), 0, None, {},
           {"Reference": (3.81, -1.27), "Value": (3.81, 1.27)}),
    # The button, pressed by a timed source
    "S1": ("Simulation_SPICE:SWITCH", "button", (40.64, 111.76), 0, None,
           {"Sim.Device": "SW", "Sim.Type": "V", "Sim.Pins": "1=no+ 2=no- 3=ctrl+ 4=ctrl-",
            "Sim.Params": "thr=0.5 his=0.1 ron=0.1 roff=1G"},
           {"Reference": (5.08, -1.27), "Value": (6.35, 1.27)}),
    "V2": ("Simulation_SPICE:VPWL", "presses", (22.86, 111.76), 0, None,
             {"Sim.Device": "V", "Sim.Type": "PWL", "Sim.Pins": "1=+ 2=-",
              "Sim.Params": f'pwl="{BTN_PWL}"'},
             {"Reference": (-5.08, -1.27), "Value": (-6.35, 1.27)}),
    # The Nano and DFPlayer: 40 mA load, D3's pull-up, protection diodes
    "R7": ("Device:R", "110", (165.1, 46.99), 0, None, {},
              {"Reference": (4.445, -1.27), "Value": (3.81, 1.27)}),
    "R8": ("Device:R", "35k", (175.26, 63.5), 0, None, {},
            {"Reference": (3.81, -1.27), "Value": (3.81, 1.27)}),
    "D4": ("Device:D", "clamp", (185.42, 63.5), 270, None,
             lib("DCLAMP", "1=K 2=A"),
             {"Reference": (5.08, -1.27), "Value": (5.08, 1.27)}),
    "D5": ("Device:D", "clamp", (185.42, 88.9), 270, None,
             lib("DCLAMP", "1=K 2=A"),
             {"Reference": (5.08, -1.27), "Value": (5.08, 1.27)}),
    "D6": ("Device:D", "clamp", (121.92, 63.5), 270, None,
             lib("DCLAMP", "1=K 2=A"),
             {"Reference": (5.08, -1.27), "Value": (5.08, 1.27)}),
    # The Nano's A0 "firmware" (see A0_EXPR); 25 ohm pin resistance.
    "R9": ("Device:R", "25", (129.54, 71.12), 90, None, {},
            {"Reference": (0, -2.54), "Value": (0, 2.54)}),
    "B1": ("Simulation_SPICE:BSOURCE", "A0 firmware", (139.7, 76.2), 0, None,
            {"Sim.Device": "SPICE", "Sim.Params": f'type="B" model="{A0_EXPR}"'},
            {"Reference": (3.81, -1.27), "Value": (7.62, 1.27)}),
}

syms = {ref: lib_symbol(p[0]) for ref, p in PARTS.items()}
pinpos = {}
names = {}
for ref, (lib_id, _v, (x, y), rot, mir, _s, _f) in PARTS.items():
    names[ref] = {}
    for p in pins_of(syms[ref]):
        dx, dy = place(p["x"], p["y"], rot, mir)
        pinpos[(ref, p["number"])] = (round(x + dx, 3), round(y + dy, 3))
        names[ref][p["name"]] = names[ref][p["number"]] = p["number"]


def P(ref, pin):
    return pinpos[(ref, names[ref][pin])]


# Two-pin parts by pin number: R and C pin 1 is the top (or left after
# turning), D pin 1 is K. Sources: 1 is +.
WIRES = {
    "BAT_RAW": [[P("V1", "1"), (25.4, RAIL), P("R6", "1")]],
    "BAT": [[P("R6", "2"), P("Q1", "S")], [(55.88, RAIL), P("R2", "1")]],
    "VSW": [[P("Q1", "D"), (185.42, RAIL), P("D4", "K")],
            [(121.92, RAIL), P("D6", "K")], [(152.4, RAIL), P("C1", "1")],
            [(165.1, RAIL), P("R7", "1")], [(175.26, RAIL), P("R8", "1")]],
    "CTRL": [[P("D1", "A"), (40.64, CTRL_Y), (P("Q2", "C")[0], CTRL_Y), P("Q2", "C")],
             [P("R2", "2"), (55.88, CTRL_Y)], [P("Q1", "G"), (76.2, CTRL_Y)]],
    "Q2B": [[P("Q2", "B"), P("R3", "2")], [(106.68, 71.12), P("R4", "2")]],
    "A0": [[P("R3", "1"), P("R9", "1")], [P("D6", "A"), (121.92, 71.12)]],
    "A0_DRV": [[P("R9", "2"), P("B1", "1")]],
    "BTN": [[P("D1", "K"), P("S1", "N+")], [(40.64, BTN_Y), P("D2", "K")]],
    "BTN_CMD": [[P("V2", "1"), P("S1", "C+")]],
    "D3": [[P("D2", "A"), (175.26, BTN_Y), P("R8", "2")],
           [P("D4", "A"), (185.42, 72.39), (175.26, 72.39)],
           [P("D5", "K"), (185.42, 80.01), (175.26, 80.01)]],
    "GND": [],
}
GROUNDS = []


def ground(pin_xy):
    to = (pin_xy[0], pin_xy[1] + G)
    WIRES["GND"].append([pin_xy, to])
    GROUNDS.append(to)


for ref, pin in [("V1", "2"), ("Q2", "E"), ("R4", "1"), ("C1", "2"), ("R7", "2"),
                 ("S1", "N-"), ("S1", "C-"), ("V2", "2"), ("B1", "2"),
                 ("D5", "A")]:
    ground(P(ref, pin))
PWR_FLAG_AT = GROUNDS[0]

# Every net named (KiCad hands these names to ngspice; BA0 uses two).
LABELS = [("BAT", (45.72, RAIL)), ("VSW", (101.6, RAIL)), ("CTRL", (86.36, CTRL_Y)),
          ("Q2B", (104.14, 71.12)), ("A0", (123.19, 71.12)), ("A0_DRV", (135.89, 71.12)),
          ("BTN", (63.5, BTN_Y)),
          ("BTN_CMD", (29.21, P("V2", "1")[1])), ("D3", (152.4, BTN_Y))]

# ----------------------------------------------------------- wiring ---
segments = []
for net, lines in WIRES.items():
    for line in lines:
        segments += [(net, key(a), key(b)) for a, b in zip(line, line[1:]) if key(a) != key(b)]
stops = {}
for net, a, b in segments:
    stops.setdefault(net, set()).update({a, b})
stops["GND"] |= set(GROUNDS)
for net, p in LABELS:
    stops[net].add(key(p))
split = []
for net, a, b in segments:
    pts = sorted([a, b] + [s for s in stops[net] if on_segment(s, a, b)])
    split += [(net, p, q) for p, q in zip(pts, pts[1:])]
segments = split

ends = {}
for net, a, b in segments:
    for p in (a, b):
        ends.setdefault(p, set()).add(net)
errors = [f"nets {n} meet at {p}" for p, n in ends.items() if len(n) > 1]
errors += [f"{ref} pin {num} sits on a {net} wire" for net, a, b in segments
           for (ref, num), pp in pinpos.items() if on_segment(key(pp), a, b)]
errors += [f"{ref} pin {num} is not wired" for (ref, num), pp in pinpos.items()
           if key(pp) not in ends]
errors += [f"label {n} is off its wire" for n, p in LABELS if n not in ends.get(key(p), ())]
assert not errors, "\n".join(errors)

# --------------------------------------------------------------- build ---
items = []
lib_syms = {}


def instance(ref, lib_id, value, x, y, rot, mir, sim, fields, power=False):
    sym = lib_symbol(lib_id)
    lib_syms[lib_id] = sym
    inst = ["symbol", ["lib_id", Q(lib_id)], ["at", x, y, rot]]
    if mir:
        inst.append(["mirror", mir])
    inst += [["unit", 1], ["exclude_from_sim", "no"], ["in_bom", "no"], ["on_board", "no"],
             ["dnp", "no"], ["uuid", Q(uid("symbol", ref))]]
    ang = 90 if rot in (90, 270) else 0
    for k, v in [("Reference", ref), ("Value", value), ("Footprint", ""),
                 ("Datasheet", ""), ("Description", "")] + list(sim.items()):
        if fields.get(k) is not None:
            dx, dy = fields[k]
            inst.append(["property", Q(k), Q(v), ["at", x + dx, y + dy, ang],
                         effects(hide=power and k == "Reference")])
        else:
            inst.append(["property", Q(k), Q(v), ["at", x, y, 0], effects(hide=True)])
    for p in pins_of(sym):
        inst.append(["pin", Q(p["number"]), ["uuid", Q(uid("pin", ref, p["number"]))]])
    inst.append(["instances", ["project", Q(PROJECT),
                 ["path", Q("/" + ROOT_UUID), ["reference", Q(ref)], ["unit", 1]]]])
    items.append(inst)


for ref, (lib_id, value, (x, y), rot, mir, sim, fields) in PARTS.items():
    instance(ref, lib_id, value, x, y, rot, mir, sim, fields)
for i, (x, y) in enumerate(GROUNDS):
    instance(f"#PWR{i + 1:02d}", "power:GND", "GND", x, y, 0, None, {},
             {"Value": (0, 3.81)}, power=True)
instance("#FLG01", "power:PWR_FLAG", "PWR_FLAG", PWR_FLAG_AT[0] - G, PWR_FLAG_AT[1], 0, None,
         {}, {}, power=True)
WIRES_FLAG = [(key((PWR_FLAG_AT[0] - G, PWR_FLAG_AT[1])), PWR_FLAG_AT)]
segments += [("GND", a, b) for a, b in WIRES_FLAG]

for net, a, b in segments:
    items.append(["wire", ["pts", ["xy", a[0], a[1]], ["xy", b[0], b[1]]], stroke(),
                  ["uuid", Q(uid("wire", net, str(a), str(b)))]])
degree = {}
for net, a, b in segments:
    for p in (a, b):
        degree[p] = degree.get(p, 0) + 1
for k in [key(v) for v in pinpos.values()] + GROUNDS:
    if k in degree:
        degree[k] += 1
for p, d in sorted(degree.items()):
    if d >= 3:
        items.append(["junction", ["at", p[0], p[1]], ["diameter", 0], ["color", 0, 0, 0, 0],
                      ["uuid", Q(uid("junction", str(p)))]])
for net, (x, y) in LABELS:
    items.append(["global_label", Q(net), ["shape", "passive"], ["at", x, y, 90],
                  ["fields_autoplaced", "yes"], effects(justify="left"),
                  ["uuid", Q(uid("label", net))],
                  ["property", Q("Intersheetrefs"), Q("${INTERSHEET_REFS}"),
                   ["at", x, y, 0], effects(hide=True)]])

NOTES = [
    ("Version 2 power latch: simulation", 15.24, 22.86, 2.5),
    ("Inspect > Simulator > Run, then click wires to plot them.\n"
     "Try VSW (switched +), CTRL, D3 and A0. For tired batteries set V1 to 3.6 V;\n"
     "for loud playback set R7 to 18 ohms. Models: latch_models.lib.", 15.24, 31.75, 1.27),
    ("Battery: V1 + R6\n(3 x AA, 0.3 ohm inside)", 12.7, 76.2, 1.27),
    ("Button (S1), pressed by V2:\n0.2 s for 0.3 s (turn on),\n1.2 s for 0.1 s (mid-song)", 12.7, 132.08, 1.27),
    ("Nano and DFPlayer stand-ins: R7 is the 40 mA load;\n"
     "R8 is D3's pull-up; D4-D6 the protection diodes;\n"
     "B1 drives A0 high from boot (0.28 s) to the\nsong's end (2.0 s), only while VSW is up", 147.32, 132.08, 1.27),
    (".tran 0.5m 3 0 1m", 15.24, 160.02, 1.5),
]
for i, (s, x, y, size) in enumerate(NOTES):
    items.append(["text", Q(s), ["exclude_from_sim", "no"], ["at", x, y, 0],
                  effects(size, "left bottom"), ["uuid", Q(uid("text", str(i)))]])
items.append(["rectangle", ["start", 116.84, 53.34], ["end", 200.66, 134.62], stroke("dash"),
              ["fill", ["type", "none"]], ["uuid", Q(uid("box", "nano"))]])

sch = ["kicad_sch", ["version", "20250114"], ["generator", Q("generate_sim_schematic.py")],
       ["generator_version", Q("9.0")], ["uuid", Q(ROOT_UUID)], ["paper", Q("A4")],
       ["title_block", ["title", Q("Singing picture frame v2: latch simulation")]],
       ["lib_symbols"] + list(lib_syms.values())]
sch += items
sch += [["sheet_instances", ["path", Q("/"), ["page", Q("1")]]], ["embedded_fonts", "no"]]
with open(OUT, "w") as f:
    f.write(dump(sch) + "\n")
pro = os.path.join(HERE, PROJECT + ".kicad_pro")
if not os.path.exists(pro):
    with open(pro, "w") as f:
        f.write('{\n  "meta": {\n    "filename": "latch_sim.kicad_pro",\n    "version": 3\n  }\n}\n')
print("wrote", OUT, f"({len(segments)} wires)")
