"""Export JLCPCB fabrication and assembly files, plus 3D renders.

Usage:  python3 pcb/export_jlcpcb.py      (after pcb/generate_pcb.py)

Writes to pcb/jlcpcb/:
  singing_frame_gerbers.zip   upload this as the PCB
  bom.csv                     assembly parts list (with LCSC part numbers)
  cpl.csv                     assembly placement (pick-and-place) file
and renders (3D views, and the schematic as PNG and PDF) to docs/pcb/.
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
    subprocess.run(["kicad-cli", *args], check=True, stdout=subprocess.DEVNULL)


os.makedirs(OUT, exist_ok=True)
os.makedirs(RENDERS, exist_ok=True)

# Gerbers and drill files, zipped together
with tempfile.TemporaryDirectory() as tmp:
    run("pcb", "export", "gerbers", "--layers", LAYERS, "--no-protel-ext",
        "-o", tmp + "/", BOARD)
    run("pcb", "export", "drill", "--format", "excellon", "--drill-origin", "absolute",
        "--excellon-units", "mm", "--generate-map", "--map-format", "gerberx2",
        "-o", tmp + "/", BOARD)
    zip_base = os.path.join(OUT, "singing_frame_gerbers")
    shutil.make_archive(zip_base, "zip", tmp)

# BOM and CPL from the footprints' LCSC fields
board = pcbnew.LoadBoard(BOARD)
groups = defaultdict(list)
placements = []
for fp in board.GetFootprints():
    ref = fp.GetReference()
    if not fp.HasField("LCSC"):
        continue  # mounting holes
    lcsc = fp.GetFieldText("LCSC")
    name = fp.GetFPID().GetLibItemName().wx_str()
    groups[(fp.GetValue(), name, lcsc)].append(ref)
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
        f"{fp.GetOrientationDegrees() % 360:.0f}",
    ])


def refkey(r):
    head = r.rstrip("0123456789")
    return head, int(r[len(head):])


with open(os.path.join(OUT, "bom.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
    for (value, name, lcsc), refs in sorted(groups.items(), key=lambda g: refkey(sorted(g[1], key=refkey)[0])):
        w.writerow([value, ",".join(sorted(refs, key=refkey)), name, lcsc])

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

print("wrote", OUT, "and", RENDERS)
