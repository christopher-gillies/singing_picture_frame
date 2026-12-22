"""Generate the version 2 PCB (KiCad 9) for the singing picture frame.

Usage:  python3 pcb/generate_pcb.py
Writes pcb/singing_frame.kicad_pcb and pcb/singing_frame.kicad_pro.
The matching schematic comes from pcb/generate_schematic.py; compare them with
    kicad-cli pcb drc --schematic-parity pcb/singing_frame.kicad_pcb

Circuit: version 2 soft-power latch, with Q1 an AO3401A P-channel MOSFET
(the upgrade suggested in docs/v2/soft-power-latch.pdf) in place of the
S8550, so R1 is gone. Nano and DFPlayer plug into female headers.

Coordinates are in mm, origin at the board's top-left corner, y down.
"""
import os
import uuid

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "singing_frame.kicad_pcb")
FPLIB = "/usr/share/kicad/footprints/"

W, H = 84.0, 56.0
SIGNAL, POWER = 0.4, 0.8


def symbol_path(ref):
    """Link a footprint to its symbol in singing_frame.kicad_sch: the same
    stable UUID that pcb/generate_schematic.py gives the symbol."""
    ns = uuid.UUID("6f1d3c2a-6b8e-4c1e-9a55-5f0c1a2b3c4d")
    return pcbnew.KIID_PATH("/" + str(uuid.uuid5(ns, "symbol/" + ref)))


def mm(x, y):
    """A KiCad point from x and y in millimetres."""
    return pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))


board = pcbnew.BOARD()
ds = board.GetDesignSettings()
ds.SetCopperLayerCount(2)

nets = {}


def net(name):
    """Board net for a circuit net. Named as KiCad names them from the
    schematic: "/CTRL" for a net label on the sheet; GND (a power symbol) and
    unconnected-(...) pins as they are."""
    if name != "GND" and not name.startswith("unconnected-("):
        name = "/" + name
    if name not in nets:
        n = pcbnew.NETINFO_ITEM(board, name)
        board.Add(n)
        nets[name] = n
    return nets[name]


# ---------------------------------------------------------------- parts ---
# (ref, value, lib, footprint, lcsc, x, y, rotation, {pad: net})
# For the headers, (x, y) is pin 1 and rotation turns the row.
NANO_D = ["D12", "D11", "D10", "D9", "D8", "D7", "D6", "D5", "D4", "D3",
          "D2", "GND", "RST", "RX0", "TX1"]            # USB end first
NANO_A = ["D13", "3V3", "REF", "A0", "A1", "A2", "A3", "A4", "A5", "A6",
          "A7", "5V", "RST", "GND", "VIN"]
# Pin order from DFRobot's datasheet (table 2.2): pin 6 is SPK2, pin 8 SPK1.
DF_MAIN = ["VCC", "RX", "TX", "DAC_R", "DAC_L", "SPK2", "GND", "SPK1"]
DF_SIDE = ["BUSY", "USB-", "USB+", "ADKEY2", "ADKEY1", "IO2", "GND", "IO1"]

NANO_X0, NANO_YD, NANO_YA = 8.0, 11.0, 11.0 + 15.24
# DFPlayer rows are 710 mil (18.03 mm) apart, per DFRobot's dimension drawing
# and the MP3-TF-16P size figure in its datasheet; not a 0.1 in multiple.
DF_X0, DF_YTOP, DF_YBOT = 56.0, 10.0, 10.0 + 18.034

nano_d_nets = {"D11": "D11", "D10": "D10", "D3": "D3", "GND": "GND"}
nano_a_nets = {"A0": "HOLD", "5V": "VSW", "GND": "GND"}
df_main_nets = {"VCC": "VSW", "RX": "DF_RX", "TX": "D10", "SPK1": "SPK1",
                "GND": "GND", "SPK2": "SPK2"}
df_side_nets = {"GND": "GND"}


def pinmap(ref, names, netmap):
    """Pad number -> net. Unused pins get KiCad's own name for a pin with
    nothing connected, as the schematic gives them."""
    return {str(i + 1): netmap.get(n, f"unconnected-({ref}-{n}-Pad{i + 1})")
            for i, n in enumerate(names)}


PARTS = [
    # Nano sockets: rows run along +x, USB end at the left board edge
    ("J1", "Nano D-row 1x15 F", "Connector_PinSocket_2.54mm",
     "PinSocket_1x15_P2.54mm_Vertical", "C22373901",
     NANO_X0, NANO_YD, 90, pinmap("J1", NANO_D, nano_d_nets)),
    ("J2", "Nano A-row 1x15 F", "Connector_PinSocket_2.54mm",
     "PinSocket_1x15_P2.54mm_Vertical", "C22373901",
     NANO_X0, NANO_YA, 90, pinmap("J2", NANO_A, nano_a_nets)),
    # DFPlayer sockets: VCC..SPK1 row at the bottom, notch to the left
    ("J3", "DFPlayer 1x8 F", "Connector_PinSocket_2.54mm",
     "PinSocket_1x08_P2.54mm_Vertical", "C22373894",
     DF_X0, DF_YBOT, 90, pinmap("J3", DF_MAIN, df_main_nets)),
    ("J4", "DFPlayer 1x8 F", "Connector_PinSocket_2.54mm",
     "PinSocket_1x08_P2.54mm_Vertical", "C22373894",
     DF_X0, DF_YTOP, 90, pinmap("J4", DF_SIDE, df_side_nets)),
    # Speaker and button headers
    ("J5", "Speaker", "Connector_PinHeader_2.54mm",
     "PinHeader_1x02_P2.54mm_Vertical", "C32713268",
     68.7, 33.0, 90, {"1": "SPK2", "2": "SPK1"}),
    # JST PH socket in parallel with J5, for a speaker with a PH 2.0 mm plug.
    # Pins run down the board (pin 1 at the top); turned so the wall's
    # slot, where the plug's wires leave, faces the right-hand board edge.
    ("J8", "Speaker (JST PH)", "Connector_JST", "JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical",
     "C131337", 78.0, 33.0, 270, {"1": "SPK2", "2": "SPK1"}),
    ("J7", "Button", "Connector_PinHeader_2.54mm",
     "PinHeader_1x02_P2.54mm_Vertical", "C32713268",
     55.5, 42.0, 0, {"1": "BTN", "2": "GND"}),
    # Battery screw terminal (KF301-5.0-2P, same footprint as Phoenix MKDS 1.5)
    ("J6", "Battery 4.5V", "TerminalBlock_Phoenix",
     "TerminalBlock_Phoenix_MKDS-1,5-2_1x02_P5.00mm_Horizontal", "C474881",
     16.0, 50.0, 180, {"1": "BAT+", "2": "GND"}),
    # Push button, in parallel with J7
    ("SW1", "B3F-4055", "Button_Switch_THT", "SW_PUSH-12mm", "C84931",
     60.0, 42.0, 0, {"1": "BTN", "2": "GND"}),
    # Latch
    ("Q1", "AO3401A", "Package_TO_SOT_SMD", "SOT-23", "C15127",
     22.0, 40.0, 0, {"1": "CTRL", "2": "BAT+", "3": "VSW"}),
    ("Q2", "MMBT3904", "Package_TO_SOT_SMD", "SOT-23", "C20526",
     17.0, 34.0, 0, {"1": "Q2B", "2": "GND", "3": "CTRL"}),
    ("R2", "100k", "Resistor_SMD", "R_0805_2012Metric", "C149504",
     18.5, 40.0, 90, {"1": "BAT+", "2": "CTRL"}),
    ("R3", "10k", "Resistor_SMD", "R_0805_2012Metric", "C17414",
     15.62, 30.5, 270, {"1": "HOLD", "2": "Q2B"}),
    ("R4", "100k", "Resistor_SMD", "R_0805_2012Metric", "C149504",
     12.6, 33.05, 0, {"1": "GND", "2": "Q2B"}),
    ("D1", "1N4148W", "Diode_SMD", "D_SOD-123", "C81598",
     24.0, 36.5, 180, {"1": "BTN", "2": "CTRL"}),
    ("D2", "1N4148W", "Diode_SMD", "D_SOD-123", "C81598",
     51.0, 38.0, 180, {"1": "BTN", "2": "D3"}),
    ("R5", "1k", "Resistor_SMD", "R_0805_2012Metric", "C17513",
     51.4, 20.0, 270, {"1": "D11", "2": "DF_RX"}),
    ("C1", "470uF 16V", "Capacitor_SMD", "CP_Elec_8x10", "C2858857",
     36.0, 46.0, 0, {"1": "VSW", "2": "GND"}),
]

# Pin-1-anchored parts: place so that pad "1" lands exactly on (x, y).
ANCHOR_PIN1 = {"J1", "J2", "J3", "J4", "J5", "J7", "J8", "J6", "SW1"}

# Where each reference label goes (None hides it; the board has its own labels).
REF_POS = {"J1": None, "J2": None, "J3": None, "J4": None, "J5": None,
           "J6": None, "J7": None, "J8": None, "SW1": (58.2, 50.2),
           "R3": (13.6, 29.6), "R4": (12.6, 34.7), "Q2": (19.9, 33.2),
           "R2": (16.5, 40.0), "Q1": (22.0, 43.2), "D1": (24.0, 35.0),
           "D2": (51.0, 39.7), "R5": (53.3, 20.0)}

footprints = {}
for ref, value, lib, name, lcsc, x, y, rot, padnets in PARTS:
    fp = pcbnew.FootprintLoad(FPLIB + lib + ".pretty", name)
    assert fp is not None, name
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.SetPath(symbol_path(ref))
    fp.SetSheetname("Root")
    fp.SetSheetfile("singing_frame.kicad_sch")
    fp.SetReference(ref)
    fp.SetValue(value)
    fp.SetOrientationDegrees(rot)
    fp.SetPosition(mm(x, y))
    if ref in ANCHOR_PIN1:
        p1 = next(p for p in fp.Pads() if p.GetNumber() == "1")
        d = p1.GetPosition() - fp.GetPosition()
        fp.SetPosition(mm(x, y) - d)
    fp.SetField("LCSC", lcsc)
    fp.GetFieldByName("LCSC").SetVisible(False)
    fp.Reference().SetTextSize(mm(0.8, 0.8))
    fp.Reference().SetTextThickness(pcbnew.FromMM(0.12))
    if ref in REF_POS:
        if REF_POS[ref] is None:
            fp.Reference().SetVisible(False)
        else:
            fp.Reference().SetPosition(mm(*REF_POS[ref]))
            fp.Reference().SetTextAngleDegrees(0)
    for p in fp.Pads():
        if p.GetNumber() in padnets:
            p.SetNet(net(padnets[p.GetNumber()]))
    if ref == "SW1":
        # KiCad has no 12 mm button model: scale the 6 mm one (preview only).
        m = fp.Models()[0]
        m.m_Filename = "${KICAD9_3DMODEL_DIR}/Button_Switch_THT.3dshapes/SW_PUSH_6mm_H7.3mm.step"
        m.m_Scale = pcbnew.VECTOR3D(2.0, 2.0, 1.0)
        m.m_Offset = pcbnew.VECTOR3D(-0.25, 2.0, 0.0)
    board.Add(fp)
    footprints[ref] = fp


def pad_xy(ref, num):
    """Position in mm of pad num on part ref."""
    p = next(p for p in footprints[ref].Pads() if p.GetNumber() == str(num))
    v = p.GetPosition()
    return round(pcbnew.ToMM(v.x), 2), round(pcbnew.ToMM(v.y), 2)


# Sanity-check the header orientations.
assert pad_xy("J1", 2) == (NANO_X0 + 2.54, NANO_YD), pad_xy("J1", 2)
assert pad_xy("J3", 2) == (DF_X0 + 2.54, round(DF_YBOT, 2)), pad_xy("J3", 2)

# ------------------------------------------------------------- outline ---
def edge(x1, y1, x2, y2):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(mm(x1, y1))
    s.SetEnd(mm(x2, y2))
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(pcbnew.FromMM(0.1))
    board.Add(s)


R = 3.0  # corner radius
edge(R, 0, W - R, 0)
edge(W, R, W, H - R)
edge(W - R, H, R, H)
edge(0, H - R, 0, R)
for cx, cy, a in [(R, R, 180), (W - R, R, 270), (W - R, H - R, 0), (R, H - R, 90)]:
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_ARC)
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(pcbnew.FromMM(0.1))
    s.SetCenter(mm(cx, cy))
    import math
    s.SetStart(mm(cx + R * math.cos(math.radians(a)), cy + R * math.sin(math.radians(a))))
    s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(90, pcbnew.DEGREES_T))
    board.Add(s)

for i, (x, y) in enumerate([(3.5, 3.5), (W - 3.5, 3.5), (3.5, H - 3.5), (W - 3.5, H - 3.5)]):
    fp = pcbnew.FootprintLoad(FPLIB + "MountingHole.pretty", "MountingHole_3.2mm_M3")
    fp.SetFPID(pcbnew.LIB_ID("MountingHole", "MountingHole_3.2mm_M3"))
    fp.SetBoardOnly(True)       # not in the schematic
    fp.SetReference(f"H{i + 1}")
    fp.SetPosition(mm(x, y))
    fp.Reference().SetVisible(False)
    board.Add(fp)

# -------------------------------------------------------------- tracks ---
def track(points, netname, width=SIGNAL, layer=pcbnew.F_Cu):
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(mm(x1, y1))
        t.SetEnd(mm(x2, y2))
        t.SetWidth(pcbnew.FromMM(width))
        t.SetLayer(layer)
        t.SetNet(net(netname))
        board.Add(t)


def via(x, y, netname):
    """Add a via (0.8 mm wide, 0.4 mm hole) on the named net."""
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(mm(x, y))
    v.SetDrill(pcbnew.FromMM(0.4))
    v.SetWidth(pcbnew.F_Cu, pcbnew.FromMM(0.8))
    v.SetNet(net(netname))
    board.Add(v)


B = pcbnew.B_Cu
P = pad_xy

# Nano D11 -> R5 -> DFPlayer RX; Nano D10 -> DFPlayer TX; Nano D3 -> D2
d11, d10, d3 = P("J1", 2), P("J1", 3), P("J1", 10)
track([d11, (d11[0], 5.5), (51.4, 5.5), P("R5", 1)], "D11")
track([P("R5", 2), (51.4, 30.4), (P("J3", 2)[0], 30.4), P("J3", 2)], "DF_RX")
track([d10, (d10[0], 6.7), (50.2, 6.7), (50.2, 31.6), (P("J3", 3)[0], 31.6), P("J3", 3)], "D10")
track([d3, (d3[0], 7.9), (49.0, 7.9), (49.0, P("D2", 2)[1]), P("D2", 2)], "D3")

# Hold: Nano A0 -> R3 -> Q2 base, R4 to GND
a0 = P("J2", 4)
track([a0, P("R3", 1)], "HOLD")
track([P("R3", 2), (P("R3", 2)[0], P("Q2", 1)[1]), P("Q2", 1)], "Q2B")
track([P("R4", 2), (P("R3", 2)[0], P("Q2", 1)[1])], "Q2B")

# Control wire: Q2 collector, R2, Q1 gate, D1 anode
q2c, r2c, q1g, d1a = P("Q2", 3), P("R2", 2), P("Q1", 1), P("D1", 2)
track([q2c, (r2c[0], q2c[1]), r2c], "CTRL")
track([r2c, q1g], "CTRL")
track([d1a, (r2c[0], d1a[1])], "CTRL")

# Battery +: terminal -> R2 and Q1 source
bat = P("J6", 1)
track([bat, (bat[0], 42.6), (P("R2", 1)[0], 42.6), P("R2", 1)], "BAT+", POWER)
track([P("R2", 1), P("Q1", 2)], "BAT+", POWER)

# Switched +: Q1 drain -> C1+, Nano 5V, DFPlayer VCC
q1d, c1p, n5v, dfv = P("Q1", 3), P("C1", 1), P("J2", 12), P("J3", 1)
track([q1d, (29.0, q1d[1]), (29.0, c1p[1]), c1p], "VSW", POWER)
track([(29.0, q1d[1]), (29.0, 31.0), (n5v[0], 31.0), n5v], "VSW", POWER)
track([n5v, (n5v[0], 33.0), (dfv[0], 33.0), dfv], "VSW", POWER, B)

# Button: D1 cathode -> (bottom layer) -> D2 cathode, J7, SW1
d1k = P("D1", 1)
via(26.9, d1k[1], "BTN")
track([d1k, (26.9, d1k[1])], "BTN")
track([(26.9, d1k[1]), (55.5, d1k[1])], "BTN", SIGNAL, B)
via(55.5, d1k[1], "BTN")
d2k = P("D2", 1)
track([(55.5, d1k[1]), (55.5, d2k[1])], "BTN")
track([d2k, (55.5, d2k[1]), P("J7", 1), P("SW1", 1)], "BTN")
track([P("SW1", 1), (72.5, 42.0)], "BTN", SIGNAL, B)  # the switch's other pin 1

# Speaker
s1, s2 = P("J3", 6), P("J3", 8)
track([s1, P("J5", 1)], "SPK2")
track([s2, (s2[0], 30.6), P("J5", 2)[0:1] + (30.6,), P("J5", 2)], "SPK1")
# J8 (JST PH) in parallel: SPK1 on top, SPK2 underneath so they can cross
j5a, j5b, j8a, j8b = P("J5", 1), P("J5", 2), P("J8", 1), P("J8", 2)
track([j5b, (j5b[0], j8b[1]), j8b], "SPK1")
track([j5a, (j5a[0], 31.4), (j8a[0], 31.4), j8a], "SPK2", SIGNAL, B)

# ------------------------------------------------------- ground pours ---
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(net("GND"))
    z.SetLocalClearance(pcbnew.FromMM(0.3))
    z.SetMinThickness(pcbnew.FromMM(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    o = z.Outline()
    o.NewOutline()
    for x, y in [(0, 0), (W, 0), (W, H), (0, H)]:
        o.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
    board.Add(z)

# Stitching vias to tie the two ground pours together
for x, y in [(8, 31), (24, 31), (44, 40), (44, 52), (62, 33.5), (79, 20), (79, 38),
             (46, 4.5), (26, 52), (6, 40), (8, 5), (66, 52), (40, 40)]:
    via(x, y, "GND")

# ------------------------------------------------------------- silkscreen ---
def text(s, x, y, size=1.0, layer=pcbnew.F_SilkS, rot=0):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(mm(x, y))
    t.SetLayer(layer)
    t.SetTextSize(mm(size, size))
    t.SetTextThickness(pcbnew.FromMM(size * 0.15))
    t.SetTextAngleDegrees(rot)
    board.Add(t)


def box(x1, y1, x2, y2, layer=pcbnew.F_SilkS):
    """Draw a rectangle outline, on the front silkscreen by default."""
    for a, b in [((x1, y1), (x2, y1)), ((x2, y1), (x2, y2)), ((x2, y2), (x1, y2)), ((x1, y2), (x1, y1))]:
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(mm(*a))
        s.SetEnd(mm(*b))
        s.SetLayer(layer)
        s.SetWidth(pcbnew.FromMM(0.15))
        board.Add(s)


# Module outlines so it's obvious which way they plug in
text("ARDUINO NANO", 26, 15.5, 1.5)
text("USB", 7.0, 18.6, 1.0, rot=90)
text("<- USB", 26, 21.0, 1.2)
# DFPlayer: module-sized outline with its notch on the left, VCC at pin 1,
# and an arrow to the SD card slot on the right.
DF_L, DF_R, DF_T, DF_B = 53.9, 76.0, 8.0, 29.8
DF_MID = (DF_T + DF_B) / 2
NOTCH = 1.6
for a, b in [((DF_L, DF_T), (DF_R, DF_T)), ((DF_R, DF_T), (DF_R, DF_B)),
             ((DF_R, DF_B), (DF_L, DF_B)), ((DF_L, DF_B), (DF_L, DF_MID + NOTCH)),
             ((DF_L, DF_MID - NOTCH), (DF_L, DF_T))]:
    seg = pcbnew.PCB_SHAPE(board)
    seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
    seg.SetStart(mm(*a))
    seg.SetEnd(mm(*b))
    seg.SetLayer(pcbnew.F_SilkS)
    seg.SetWidth(pcbnew.FromMM(0.2))
    board.Add(seg)
notch = pcbnew.PCB_SHAPE(board)
notch.SetShape(pcbnew.SHAPE_T_ARC)
notch.SetLayer(pcbnew.F_SilkS)
notch.SetWidth(pcbnew.FromMM(0.2))
notch.SetCenter(mm(DF_L, DF_MID))
notch.SetStart(mm(DF_L, DF_MID - NOTCH))
notch.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(-180, pcbnew.DEGREES_T))
board.Add(notch)
text("DFPLAYER MINI", 65.0, 15.6, 1.4)
text("notch this side", 60.2, 18.9, 0.8)
text("SD card ->", 70.0, 21.2, 0.9)
text("VCC", P("J3", 1)[0], DF_B + 1.0, 0.8)
text("SPEAKER", 69.97, 36.0, 0.9)
text("SPEAKER", 82.0, 34.0, 0.9, rot=90)          # beside J8
text("BUTTON", 55.5, 47.6, 0.9)
text("+", P("J6", 1)[0], 43.0, 1.5)
text("-", P("J6", 2)[0], 43.0, 1.5)
text("BATTERY", 13.5, 41.2, 0.9)
text("Singing picture frame v2", 66, 54.0, 1.0)

# Save, then reload to fill the ground pours (filling a board built in
# memory crashes pcbnew).
pcbnew.SaveBoard(OUT, board)
filled = pcbnew.LoadBoard(OUT)
pcbnew.ZONE_FILLER(filled).Fill(filled.Zones())
pcbnew.SaveBoard(OUT, filled)
print("wrote", OUT)
for ref in ("J6", "J5", "J7", "J8", "SW1"):
    print(ref, [pad_xy(ref, n) for n in (1, 2)])
