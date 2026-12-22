"""Make docs/v2/schematic_supply.png from docs/v2/schematic.png:
replace the battery with the breadboard supply, for testing version 2
before the battery pack arrives.

Usage: python3 tools/make_schematic_supply.py docs/v2/schematic.png docs/v2/schematic_supply.png"""
import sys
from PIL import Image, ImageDraw, ImageFont

SRC, DST = sys.argv[1], sys.argv[2]
S = 4  # supersampling for the new parts
F = "/usr/share/fonts/truetype/liberation/LiberationSans-"
RED, BLACK, WHITE = (198, 40, 40), (17, 17, 17), (255, 255, 255)
FILL = (236, 236, 236)

im = Image.open(SRC).convert("RGB")
W, H = im.size
d0 = ImageDraw.Draw(im)
# clear: the battery symbol and its text, the "Battery +" label, the footer
for box in [(30, 953, 330, 1037), (85, 1037, 330, 1062), (130, 55, 245, 86), (0, 1108, 900, 1145)]:
    d0.rectangle(box, fill=WHITE)

hi = im.resize((W * S, H * S), Image.NEAREST)
d = ImageDraw.Draw(hi)
def font(style, size):
    """A Liberation Sans font, scaled up by S."""
    return ImageFont.truetype(F + style + ".ttf", size * S)
def sc(*v):
    """Coordinates scaled up by S, as whole pixels."""
    return [int(round(a * S)) for a in v]

# supply box: + output on the left wire (x=78), GND to the existing ground below
bx0, by0, bx1, by1 = 40, 972, 330, 1037
d.rounded_rectangle(sc(bx0, by0, bx1, by1), radius=6 * S, fill=FILL, outline=BLACK, width=3 * S)
d.text(sc(88, 990), "5V", font=font("Bold", 17), fill=RED, anchor="lm")
d.text(sc(88, 1021), "GND", font=font("Bold", 15), fill=BLACK, anchor="lm")
d.text(sc(140, 990), "Breadboard supply", font=font("Bold", 19), fill=BLACK, anchor="lm")
d.text(sc(140, 1016), "jumper on 5V", font=font("Regular", 16), fill=BLACK, anchor="lm")

d.text(sc(138, 71), "Supply 5V", font=font("Bold", 21), fill=RED, anchor="lm")
d.text(sc(25, 1125), "Ground symbols all join supply GND, both blue rails, Nano GND and DFPlayer GND.",
       font=font("Regular", 20), fill=BLACK, anchor="lm")

out = hi.resize((W, H), Image.LANCZOS)
# make room for the second footer line
final = Image.new("RGB", (W, H + 30), WHITE)
final.paste(out, (0, 0))
# second footer line, on the extra strip
hi2 = Image.new("RGB", (W * S, 40 * S), WHITE)
ImageDraw.Draw(hi2).text(sc(25, 15), "The supply is lifted off the breadboard: it feeds Q1's emitter (a4), not the red rails.",
                         font=font("Regular", 20), fill=BLACK, anchor="lm")
final.paste(hi2.resize((W, 40), Image.LANCZOS).crop((0, 0, W, 30)), (0, H))
ImageDraw.Draw(final).rectangle([77, 953, 79, 973], fill=RED)  # wire down to the box
final.save(DST, optimize=True)
print(final.size)
