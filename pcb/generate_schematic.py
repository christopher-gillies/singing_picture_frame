"""Generate the version 2 schematic (KiCad 9) for the singing picture frame.

Usage:  python3 pcb/generate_schematic.py
Writes pcb/singing_frame.kicad_sch, plus the project's own symbol library
(pcb/singing_frame.kicad_sym, for the Nano and DFPlayer sockets) and
pcb/sym-lib-table.

The circuit here is written out separately from pcb/generate_pcb.py, from
the version 2 circuit (docs/v2/soft-power-latch.pdf, with Q1 an AO3401A
MOSFET), so that KiCad can compare the two:

    kicad-cli pcb drc --schematic-parity pcb/singing_frame.kicad_pcb

Every pin connects to a net label rather than a drawn wire: pins with the
same label are connected.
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
            stack[-1].append(Q(re.sub(r'\\(.)', r'\1', t[1:-1])))
        else:
            stack[-1].append(t)
    return stack[0][0]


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


def fmt(v):
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if s == "-0" else s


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
    sym = next(s for s in find(_libs[lib], "symbol") if s[1] == name)
    sym = copy.deepcopy(sym)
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


def row_symbol(name, pins, descr):
    """A single row of socket pins, named, on the left side."""
    n = len(pins)
    body = [["rectangle", ["start", -1.27, 1.27], ["end", 12.7, -(n - 1) * 2.54 - 1.27],
             ["stroke", ["width", 0.254], ["type", "default"]], ["fill", ["type", "background"]]]]
    pin_items = []
    for i, pname in enumerate(pins):
        pin_items.append(
            ["pin", "passive", "line", ["at", -5.08, -i * 2.54, 0], ["length", 3.81],
             ["name", Q(pname), ["effects", ["font", ["size", 1.27, 1.27]]]],
             ["number", Q(str(i + 1)), ["effects", ["font", ["size", 1.27, 1.27]]]]])

    def prop(k, v, x, y, hide=False):
        eff = ["effects", ["font", ["size", 1.27, 1.27]], ["justify", "left"]]
        if hide:
            eff.append(["hide", "yes"])
        return ["property", Q(k), Q(v), ["at", x, y, 0], eff]

    return ["symbol", Q(name), ["pin_names", ["offset", 1.016]],
            ["exclude_from_sim", "no"], ["in_bom", "yes"], ["on_board", "yes"],
            prop("Reference", "J", -1.27, 3.81), prop("Value", name, -1.27, -n * 2.54 - 1.27),
            prop("Footprint", "", 0, 0, True), prop("Datasheet", "", 0, 0, True),
            prop("Description", descr, 0, 0, True),
            ["symbol", Q(name + "_0_1")] + body,
            ["symbol", Q(name + "_1_1")] + pin_items,
            ["embedded_fonts", "no"]]


# Pin orders: Arduino Nano datasheet (A000005), USB end first; DFPlayer
# datasheet table 2.2 (pins 1-8 one row, 9-16 the other, numbered round).
NANO_D = ["D12", "D11", "D10", "D9", "D8", "D7", "D6", "D5", "D4", "D3",
          "D2", "GND", "RST", "RX0", "TX1"]
NANO_A = ["D13", "3V3", "REF", "A0", "A1", "A2", "A3", "A4", "A5", "A6",
          "A7", "5V", "RST", "GND", "VIN"]
DF_MAIN = ["VCC", "RX", "TX", "DAC_R", "DAC_L", "SPK2", "GND", "SPK1"]
DF_SIDE = ["BUSY", "USB-", "USB+", "ADKEY2", "ADKEY1", "IO2", "GND", "IO1"]

OWN = {
    "Nano_D_Row": row_symbol("Nano_D_Row", NANO_D, "Arduino Nano, D-pin row (socket)"),
    "Nano_A_Row": row_symbol("Nano_A_Row", NANO_A, "Arduino Nano, A-pin row (socket)"),
    "DFPlayer_Main_Row": row_symbol("DFPlayer_Main_Row", DF_MAIN,
                                    "DFPlayer Mini, pins 1-8 (socket)"),
    "DFPlayer_Side_Row": row_symbol("DFPlayer_Side_Row", DF_SIDE,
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
            out.append({"x": float(at[1]), "y": float(at[2]), "ang": int(float(at[3])),
                        "name": find(p, "name")[0][1], "number": find(p, "number")[0][1]})
    return out


# --------------------------------------------------------------- parts ---
# (ref, lib_id, value, footprint, LCSC, x, y)  -- values and footprints
# must match the board's for the comparison to pass.
PARTS = [
    ("J6", "Connector:Screw_Terminal_01x02", "Battery 4.5V",
     "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2_1x02_P5.00mm_Horizontal",
     "C474881", 35.56, 60.96),
    ("Q1", "Transistor_FET:AO3401A", "AO3401A", "Package_TO_SOT_SMD:SOT-23",
     "C15127", 76.2, 55.88),
    ("R2", "Device:R", "100k", "Resistor_SMD:R_0805_2012Metric", "C149504", 55.88, 76.2),
    ("Q2", "Transistor_BJT:MMBT3904", "MMBT3904", "Package_TO_SOT_SMD:SOT-23",
     "C20526", 76.2, 96.52),
    ("R3", "Device:R", "10k", "Resistor_SMD:R_0805_2012Metric", "C17414", 45.72, 101.6),
    ("R4", "Device:R", "100k", "Resistor_SMD:R_0805_2012Metric", "C149504", 63.5, 101.6),
    ("D1", "Device:D", "1N4148W", "Diode_SMD:D_SOD-123", "C81598", 101.6, 76.2),
    ("C1", "Device:C_Polarized", "470uF 16V", "Capacitor_SMD:CP_Elec_8x10",
     "C2858857", 116.84, 55.88),
    ("SW1", "Switch:SW_Push", "B3F-4055", "Button_Switch_THT:SW_PUSH-12mm",
     "C84931", 38.1, 154.94),
    ("J7", "Connector_Generic:Conn_01x02", "Button",
     "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical", "C32713268",
     76.2, 152.4),
    ("D2", "Device:D", "1N4148W", "Diode_SMD:D_SOD-123", "C81598", 114.3, 157.48),
    ("J1", "singing_frame:Nano_D_Row", "Nano D-row 1x15 F",
     "Connector_PinSocket_2.54mm:PinSocket_1x15_P2.54mm_Vertical", "C22373901",
     160.02, 45.72),
    ("J2", "singing_frame:Nano_A_Row", "Nano A-row 1x15 F",
     "Connector_PinSocket_2.54mm:PinSocket_1x15_P2.54mm_Vertical", "C22373901",
     160.02, 109.22),
    ("J3", "singing_frame:DFPlayer_Main_Row", "DFPlayer 1x8 F",
     "Connector_PinSocket_2.54mm:PinSocket_1x08_P2.54mm_Vertical", "C22373894",
     228.6, 45.72),
    ("J4", "singing_frame:DFPlayer_Side_Row", "DFPlayer 1x8 F",
     "Connector_PinSocket_2.54mm:PinSocket_1x08_P2.54mm_Vertical", "C22373894",
     228.6, 83.82),
    ("R5", "Device:R", "1k", "Resistor_SMD:R_0805_2012Metric", "C17513", 264.16, 55.88),
    ("J5", "Connector_Generic:Conn_01x02", "Speaker",
     "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical", "C32713268",
     241.3, 139.7),
]

# Which pins share a net. Pins are named by symbol pin name or number.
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

NOTES = [
    ("Battery and soft-power latch", 17.78, 38.1),
    ("Press: D1 pulls CTRL low, Q1 turns on.\n"
     "The Nano then sets HOLD (A0) high: Q2 holds CTRL low.\n"
     "Nano sets HOLD low: R2 turns Q1 off. Off, it draws almost nothing.", 17.78, 128.27),
    ("Push button (SW1 on the board, J7 for an external one)", 17.78, 142.24),
    ("D2 lets the Nano read the button on D3", 17.78, 170.18),
    ("Arduino Nano (plugs into J1 + J2)", 147.32, 38.1),
    ("DFPlayer Mini (plugs into J3 + J4)", 215.9, 38.1),
    ("Speaker", 215.9, 129.54),
    ("R5: 1k in series with the DFPlayer's RX", 238.76, 76.2),
    ("Singing picture frame v2 - generated by pcb/generate_schematic.py", 17.78, 195.58),
]
BOXES = [(12.7, 33.02, 137.16, 132.08), (12.7, 137.16, 137.16, 175.26),
         (142.24, 33.02, 205.74, 152.4), (210.82, 33.02, 284.48, 116.84),
         (210.82, 121.92, 284.48, 157.48)]


# ------------------------------------------------------------- build ---
def effects(size=1.27, justify=None, hide=False):
    e = ["effects", ["font", ["size", size, size]]]
    if justify:
        e.append(["justify"] + justify.split())
    if hide:
        e.append(["hide", "yes"])
    return e


def stroke(kind="default"):
    return ["stroke", ["width", 0], ["type", kind]]


def snap(v):
    return round(v / 1.27) * 1.27


items = []
lib_syms = {}
placed = {}          # ref -> {pin number -> (x, y, outward)}
pin_number = {}      # ref -> {pin name or number -> pin number}
OUTWARD = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}  # screen coords

for ref, lib_id, value, fpname, lcsc, x, y in PARTS:
    x, y = snap(x), snap(y)
    sym = get_symbol(lib_id)
    lib_syms[lib_id] = sym
    props = {p[1]: p for p in find(sym, "property")}
    fields = {"Reference": ref, "Value": value, "Footprint": fpname,
              "Datasheet": props.get("Datasheet", [0, 0, ""])[2],
              "Description": props.get("Description", [0, 0, ""])[2],
              "LCSC": lcsc}
    inst = ["symbol", ["lib_id", Q(lib_id)], ["at", x, y, 0], ["unit", 1],
            ["exclude_from_sim", "no"], ["in_bom", "yes"], ["on_board", "yes"],
            ["dnp", "no"], ["uuid", Q(symbol_uuid(ref))]]
    for k, v in fields.items():
        if k in props:
            at = find(props[k], "at")[0]
            px, py, pang = x + float(at[1]), y - float(at[2]), float(at[3]) if len(at) > 3 else 0
            eff = find(props[k], "effects")[0]
            eff = copy.deepcopy(eff)
            hidden = any(c == ["hide", "yes"] or c == "hide" for c in eff)
        else:
            px, py, pang, hidden = x, y, 0, True
            eff = effects()
        if k in ("Footprint", "Datasheet", "Description", "LCSC"):
            hidden = True
        eff = [c for c in eff if c != "hide" and c != ["hide", "yes"]]
        if hidden:
            eff.append(["hide", "yes"])
        inst.append(["property", Q(k), Q(v), ["at", px, py, pang], eff])
    pins = pins_of(sym)
    for p in pins:
        inst.append(["pin", Q(p["number"]), ["uuid", Q(uid("pin", ref, p["number"]))]])
    inst.append(["instances", ["project", Q(PROJECT),
                 ["path", Q("/" + ROOT_UUID), ["reference", Q(ref)], ["unit", 1]]]])
    items.append(inst)
    placed[ref] = {p["number"]: (x + p["x"], y - p["y"], OUTWARD[p["ang"]]) for p in pins}
    names = [p["name"] for p in pins]
    pin_number[ref] = {p["number"]: p["number"] for p in pins}
    pin_number[ref].update({p["name"]: p["number"] for p in pins if names.count(p["name"]) == 1})

used = set()
for netname, members in NETS.items():
    for ref, pin in members:
        key = pin_number[ref][pin]
        px, py, (dx, dy) = placed[ref][key]
        assert (ref, key) not in used, (ref, pin)
        used.add((ref, key))
        ex, ey = px + dx * 2.54, py + dy * 2.54
        items.append(["wire", ["pts", ["xy", px, py], ["xy", ex, ey]], stroke(),
                      ["uuid", Q(uid("wire", ref, key))]])
        ang = {(-1, 0): 180, (1, 0): 0, (0, 1): 270, (0, -1): 90}[(dx, dy)]
        just = "right" if ang in (180, 270) else "left"
        items.append(["global_label", Q(netname), ["shape", "passive"], ["at", ex, ey, ang],
                      ["fields_autoplaced", "yes"], effects(justify=just),
                      ["uuid", Q(uid("label", ref, key))],
                      ["property", Q("Intersheetrefs"), Q("${INTERSHEET_REFS}"),
                       ["at", ex, ey, 0], effects(hide=True)]])

# Unused socket pins get no-connect flags.
for ref, lib_id, *_ in PARTS:
    for p in pins_of(lib_syms[lib_id]):
        if (ref, p["number"]) not in used:
            px, py, _o = placed[ref][p["number"]]
            items.append(["no_connect", ["at", px, py], ["uuid", Q(uid("nc", ref, p["number"]))]])

for i, (s, x, y) in enumerate(NOTES):
    size = 2.0 if "\n" not in s and i in (0, 2, 4, 5, 6) else 1.27
    items.append(["text", Q(s), ["exclude_from_sim", "no"], ["at", x, y, 0],
                  effects(size, "left bottom"), ["uuid", Q(uid("text", str(i)))]])
for i, (x1, y1, x2, y2) in enumerate(BOXES):
    items.append(["rectangle", ["start", x1, y1], ["end", x2, y2], stroke("dash"),
                  ["fill", ["type", "none"]], ["uuid", Q(uid("box", str(i)))]])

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
print("wrote", OUT)
