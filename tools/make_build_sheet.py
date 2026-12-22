#!/usr/bin/env python3
"""Two-page US Letter build sheet for version 2 on the breadboard supply.

Page 1: the schematic and the parts to gather.
Page 2: the breadboard layout, with a checkbox for every part and wire.

    python3 tools/make_build_sheet.py   # writes docs/v2/build_sheet_supply.pdf

Needs reportlab and the Liberation Sans fonts (fonts-liberation).
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
from reportlab.platypus import Flowable, Frame, Paragraph, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parent.parent
V2 = ROOT / "docs" / "v2"
OUT = V2 / "build_sheet_supply.pdf"

FONT_DIR = Path("/usr/share/fonts/truetype/liberation")
pdfmetrics.registerFont(TTFont("Sans", str(FONT_DIR / "LiberationSans-Regular.ttf")))
pdfmetrics.registerFont(TTFont("Sans-Bold", str(FONT_DIR / "LiberationSans-Bold.ttf")))
pdfmetrics.registerFontFamily("Sans", normal="Sans", bold="Sans-Bold")

PAGE_W, PAGE_H = letter
MARGIN = 0.5 * inch
GREY = colors.HexColor("#666666")
HEAD_BG = colors.HexColor("#e8e8e8")
NOTE_BG = colors.HexColor("#fff4d6")
NOTE_EDGE = colors.HexColor("#e0b040")


def style(size, bold=False, color=colors.black, leading=None):
    """A paragraph style in the Liberation Sans font."""
    return ParagraphStyle("s", fontName="Sans-Bold" if bold else "Sans", fontSize=size,
                          leading=leading or size * 1.22, textColor=color)


TITLE = style(15, bold=True)
SUB = style(9, color=GREY)
H2 = style(10.5, bold=True, leading=13)
CELL = style(8)
CELL_B = style(8, bold=True)
NOTE = style(8, leading=10)


class Box(Flowable):
    """An empty checkbox."""

    def __init__(self, size=8):
        """size: the length of a side, in points."""
        super().__init__()
        self.size = size
        self.width = self.height = size

    def draw(self):
        """Called by reportlab to draw the box."""
        self.canv.setStrokeColor(colors.black)
        self.canv.setLineWidth(0.7)
        self.canv.rect(0, 0, self.size, self.size)


def for_print(path, rails=False):
    """The picture, made readable on a black-and-white printer.

    Strong colours are darkened so coloured lines and labels print dark grey
    rather than pale grey (pale fills such as the Nano's are left alone). With
    rails=True, + and - tags are added along the breadboard's power rails, since
    red and blue print as the same grey.
    """
    im = Image.open(path).convert("RGB")
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b = px[x, y]
            if max(r, g, b) - min(r, g, b) > 60:
                px[x, y] = (int(r * 0.7), int(g * 0.7), int(b * 0.7))
    if rails:
        draw = ImageDraw.Draw(im)
        font = ImageFont.truetype(str(FONT_DIR / "LiberationSans-Bold.ttf"), 17)
        row1_y, row_pitch = 383, 25.66            # breadboard row 1, and the row spacing
        rail_x = {162: "+", 210: "−", 573: "+", 624: "−"}
        for row in (17, 27, 42, 57):              # rows where no wire crosses a rail
            y = row1_y + (row - 0.5) * row_pitch  # between two rows of holes
            for x, sign in rail_x.items():
                draw.ellipse((x - 9, y - 9, x + 9, y + 9), fill="white", outline="black", width=2)
                draw.text((x, y), sign, fill="black", font=font, anchor="mm")
    return ImageReader(im)


def P(text, st=CELL):
    """A paragraph of text."""
    return Paragraph(text, st)


def check_table(header, rows, widths, bold_first=True):
    """A table whose first column is a checkbox."""
    data = [[""] + [P(h, CELL_B) for h in header]]
    for row in rows:
        cells = [P(c, CELL_B if (i == 0 and bold_first) else CELL) for i, c in enumerate(row)]
        data.append([Box()] + cells)
    t = Table(data, colWidths=[0.22 * inch] + widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), HEAD_BG),
        ("LINEBELOW", (0, 0), (-1, -1), 0.35, colors.HexColor("#bbbbbb")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


def note(text, width):
    """A shaded box of text, this wide."""
    t = Table([[P(text, NOTE)]], colWidths=[width])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), NOTE_BG),
        ("BOX", (0, 0), (-1, -1), 0.8, NOTE_EDGE),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]))
    return t


def fill(c, x, y, w, h, flowables):
    """Lay flowables out in a box on the page; stop if they don't fit."""
    frame = Frame(x, y, w, h, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    pending = list(flowables)
    frame.addFromList(pending, c)  # removes what it draws; leaves what didn't fit
    assert not pending, "content did not fit on the page"


def footer(c, page):
    """The line at the bottom of each page."""
    c.setFont("Sans", 7.5)
    c.setFillColor(GREY)
    c.drawString(MARGIN, 0.32 * inch,
                 "Singing picture frame, version 2 on the breadboard supply. "
                 "From tools/make_build_sheet.py; the README has the full write-up.")
    c.drawRightString(PAGE_W - MARGIN, 0.32 * inch, f"Page {page} of 2")
    c.setFillColor(colors.black)


# ---------------------------------------------------------------- page 1

GATHER_LEFT = [
    ("Arduino Nano", "With header pins"),
    ("DFPlayer Mini", "With header pins"),
    ("microSD card", "FAT32, songs 0001.mp3, 0002.mp3, … (load it first)"),
    ("Speaker", "8 Ω"),
    ("Push button", "4 legs"),
    ("Breadboard", "Full size, 63 rows"),
    ("Breadboard supply", "Jumper set to 5V"),
    ("Supply power", "6.5–9 V barrel-jack adapter"),
    ("Jumper wires", "Male-to-male: wires 1–10, 13–18"),
    ("Jumper wires", "2 male-to-female: wires 11 and 12, from the supply's pins"),
]

GATHER_RIGHT = [
    ("Q1", "S8550 (PNP) transistor"),
    ("Q2", "2N3904 or PN2222 (NPN) transistor"),
    ("R1", "470 Ω (yellow violet brown)"),
    ("R2", "100 kΩ (brown black yellow)"),
    ("R3", "10 kΩ (brown black orange)"),
    ("R4", "100 kΩ (brown black yellow)"),
    ("R5", "1 kΩ (brown black red): on the DFPlayer RX wire"),
    ("D1", "1N4148 diode"),
    ("D2", "1N4148 diode"),
    ("C1", "470 µF, 16 V electrolytic (optional)"),
]


def page1(c):
    """Page 1: schematic and parts to gather."""
    top = PAGE_H - MARGIN
    w = PAGE_W - 2 * MARGIN
    fill(c, MARGIN, top - 0.62 * inch, w, 0.62 * inch, [
        P("Singing picture frame: version 2 build sheet", TITLE),
        Spacer(1, 3),
        P("Testing the soft-power latch on the breadboard supply, before you have batteries. "
          "Page 1: schematic and parts. Page 2: where everything goes, with a box to tick "
          "for each part and wire.", SUB),
    ])

    img = V2 / "schematic_supply.png"
    iw, ih = 1527, 1180
    draw_w = 0.9 * w
    draw_h = draw_w * ih / iw
    img_top = top - 0.72 * inch
    img_x = MARGIN + (w - draw_w) / 2
    c.drawImage(for_print(img), img_x, img_top - draw_h, draw_w, draw_h)
    c.setStrokeColor(colors.HexColor("#cccccc"))
    c.rect(img_x, img_top - draw_h, draw_w, draw_h)

    y = img_top - draw_h - 0.14 * inch
    col_w = (w - 0.25 * inch) / 2
    fill(c, MARGIN, 0.5 * inch, w, y - 0.5 * inch, [P("Parts to gather", H2), Spacer(1, 3)])
    y -= 0.25 * inch
    left = check_table(["Part", "Details"], GATHER_LEFT, [1.12 * inch, col_w - 1.34 * inch])
    right = check_table(["Part", "Details"], GATHER_RIGHT, [0.45 * inch, col_w - 0.67 * inch])
    fill(c, MARGIN, 0.5 * inch, col_w, y - 0.5 * inch, [left])
    fill(c, MARGIN + col_w + 0.25 * inch, 0.5 * inch, col_w, y - 0.5 * inch, [right])

    _, h = left.wrap(col_w, 999)
    y_note = y - h - 0.14 * inch
    fill(c, MARGIN, 0.5 * inch, w, y_note - 0.5 * inch, [note(
        "<b>Check the transistor legs before you start.</b> E, B, C is the usual order "
        "(flat side toward you, left to right), but makers vary: check the printing or use a "
        "multimeter's transistor test. A P2N2222A has its legs reversed (C, B, E). "
        "Both diode stripes face the button. "
        "Resistor colors are the first three bands; on 5-band resistors read the first four "
        "(e.g. 100 kΩ = brown black black orange).", w)])
    footer(c, 1)


# ---------------------------------------------------------------- page 2

PLACE = [
    ("DFPlayer", "Rows 30–37, c and h", "Notch up; card in first"),
    ("Nano", "Rows 49–63, d and h", "USB down; D12 row 63, TX1 row 49"),
    ("Q1", "c4, c5, c6", "E, B, C from top; flat side to a"),
    ("Q2", "h9, h10, h11", "C, B, E from top; flat side to j"),
    ("R1", "b5 to b9", "470 Ω"),
    ("R2", "e4 to e9", "100 kΩ"),
    ("R3", "g6 to g10", "10 kΩ"),
    ("R4", "i10 to i11", "100 kΩ, standing up"),
    ("D1", "c9 to c13", "Stripe at c13"),
    ("D2", "b18 to b13", "Stripe at b13"),
    ("Button", "Rows 13, 15; d and g", ""),
    ("R5", "b26 to b31", "1 kΩ, to DFPlayer RX"),
    ("C1", "Right rails, row 22", "Optional. Stripe to blue (−)"),
]

WIRES = [
    ("1", "Right red (+) rail", "j52 (Nano 5V)"),
    ("2", "Right blue (−) rail", "j50 (Nano GND)"),
    ("3", "Left red (+) rail", "a30 (DFPlayer VCC)"),
    ("4", "Right blue (−) rail", "j36 (DFPlayer GND)"),
    ("5", "a62 (Nano D11)", "a26 (to R5)"),
    ("6", "a61 (Nano D10)", "a32 (DFPlayer TX)"),
    ("7", "Speaker wire", "a35 (SPK2)"),
    ("8", "Other speaker wire", "a37 (SPK1)"),
    ("9", "a18 (D2)", "a54 (Nano D3)"),
    ("10", "j15 (button)", "Right blue (−) rail"),
    ("11", "<b>Supply 5V</b> pin", "<b>a4</b> (Q1 E). Not a rail!"),
    ("12", "<b>Supply GND</b> pin", "Left blue (−) rail"),
    ("13", "a6 (Q1 C)", "Left red (+) rail"),
    ("14", "Left red rail", "Right red rail"),
    ("15", "Left blue rail", "Right blue rail"),
    ("16", "d9", "f9 (across the gap)"),
    ("17", "j11 (Q2 E)", "Right blue (−) rail"),
    ("18", "i6", "i60 (Nano A0)"),
]

FINAL = [
    ("Supply", "Lifted off the breadboard, jumper on 5V, power button off"),
    ("Diodes", "Both stripes face the button (row 13)"),
    ("Off test", "Supply on, frame off: the a4 wire reads close to 0 mA"),
    ("First press", "Hold the button until the song starts (under a second)"),
]


def page2(c):
    """Page 2: breadboard picture and the checklist."""
    top = PAGE_H - MARGIN
    bottom = 0.5 * inch
    img = V2 / "breadboard_supply.png"
    iw, ih = 650, 2064
    draw_h = top - bottom
    draw_w = draw_h * iw / ih
    c.drawImage(for_print(img, rails=True), MARGIN, bottom, draw_w, draw_h)

    x = MARGIN + draw_w + 0.2 * inch
    w = PAGE_W - MARGIN - x
    fill(c, x, bottom, w, top - bottom, [
        P("Breadboard build checklist", TITLE),
        Spacer(1, 2),
        P("Supply off while you wire. Tick each box as you go. "
          "The round + and − tags mark the power rails.", SUB),
        Spacer(1, 6),
        P("1. Parts", H2),
        Spacer(1, 2),
        check_table(["Part", "Holes", "Note"], PLACE,
                    [0.62 * inch, 1.18 * inch, w - 2.02 * inch]),
        Spacer(1, 7),
        P("2. Wires", H2),
        Spacer(1, 2),
        check_table(["Wire", "From", "To"], WIRES,
                    [0.38 * inch, 1.5 * inch, w - 2.1 * inch]),
        Spacer(1, 7),
        P("3. Before you switch on", H2),
        Spacer(1, 2),
        check_table(["Check", ""], FINAL, [0.75 * inch, w - 0.97 * inch]),
        Spacer(1, 7),
        note("<b>Wires 11 and 12 come from the supply, not the rails.</b> In version 2 the red "
             "rails are switched by Q1; seating the supply on them would bypass the latch and "
             "keep everything on. Use male-to-female jumpers on the supply's pins. "
             "Turn the supply off before plugging in USB.", w),
    ])
    footer(c, 2)


def main():
    """Write the PDF."""
    from reportlab.pdfgen.canvas import Canvas
    c = Canvas(str(OUT), pagesize=letter, invariant=1)
    c.setTitle("Singing picture frame: version 2 build sheet (breadboard supply)")
    page1(c)
    c.showPage()
    page2(c)
    c.showPage()
    c.save()
    print("wrote", OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()
