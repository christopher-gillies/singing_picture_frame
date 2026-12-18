"""Generate the version 2 schematic (KiCad 9) for the singing picture frame.

Usage:  python3 pcb/generate_schematic.py
Writes pcb/singing_frame.kicad_sch, plus the project's own symbol library
(pcb/singing_frame.kicad_sym, for the Nano and DFPlayer sockets) and
pcb/sym-lib-table.

The circuit here is written out separately from pcb/generate_pcb.py, from
the version 2 circuit (docs/v2/soft-power-latch.pdf, with Q1 an AO3401A
MOSFET), so that KiCad can compare the two:

    kicad-cli pcb drc --schematic-parity pcb/singing_frame.kicad_pcb

The layout follows the drawing in the PDF: battery + along the top, through
Q1 to the switched + rail; the latch below it; the button row along the
bottom. The Nano and DFPlayer are drawn as the modules are, seen from above:
both pin rows side by side, pin 1 at the top (the Nano's USB end).

Before writing, the script traces its own wires and checks that they join
exactly the pins listed in NETS, and nothing else.

Coordinates are in mm, y down, on KiCad's 1.27 mm grid.
"""
import copy
import os
import re
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "singing_frame.kicad_sch")
LIB_OUT = os.path.join(HERE, "singing_frame.kicad_sym")
SYMLIB = "/usr/share/kicad/symbols/"
PROJECT = "singing_frame"
NS = uuid.UUID("6f1d3c2a-6b8e-4c1e-9a55-5f0c1a2b3c4d")
G = 2.54


def uid(*parts):
    """Stable UUIDs, so regenerating gives the same file."""
    return str(uuid.uuid5(NS, "/".join(parts)))


def symbol_uuid(ref):
    """The PCB footprint for `ref` points at this (see generate_pcb.py)."""
    return uid("symbol", ref)


ROOT_UUID = uid("root")


# ------------------------------------------------------- s-expressions ---
class Q(str):
    """A quoted string."""


def parse(text):
    toks = re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()"]+', text)
    stack = [[]]
    for t in toks:
        if t == "(":
            stack.append([])
        elif t == ")":
            done = stack.pop()
            stack[-1].append(done)
        elif t.startswith('"'):
            stack[-1].append(Q(re.sub(r'\\(.)', lambda m: "\n" if m.group(1) == "n" else m.group(1), t[1:-1])))
        else:
            stack[-1].append(t)
    return stack[0][0]


def fmt(v):
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if s == "-0" else s


def dump(x, depth=0):
    if isinstance(x, Q):
        return '"' + x.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'
    if isinstance(x, (int, float)):
        return fmt(x)
    if isinstance(x, str):
        return x
    if not any(isinstance(c, list) for c in x):
        return "(" + " ".join(dump(c) for c in x) + ")"
    out = "(" + " ".join(dump(c) for c in x if not isinstance(c, list))
    for c in x:
        if isinstance(c, list):
            out += "\n" + "\t" * (depth + 1) + dump(c, depth + 1)
    return out + "\n" + "\t" * depth + ")"


def find(node, key):
    return [c for c in node if isinstance(c, list) and c and c[0] == key]


# ------------------------------------------------------------- symbols ---
_libs = {}


def lib_symbol(lib_id):
    """Load a symbol from KiCad's libraries, flattened (no `extends`)."""
    lib, name = lib_id.split(":")
    if lib not in _libs:
        with open(SYMLIB + lib + ".kicad_sym") as f:
            _libs[lib] = parse(f.read())
    sym = copy.deepcopy(next(s for s in find(_libs[lib], "symbol") if s[1] == name))
    ext = find(sym, "extends")
    if ext:
        base = lib_symbol(lib + ":" + ext[0][1])
        props = {p[1]: p for p in find(sym, "property")}
        flat = [c for c in base if not (isinstance(c, list) and c[0] == "property")]
        base_props = [props.pop(p[1], p) for p in find(base, "property")]
        flat = flat[:2] + base_props + list(props.values()) + flat[2:]
        for sub in find(flat, "symbol"):
            sub[1] = Q(name + sub[1][sub[1].index("_", len(ext[0][1])):])
        sym = flat
    sym[1] = Q(lib_id)
    return sym


def row_symbol(name, pins, side, descr):
    """One socket row: pins named after the module's, on the left or right
    side, pin 1 at the top. Two of these side by side make the module."""
    n = len(pins)
    sign = -1 if side == "left" else 1
    x0, x1 = (-1.27, 10.16) if side == "left" else (-10.16, 1.27)
    body = [["rectangle", ["start", x0, 1.27], ["end", x1, -(n - 1) * G - 1.27],
             ["stroke", ["width", 0.254], ["type", "default"]], ["fill", ["type", "background"]]]]
    pin_items = [
        ["pin", "passive", "line", ["at", sign * 5.08, -i * G, 0 if side == "left" else 180],
         ["length", 3.81],
         ["name", Q(p), ["effects", ["font", ["size", 1.27, 1.27]]]],
         ["number", Q(str(i + 1)), ["effects", ["font", ["size", 1.27, 1.27]]]]]
        for i, p in enumerate(pins)]

    def prop(k, v, x, y, hide=False):
        eff = ["effects", ["font", ["size", 1.27, 1.27]],
               ["justify", "left" if side == "left" else "right"]]
        if hide:
            eff.append(["hide", "yes"])
        return ["property", Q(k), Q(v), ["at", x, y, 0], eff]

    edge = x0 if side == "left" else x1
    return ["symbol", Q(name), ["pin_names", ["offset", 1.016]],
            ["exclude_from_sim", "no"], ["in_bom", "yes"], ["on_board", "yes"],
            prop("Reference", "J", edge, 2.54), prop("Value", name, edge, -n * G - 0.635),
            prop("Footprint", "", 0, 0, True), prop("Datasheet", "", 0, 0, True),
            prop("Description", descr, 0, 0, True),
            ["symbol", Q(name + "_0_1")] + body,
            ["symbol", Q(name + "_1_1")] + pin_items,
            ["embedded_fonts", "no"]]


# Pin orders: Arduino Nano datasheet (A000005); DFPlayer datasheet table 2.2.
# Seen from above with the Nano's USB end (and the DFPlayer's notch) at the
# top, the A row is on the left and the D row on the right; the DFPlayer has
# pins 1-8 down the left and 16-9 down the right.
NANO_A = ["D13", "3V3", "REF", "A0", "A1", "A2", "A3", "A4", "A5", "A6",
          "A7", "5V", "RST", "GND", "VIN"]
NANO_D = ["D12", "D11", "D10", "D9", "D8", "D7", "D6", "D5", "D4", "D3",
          "D2", "GND", "RST", "RX0", "TX1"]
DF_MAIN = ["VCC", "RX", "TX", "DAC_R", "DAC_L", "SPK2", "GND", "SPK1"]
DF_SIDE = ["BUSY", "USB-", "USB+", "ADKEY2", "ADKEY1", "IO2", "GND", "IO1"]

OWN = {
    "Nano_A_Row": row_symbol("Nano_A_Row", NANO_A, "left",
                             "Arduino Nano, A-pin row (socket), USB end first"),
    "Nano_D_Row": row_symbol("Nano_D_Row", NANO_D, "right",
                             "Arduino Nano, D-pin row (socket), USB end first"),
    "DFPlayer_Main_Row": row_symbol("DFPlayer_Main_Row", DF_MAIN, "left",
                                    "DFPlayer Mini, pins 1-8 (socket)"),
    "DFPlayer_Side_Row": row_symbol("DFPlayer_Side_Row", DF_SIDE, "right",
                                    "DFPlayer Mini, pins 16-9 (socket)"),
}


def get_symbol(lib_id):
    lib, name = lib_id.split(":")
    if lib == PROJECT:
        s = copy.deepcopy(OWN[name])
        s[1] = Q(lib_id)
        return s
    return lib_symbol(lib_id)


def pins_of(sym):
    out = []
    for sub in find(sym, "symbol"):
        for p in find(sub, "pin"):
            at = find(p, "at")[0]
            out.append({"x": float(at[1]), "y": float(at[2]),
                        "name": find(p, "name")[0][1], "number": find(p, "number")[0][1]})
    return out


def place(dx, dy, rot, mirror):
    """Library offset (y up) -> sheet offset (y down) for a symbol turned
    `rot` degrees anticlockwise, then mirrored ('x': top-bottom,
    'y': left-right)."""
    x, y = dx, -dy
    for _ in range(rot // 90):
        x, y = y, -x
    if mirror == "y":
        x = -x
    elif mirror == "x":
        y = -y
    return x, y


# --------------------------------------------------------------- parts ---
# ref: (lib_id, value, footprint, LCSC, (x, y), rotation, mirror,
#       {field: centre of its text relative to (x, y), or None to hide it})
# Values and footprints must match the board's for the comparison to pass.
NANO_X, NANO_Y = 139.7, 63.5         # J2 (A row) position; J1 sits beside it
DF_X, DF_Y = 215.9, 63.5             # J3 (pins 1-8) position; J4 beside it

PARTS = {
    "J6": ("Connector:Screw_Terminal_01x02", "Battery 4.5V",
           "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2_1x02_P5.00mm_Horizontal",
           "C474881", (22.86, 96.52), 0, "y",
           {"Reference": (-1.27, -3.81), "Value": (-2.54, 6.35)}),
    "Q1": ("Transistor_FET:AO3401A", "AO3401A", "Package_TO_SOT_SMD:SOT-23",
           "C15127", (76.2, 40.64), 270, "x",
           {"Reference": (8.89, 3.81), "Value": (10.16, 6.35)}),
    "R2": ("Device:R", "100k", "Resistor_SMD:R_0805_2012Metric", "C149504",
           (55.88, 46.99), 0, None,
           {"Reference": (3.81, -1.27), "Value": (3.81, 1.27)}),
    "D1": ("Device:D", "1N4148W", "Diode_SMD:D_SOD-123", "C81598",
           (40.64, 66.04), 90, None,
           {"Reference": (5.08, -1.27), "Value": (6.35, 1.27)}),
    "Q2": ("Transistor_BJT:MMBT3904", "MMBT3904", "Package_TO_SOT_SMD:SOT-23",
           "C20526", (96.52, 71.12), 0, "y",
           {"Reference": (-6.35, -1.27), "Value": (-10.16, 1.27)}),
    "R3": ("Device:R", "10k", "Resistor_SMD:R_0805_2012Metric", "C17414",
           (114.3, 71.12), 270, None,
           {"Reference": (0, -2.54), "Value": (0, 2.54)}),
    "R4": ("Device:R", "100k", "Resistor_SMD:R_0805_2012Metric", "C149504",
           (106.68, 81.28), 180, None,
           {"Reference": (3.81, -1.27), "Value": (3.81, 1.27)}),
    "C1": ("Device:C_Polarized", "470uF 16V", "Capacitor_SMD:CP_Elec_8x10",
           "C2858857", (190.5, 46.99), 0, None,
           {"Reference": (3.81, -1.27), "Value": (7.62, 1.27)}),
    "SW1": ("Switch:SW_Push", "B3F-4055", "Button_Switch_THT:SW_PUSH-12mm",
            "C84931", (40.64, 139.7), 270, None,
            {"Reference": (-3.81, -1.27), "Value": (-7.62, 1.27)}),
    "J7": ("Connector_Generic:Conn_01x02", "Button",
           "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical", "C32713268",
           (58.42, 142.24), 0, None,
           {"Reference": (5.08, 0), "Value": (7.62, 2.54)}),
    "D2": ("Device:D", "1N4148W", "Diode_SMD:D_SOD-123", "C81598",
           (172.72, 86.36), 180, None,
           {"Reference": (0, -2.54), "Value": (0, 2.54)}),
    "R5": ("Device:R", "1k", "Resistor_SMD:R_0805_2012Metric", "C17513",
           (182.88, 66.04), 90, None,
           {"Reference": (-1.905, -2.54), "Value": (1.905, -2.54)}),
    "J2": ("singing_frame:Nano_A_Row", "Nano A-row 1x15 F",
           "Connector_PinSocket_2.54mm:PinSocket_1x15_P2.54mm_Vertical", "C22373901",
           (NANO_X, NANO_Y), 0, None,
           {"Reference": (1.27, -2.54), "Value": None}),
    "J1": ("singing_frame:Nano_D_Row", "Nano D-row 1x15 F",
           "Connector_PinSocket_2.54mm:PinSocket_1x15_P2.54mm_Vertical", "C22373901",
           (NANO_X + 20.32, NANO_Y), 0, None,
           {"Reference": (-1.27, -2.54), "Value": None}),
    "J3": ("singing_frame:DFPlayer_Main_Row", "DFPlayer 1x8 F",
           "Connector_PinSocket_2.54mm:PinSocket_1x08_P2.54mm_Vertical", "C22373894",
           (DF_X, DF_Y), 0, None,
           {"Reference": (1.27, -2.54), "Value": None}),
    "J4": ("singing_frame:DFPlayer_Side_Row", "DFPlayer 1x8 F",
           "Connector_PinSocket_2.54mm:PinSocket_1x08_P2.54mm_Vertical", "C22373894",
           (DF_X + 20.32, DF_Y), 0, None,
           {"Reference": (-1.27, -2.54), "Value": None}),
    "J5": ("Connector_Generic:Conn_01x02", "Speaker",
           "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical", "C32713268",
           (190.5, 76.2), 0, "y",
           {"Reference": (-3.81, 0), "Value": (-6.35, 2.54)}),
}

# Which pins share a net (the circuit). Pins by symbol pin name or number.
NETS = {
    "BAT+": [("J6", "1"), ("Q1", "S"), ("R2", "1")],
    "CTRL": [("Q1", "G"), ("R2", "2"), ("Q2", "C"), ("D1", "A")],
    "VSW": [("Q1", "D"), ("C1", "1"), ("J2", "5V"), ("J3", "VCC")],
    "HOLD": [("J2", "A0"), ("R3", "1")],
    "Q2B": [("R3", "2"), ("R4", "2"), ("Q2", "B")],
    "BTN": [("SW1", "1"), ("J7", "1"), ("D1", "K"), ("D2", "K")],
    "D3": [("D2", "A"), ("J1", "D3")],
    "D10": [("J1", "D10"), ("J3", "TX")],
    "D11": [("J1", "D11"), ("R5", "1")],
    "DF_RX": [("R5", "2"), ("J3", "RX")],
    "SPK1": [("J3", "SPK1"), ("J5", "2")],
    "SPK2": [("J3", "SPK2"), ("J5", "1")],
    "GND": [("J6", "2"), ("Q2", "E"), ("R4", "1"), ("C1", "2"), ("SW1", "2"),
            ("J7", "2"), ("J1", "GND"), ("J2", "GND"), ("J3", "GND"), ("J4", "GND")],
}

# ------------------------------------------------- pin positions on the sheet
syms = {ref: get_symbol(p[0]) for ref, p in PARTS.items()}
pinpos = {}        # (ref, number) -> (x, y)
pin_number = {}    # ref -> {name or number -> number}
for ref, (lib_id, _v, _f, _l, (x, y), rot, mir, _fl) in PARTS.items():
    pins = pins_of(syms[ref])
    names = [p["name"] for p in pins]
    pin_number[ref] = {p["number"]: p["number"] for p in pins}
    pin_number[ref].update({p["name"]: p["number"] for p in pins if names.count(p["name"]) == 1})
    for p in pins:
        dx, dy = place(p["x"], p["y"], rot, mir)
        pinpos[(ref, p["number"])] = (round(x + dx, 3), round(y + dy, 3))


def P(ref, pin):
    return pinpos[(ref, pin_number[ref][pin])]


# ------------------------------------------------------------- wiring ---
# Each net: polylines through pin positions and corner points. Where a
# line ends on another line of the same net, the script adds the junction.
NX1 = NANO_X + 20.32 + 5.08          # Nano D-row pin ends (right side)
NX2 = NANO_X - 5.08                  # Nano A-row pin ends (left side)
DFX = DF_X - 5.08                    # DFPlayer pins 1-8 (left side)
RAIL = 38.1                          # battery + and switched + rails
CTRL_Y = 55.88                       # the control wire
BTN_Y = 129.54                       # the button row

WIRES = {
    "BAT+": [[P("J6", "1"), (33.02, P("J6", "1")[1]), (33.02, RAIL), P("Q1", "S")],
             [(55.88, RAIL), P("R2", "1")]],
    "VSW": [[P("Q1", "D"), (205.74, RAIL), (205.74, P("J3", "VCC")[1]), P("J3", "VCC")],
            [(190.5, RAIL), P("C1", "1")],
            [(129.54, RAIL), (129.54, P("J2", "5V")[1]), P("J2", "5V")]],
    "CTRL": [[(40.64, CTRL_Y), (P("Q2", "C")[0], CTRL_Y), P("Q2", "C")],
             [P("R2", "2"), (55.88, CTRL_Y)],
             [P("Q1", "G"), (76.2, CTRL_Y)],
             [(40.64, CTRL_Y), P("D1", "A")]],
    "BTN": [[P("D1", "K"), (40.64, BTN_Y), (177.8, BTN_Y), (177.8, 86.36), P("D2", "K")],
            [(40.64, BTN_Y), P("SW1", "1")],
            [P("J7", "1"), (48.26, P("J7", "1")[1]), (48.26, BTN_Y)]],
    "D3": [[P("D2", "A"), P("J1", "D3")]],
    "Q2B": [[P("Q2", "B"), P("R3", "2")],
            [(106.68, 71.12), P("R4", "2")]],
    "HOLD": [[P("R3", "1"), P("J2", "A0")]],
    "D11": [[P("J1", "D11"), P("R5", "1")]],
    "DF_RX": [[P("R5", "2"), P("J3", "RX")]],
    "D10": [[P("J1", "D10"), P("J3", "TX")]],
    "SPK2": [[P("J3", "SPK2"), P("J5", "1")]],
    "SPK1": [[P("J3", "SPK1"), (198.12, P("J3", "SPK1")[1]),
              (198.12, P("J5", "2")[1]), P("J5", "2")]],
    "GND": [],
}

# Ground symbols: (point, rotation of the symbol), joined by a short wire
# from the pin unless the point is the pin itself.
GROUNDS = []


def ground(pin_xy, to_xy=None, rot=0, via=None):
    """Put a ground symbol at to_xy (default: 2.54 mm below the pin)."""
    to_xy = to_xy or (pin_xy[0], pin_xy[1] + G)
    pts = [pin_xy] + ([via] if via else []) + [to_xy]
    WIRES["GND"].append(pts)
    GROUNDS.append((to_xy, rot))


ground(P("J6", "2"), (30.48, 104.14), via=(30.48, P("J6", "2")[1]))
ground(P("Q2", "E"))
ground(P("R4", "1"))
ground(P("C1", "2"))
ground(P("SW1", "2"))
ground(P("J7", "2"), (53.34 - G, 149.86), via=(53.34 - G, P("J7", "2")[1]))
ground(P("J2", "GND"), (NX2 - G, 101.6), via=(NX2 - G, P("J2", "GND")[1]))
ground(P("J1", "GND"), (NX1 + G, P("J1", "GND")[1]), rot=90)
ground(P("J3", "GND"), (DFX - G, P("J3", "GND")[1]), rot=270)
ground(P("J4", "GND"), (DF_X + 20.32 + 5.08 + G, P("J4", "GND")[1]), rot=90)
PWR_FLAG_AT = (30.48, 101.6)          # tells the rules check GND is powered

# Net names, on the wires. KiCad calls these nets "/BAT+" and so on, as the
# board does (pcb/generate_pcb.py).
LABELS = [("BAT+", (43.18, RAIL)), ("VSW", (101.6, RAIL)), ("CTRL", (86.36, CTRL_Y)),
          ("HOLD", (124.46, 71.12)), ("Q2B", (101.6, 71.12)),
          ("BTN", (101.6, BTN_Y)), ("D3", (P("J1", "D3")[0] + G, 86.36)),
          ("D11", (NX1 + G, P("J1", "D11")[1])), ("D10", (NX1 + G, P("J1", "D10")[1])),
          ("DF_RX", (199.39, P("J3", "RX")[1])), ("SPK2", (200.66, P("J5", "1")[1])),
          ("SPK1", (200.66, P("J3", "SPK1")[1]))]


# --------------------------------------------------------- check wiring ---
def key(p):
    return (round(p[0], 2), round(p[1], 2))


def on_segment(p, a, b):
    (x, y), (x1, y1), (x2, y2) = p, a, b
    if abs(x1 - x2) < 1e-6:
        return abs(x - x1) < 1e-6 and min(y1, y2) + 1e-6 < y < max(y1, y2) - 1e-6
    if abs(y1 - y2) < 1e-6:
        return abs(y - y1) < 1e-6 and min(x1, x2) + 1e-6 < x < max(x1, x2) - 1e-6
    raise ValueError(f"wire {a}-{b} is not horizontal or vertical")


segments = []                       # (net, a, b)
for net, lines in WIRES.items():
    for line in lines:
        segments += [(net, a, b) for a, b in zip(line, line[1:]) if key(a) != key(b)]

# Split every segment where another segment of the same net ends on it, or a
# ground or label sits on it.
stops = {}
for net, a, b in segments:
    stops.setdefault(net, set()).update({key(a), key(b)})
stops["GND"] |= {key(p) for p, _r in GROUNDS} | {key(PWR_FLAG_AT)}
for net, p in LABELS:
    stops[net].add(key(p))
split = []
for net, a, b in segments:
    pts = sorted([key(a), key(b)] + [s for s in stops[net] if on_segment(s, a, b)])
    split += [(net, p, q) for p, q in zip(pts, pts[1:])]
segments = split

# Union the wiring; every pin must land on its own net and no other.
parent = {}


def root(k):
    while parent.setdefault(k, k) != k:
        k = parent[k]
    return k


for net, a, b in segments:
    parent[root(a)] = root(b)
for p, _r in GROUNDS[1:]:             # ground symbols all join one net
    parent[root(key(p))] = root(key(GROUNDS[0][0]))
ends = {}
for net, a, b in segments:
    for p in (a, b):
        ends.setdefault(p, []).append(net)
errors = []
for p, nets_here in ends.items():
    if len(set(nets_here)) > 1:
        errors.append(f"nets {set(nets_here)} meet at {p}")
for net, a, b in segments:
    for (ref, num), pp in pinpos.items():
        if on_segment(pp, a, b):
            errors.append(f"{ref} pin {num} sits on a {net} wire")
seen = {}
for net, members in NETS.items():
    groups = set()
    for ref, pin in members:
        k = key(P(ref, pin))
        if k not in ends:
            errors.append(f"{net}: {ref}.{pin} has no wire at {k}")
            continue
        groups.add(root(k))
    if len(groups) > 1:
        errors.append(f"{net}: wiring is in {len(groups)} separate pieces")
for (ref, num), pp in pinpos.items():
    k = key(pp)
    wanted = [n for n, ms in NETS.items() if (ref, num) in
              [(r, pin_number[r][p]) for r, p in ms]]
    got = set(ends.get(k, []))
    if got and got != set(wanted):
        errors.append(f"{ref} pin {num} is wired to {got}, should be {wanted}")
for net, p in LABELS:
    if key(p) not in ends or net not in ends[key(p)]:
        errors.append(f"label {net} at {p} is not on a {net} wire")
assert not errors, "\n".join(errors)


# ------------------------------------------------------------- build ---
def effects(size=1.27, justify=None, hide=False):
    e = ["effects", ["font", ["size", size, size]]]
    if justify and justify != "center":
        e.append(["justify"] + justify.split())
    if hide:
        e.append(["hide", "yes"])
    return e


def stroke(kind="default", width=0):
    return ["stroke", ["width", width], ["type", kind]]


items = []
lib_syms = {}


def instance(ref, lib_id, sym, value, x, y, rot, mir, fields, extra_props=()):
    lib_syms[lib_id] = sym
    inst = ["symbol", ["lib_id", Q(lib_id)], ["at", x, y, rot]]
    if mir:
        inst.append(["mirror", mir])
    is_power = ref.startswith("#")
    inst += [["unit", 1], ["exclude_from_sim", "no"],
             ["in_bom", "no" if is_power else "yes"], ["on_board", "no" if is_power else "yes"],
             ["dnp", "no"], ["uuid", Q(symbol_uuid(ref) if not is_power else uid("power", ref))]]
    props = {p[1]: p for p in find(sym, "property")}
    shown = {"Reference": not is_power, "Value": True}
    # Field text turns with the symbol: give turned symbols' fields 90 degrees
    # so they read horizontally. Centred text stays put when mirrored.
    ang = 90 if rot in (90, 270) else 0
    for k, v in [("Reference", ref), ("Value", value)] + list(extra_props):
        if fields.get(k) is not None:
            dx, dy = fields[k]
            eff = effects(hide=not shown.get(k, False))
            inst.append(["property", Q(k), Q(v), ["at", x + dx, y + dy, ang], eff])
        else:
            inst.append(["property", Q(k), Q(v), ["at", x, y, 0], effects(hide=True)])
    for p in pins_of(sym):
        inst.append(["pin", Q(p["number"]), ["uuid", Q(uid("pin", ref, p["number"]))]])
    inst.append(["instances", ["project", Q(PROJECT),
                 ["path", Q("/" + ROOT_UUID), ["reference", Q(ref)], ["unit", 1]]]])
    items.append(inst)


for ref, (lib_id, value, fpname, lcsc, (x, y), rot, mir, fields) in PARTS.items():
    sym = syms[ref]
    props = {p[1]: p[2] for p in find(sym, "property")}
    instance(ref, lib_id, sym, value, x, y, rot, mir, fields,
             [("Footprint", fpname), ("Datasheet", props.get("Datasheet", "")),
              ("Description", props.get("Description", "")), ("LCSC", lcsc)])

gnd = lib_symbol("power:GND")
for i, ((x, y), rot) in enumerate(GROUNDS):
    # Sideways grounds (between socket pins) go without their GND text.
    instance(f"#PWR{i + 1:02d}", "power:GND", gnd, "GND", x, y, rot, None,
             {"Value": (0, 3.81) if rot == 0 else None})
instance("#FLG01", "power:PWR_FLAG", lib_symbol("power:PWR_FLAG"), "PWR_FLAG",
         PWR_FLAG_AT[0], PWR_FLAG_AT[1], 270, None, {"Value": None})

for i, (net, a, b) in enumerate(segments):
    items.append(["wire", ["pts", ["xy", a[0], a[1]], ["xy", b[0], b[1]]], stroke(),
                  ["uuid", Q(uid("wire", net, str(a), str(b)))]])

# Junction dots where three or more things meet.
degree = {}
for net, a, b in segments:
    for p in (a, b):
        degree[p] = degree.get(p, 0) + 1
for k in [key(v) for v in pinpos.values()] + [key(p) for p, _r in GROUNDS] + [key(PWR_FLAG_AT)]:
    if k in degree:
        degree[k] += 1
for p, d in sorted(degree.items()):
    if d >= 3:
        items.append(["junction", ["at", p[0], p[1]], ["diameter", 0], ["color", 0, 0, 0, 0],
                      ["uuid", Q(uid("junction", str(p)))]])

for net, (x, y) in LABELS:
    items.append(["label", Q(net), ["at", x, y, 0], ["fields_autoplaced", "yes"],
                  effects(justify="left bottom"), ["uuid", Q(uid("label", net))]])

# Unused socket pins get no-connect flags.
wired = {key(p) for p in ends}
for (ref, num), pp in sorted(pinpos.items()):
    if key(pp) not in wired:
        items.append(["no_connect", ["at", pp[0], pp[1]], ["uuid", Q(uid("nc", ref, num))]])

# Notes and module outlines
NOTES = [
    ("Battery +", 22.86, RAIL - 1.27, 1.5),
    ("Switched + (Nano 5V, DFPlayer VCC)", 132.08, RAIL - 1.27, 1.5),
    ("Battery:\n3 x AA, 4.5 V,\nholder with switch", 15.24, 114.3, 1.27),
    ("Arduino Nano", NANO_X + 2.54, NANO_Y - 8.89, 2.0),
    ("DFPlayer Mini", DF_X + 4.445, DF_Y - 8.89, 2.0),
    ("USB", NANO_X + 8.89, NANO_Y - 3.175, 1.27),
    ("notch", DF_X + 8.255, DF_Y - 3.175, 1.27),
    ("Button: SW1 on the board,\nor one wired to J7", 45.72, 160.02, 1.27),
    ("Press: D1 pulls CTRL low, Q1 turns on and the Nano starts.\n"
     "The Nano sets HOLD (A0) high: Q2 keeps CTRL low.\n"
     "Song over: HOLD goes low, R2 turns Q1 off. Off, it draws almost nothing.\n"
     "D2 lets the Nano see the button on D3.", 76.2, 165.1, 1.27),
    ("Singing picture frame v2 - generated by pcb/generate_schematic.py", 15.24, 195.58, 1.27),
]
for i, (s, x, y, size) in enumerate(NOTES):
    items.append(["text", Q(s), ["exclude_from_sim", "no"], ["at", x, y, 0],
                  effects(size, "left bottom"), ["uuid", Q(uid("text", str(i)))]])
# The Nano's USB connector and the DFPlayer's notch, at the top end
for i, (x1, y1, x2, y2) in enumerate([(NANO_X + 6.35, NANO_Y - 6.35, NANO_X + 13.97, NANO_Y - 1.27),
                                      (DF_X + 6.35, DF_Y - 6.35, DF_X + 13.97, DF_Y - 1.27)]):
    items.append(["rectangle", ["start", x1, y1], ["end", x2, y2], stroke("dash"),
                  ["fill", ["type", "none"]], ["uuid", Q(uid("outline", str(i)))]])

sch = ["kicad_sch", ["version", "20250114"], ["generator", Q("generate_schematic.py")],
       ["generator_version", Q("9.0")], ["uuid", Q(ROOT_UUID)], ["paper", Q("A4")],
       ["title_block", ["title", Q("Singing picture frame v2")],
        ["comment", 1, Q("Soft-power latch, AO3401A high-side switch")]],
       ["lib_symbols"] + list(lib_syms.values())]
sch += items
sch += [["sheet_instances", ["path", Q("/"), ["page", Q("1")]]], ["embedded_fonts", "no"]]

with open(OUT, "w") as f:
    f.write(dump(sch) + "\n")

lib = ["kicad_symbol_lib", ["version", "20241209"], ["generator", Q("generate_schematic.py")],
       ["generator_version", Q("9.0")]] + list(OWN.values())
with open(LIB_OUT, "w") as f:
    f.write(dump(lib) + "\n")
with open(os.path.join(HERE, "sym-lib-table"), "w") as f:
    f.write('(sym_lib_table\n\t(version 7)\n\t(lib (name "singing_frame")(type "KiCad")'
            '(uri "${KIPRJMOD}/singing_frame.kicad_sym")(options "")'
            '(descr "Nano and DFPlayer socket rows"))\n)\n')
print("wrote", OUT, f"({len(segments)} wires)")
