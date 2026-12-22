"""Export JLCPCB fabrication and assembly files, plus 3D renders.

Usage:  python3 pcb/export_jlcpcb.py      (after pcb/generate_pcb.py)

Writes to pcb/jlcpcb/:
  singing_frame_gerbers.zip   upload this as the PCB
  bom.csv                     assembly parts list (with LCSC part numbers)
  cpl.csv                     assembly placement (pick-and-place) file
and renders (3D views, the schematics as PNG and PDF, and actual_size.pdf,
a 1:1 print of the board) to docs/pcb/.
"""
import csv
import os
import shutil
import subprocess
import tempfile
from collections import defaultdict

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BOARD = os.path.join(HERE, "singing_frame.kicad_pcb")
OUT = os.path.join(HERE, "jlcpcb")
RENDERS = os.path.join(ROOT, "docs", "pcb")

LAYERS = "F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts"


def run(*args):
    """Run kicad-cli with these arguments; stop if it fails."""
    subprocess.run(["kicad-cli", *args], check=True, stdout=subprocess.DEVNULL)


os.makedirs(OUT, exist_ok=True)
os.makedirs(RENDERS, exist_ok=True)

# Gerbers and drill files, zipped together
with tempfile.TemporaryDirectory() as tmp:
    run("pcb", "export", "gerbers", "--layers", LAYERS, "--no-protel-ext",
        "-o", tmp + "/", BOARD)
    # Separate PTH and NPTH files (the 3.2 mm mounting holes are NPTH), as
    # JLCPCB's KiCad guide asks.
    run("pcb", "export", "drill", "--format", "excellon", "--drill-origin", "absolute",
        "--excellon-units", "mm", "--excellon-separate-th",
        "--generate-map", "--map-format", "gerberx2",
        "-o", tmp + "/", BOARD)
    zip_base = os.path.join(OUT, "singing_frame_gerbers")
    shutil.make_archive(zip_base, "zip", tmp)

# BOM and CPL from the footprints' LCSC fields
# Corrections between KiCad's footprint orientation and JLCPCB's models,
# each checked in JLCPCB's assembly preview:
# - single-row pin sockets and headers: JLCPCB's lie along X at 0 deg, KiCad's
#   run down Y, so the preview showed them turned 90 deg across their holes;
# - SOT-23 (Q1, Q2): JLCPCB's model is turned 180 deg (legs off the pads);
# - Phoenix MKDS terminal (J6): JLCPCB's wire openings faced into the board.
JLC_ROTATION_OFFSETS = {"PinSocket_1x": -90, "PinHeader_1x": -90,
                        "SOT-23": 180, "TerminalBlock_Phoenix_MKDS": 180}


def jlc_rotation_offset(footprint_name):
    """Degrees to add to KiCad's rotation so JLCPCB places this footprint correctly."""
    for prefix, offset in JLC_ROTATION_OFFSETS.items():
        if footprint_name.startswith(prefix):
            return offset
    return 0


board = pcbnew.LoadBoard(BOARD)
groups = defaultdict(list)
placements = []
for fp in board.GetFootprints():
    ref = fp.GetReference()
    if not fp.HasField("LCSC"):
        continue  # mounting holes
    lcsc = fp.GetFieldText("LCSC")
    name = fp.GetFPID().GetLibItemName().wx_str()
    # One row per LCSC part: JLCPCB rejects a part number that appears on
    # more than one line ("multiple lines match the same part number").
    groups[lcsc].append((ref, fp.GetValue(), name))
    # JLCPCB places parts by their centre. Headers, the terminal and the button
    # have their KiCad origin on pin 1, so use the middle of the pads instead.
    xs = [p.GetPosition().x for p in fp.Pads()]
    ys = [p.GetPosition().y for p in fp.Pads()]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    placements.append([
        ref,
        f"{pcbnew.ToMM(cx):.3f}mm",
        f"{-pcbnew.ToMM(cy):.3f}mm",  # Gerber Y axis points up
        "Top" if fp.GetLayer() == pcbnew.F_Cu else "Bottom",
        f"{(fp.GetOrientationDegrees() + jlc_rotation_offset(name)) % 360:.0f}",
    ])


def refkey(r):
    """Sort key that puts R2 before R10."""
    head = r.rstrip("0123456789")
    return head, int(r[len(head):])


with open(os.path.join(OUT, "bom.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
    rows = []
    for lcsc, parts in groups.items():
        parts.sort(key=lambda p: refkey(p[0]))
        values = list(dict.fromkeys(p[1] for p in parts))
        names = list(dict.fromkeys(p[2] for p in parts))
        assert len(names) == 1, f"{lcsc} used with different footprints: {names}"
        rows.append([" / ".join(values), ",".join(p[0] for p in parts), names[0], lcsc])
    for row in sorted(rows, key=lambda r: refkey(r[1].split(",")[0])):
        w.writerow(row)

with open(os.path.join(OUT, "cpl.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    for row in sorted(placements, key=lambda r: refkey(r[0])):
        w.writerow(row)

# 3D renders (positive angles only: kicad-cli reads a leading '-' as an option)
for name, extra in [("top", ["--side", "top"]),
                    ("bottom", ["--side", "bottom"]),
                    ("angle", ["--side", "top", "--rotate", "310,0,25", "--perspective"])]:
    run("pcb", "render", *extra, "--quality", "high", "-w", "1800", "-h", "1250",
        "-o", os.path.join(RENDERS, f"{name}.png"), BOARD)

# The schematics, as PDF and PNG (pdftoppm is in poppler-utils)
for sch, name in [(os.path.join(HERE, "singing_frame.kicad_sch"), "schematic"),
                  (os.path.join(HERE, "sim", "latch_sim.kicad_sch"), "latch_sim")]:
    pdf = os.path.join(RENDERS, name + ".pdf")
    run("sch", "export", "pdf", "-o", pdf, sch)
    subprocess.run(["pdftoppm", "-r", "150", "-png", "-singlefile", pdf,
                    os.path.join(RENDERS, name)], check=True)

# Actual-size print (docs/pcb/actual_size.pdf): the board's outline, pad
# openings, holes, silkscreen and part outlines at 1:1 on US Letter, moved in from
# the page corner (where printers can't print) and with a 100 mm ruler to
# check the printer didn't scale it. Made from a copy: the board is unchanged.
SHIFT = (40.0, 45.0)                      # board's top-left corner on the page, mm
LAYER = pcbnew.Dwgs_User                  # drawing-only layer, never in the Gerbers


def mm(x, y):
    """A KiCad point from x and y in millimetres."""
    return pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))


def line(b, x1, y1, x2, y2, w=0.15):
    """Draw a line on LAYER of board b. Sizes in mm."""
    s = pcbnew.PCB_SHAPE(b)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(mm(x1, y1))
    s.SetEnd(mm(x2, y2))
    s.SetLayer(LAYER)
    s.SetWidth(pcbnew.FromMM(w))
    b.Add(s)


def label(b, text, x, y, size=2.5, left=False):
    """Draw text on LAYER of board b, centred on (x, y) unless left is true."""
    t = pcbnew.PCB_TEXT(b)
    t.SetText(text)
    t.SetLayer(LAYER)
    t.SetTextSize(mm(size, size))
    t.SetTextThickness(pcbnew.FromMM(size * 0.12))
    t.SetPosition(mm(x, y))
    if left:
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    b.Add(t)


copy = pcbnew.LoadBoard(BOARD)
offset = mm(*SHIFT)
for item in (list(copy.GetFootprints()) + list(copy.GetDrawings()) +
             list(copy.GetTracks()) + list(copy.Zones())):
    item.Move(offset)
x0, y0 = SHIFT
label(copy, "Singing picture frame v2 - PCB at actual size (top view)", x0, 22, 4.0, left=True)
label(copy, "US Letter, landscape. Print at 100% / \"Actual size\" (turn off \"Fit to page\").",
      x0, 30, 2.5, left=True)
label(copy, "Board: 84 x 56 mm. The ruler below must measure exactly 100 mm.",
      x0, 35, 2.5, left=True)
ry = y0 + 56 + 15                         # ruler under the board
line(copy, x0, ry, x0 + 100, ry, 0.25)
for i in range(101):
    h = 6 if i % 10 == 0 else 4 if i % 5 == 0 else 2.5
    line(copy, x0 + i, ry, x0 + i, ry - h, 0.25 if i % 10 == 0 else 0.15)
    if i % 10 == 0:
        label(copy, str(i), x0 + i, ry + 4, 2.5)
label(copy, "mm", x0 + 108, ry + 4, 2.5)
with tempfile.TemporaryDirectory() as tmp:
    tmp_board = os.path.join(tmp, "actual_size.kicad_pcb")
    copy.Save(tmp_board)
    with open(tmp_board) as f:                # US Letter page, landscape
        text = f.read()
    assert '(paper "A4")' in text
    with open(tmp_board, "w") as f:
        f.write(text.replace('(paper "A4")', '(paper "USLetter")', 1))
    run("pcb", "export", "pdf", "--mode-single", "--black-and-white", "--exclude-value",
        "--layers", "Edge.Cuts,F.Mask,F.Silkscreen,F.Fab,Dwgs.User",
        "--drill-shape-opt", "2", "-o", os.path.join(RENDERS, "actual_size.pdf"), tmp_board)

print("wrote", OUT, "and", RENDERS)
