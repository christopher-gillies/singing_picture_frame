"""Make docs/v2/breadboard_supply.png from docs/v2/breadboard.png:
replace the 3 x AA box with a breadboard supply lifted off the board.

Usage: python3 tools/make_breadboard_supply.py docs/v2/breadboard.png docs/v2/breadboard_supply.png"""
import sys
from PIL import Image, ImageDraw, ImageFont

SRC, DST = sys.argv[1], sys.argv[2]
S = 4          # supersampling for the new top area
T = 200        # extra height added at the top
F = "/usr/share/fonts/truetype/liberation/LiberationSans-"
DARK, RED, BLACK, WHITE = (51, 51, 51), (198, 40, 40), (17, 17, 17), (255, 255, 255)

src = Image.open(SRC).convert("RGB")
W, H = src.size
out = Image.new("RGB", (W, H + T), WHITE)
out.paste(src, (0, T))
# remove the battery box (keep the wire ends below y=80)
ImageDraw.Draw(out).rectangle([0, T, 150, T + 90], fill=WHITE)

# draw the new top area at S x and shrink it
top_h = T + 96
hi = Image.new("RGB", (W * S, top_h * S), WHITE)
d = ImageDraw.Draw(hi)
def font(style, size):
    """A Liberation Sans font, scaled up by S."""
    return ImageFont.truetype(F + style + ".ttf", size * S)
def sc(*v):
    """Coordinates scaled up by S, as whole pixels."""
    return [int(round(a * S)) for a in v]

# supply module
bx0, by0, bx1, by1 = 13, 14, 290, 160
d.rounded_rectangle(sc(bx0, by0, bx1, by1), radius=8 * S, fill=DARK)
d.text(sc(151, 36), "Breadboard supply", font=font("Bold", 17), fill=WHITE, anchor="mm")
d.text(sc(151, 57), "lifted off the breadboard", font=font("Regular", 13), fill=WHITE, anchor="mm")
# barrel jack and power button
d.rounded_rectangle(sc(150, 76, 196, 104), radius=3 * S, fill=(20, 20, 20), outline=(140, 140, 140), width=S)
d.ellipse(sc(166, 83, 180, 97), fill=(90, 90, 90))
d.text(sc(173, 116), "DC in", font=font("Regular", 11), fill=WHITE, anchor="mm")
d.text(sc(173, 130), "6.5–9 V", font=font("Regular", 11), fill=WHITE, anchor="mm")
d.rounded_rectangle(sc(220, 78, 252, 102), radius=3 * S, fill=(235, 235, 235))
d.ellipse(sc(229, 83, 243, 97), fill=(120, 120, 120))
d.text(sc(236, 116), "power", font=font("Regular", 11), fill=WHITE, anchor="mm")
d.text(sc(236, 130), "button", font=font("Regular", 11), fill=WHITE, anchor="mm")
# output pins with labels
d.text(sc(47, 134), "GND", font=font("Bold", 13), fill=WHITE, anchor="mm")
d.text(sc(98, 134), "5V", font=font("Bold", 13), fill=(255, 150, 150), anchor="mm")
d.text(sc(72, 92), "jumper", font=font("Regular", 11), fill=WHITE, anchor="mm")
d.text(sc(72, 106), "on 5V", font=font("Bold", 11), fill=WHITE, anchor="mm")
# wires down to where the old ones started
for x, col in ((47.5, BLACK), (98.5, RED)):
    d.ellipse(sc(x - 6, 152 - 6, x + 6, 152 + 6), fill=col)

# note to the right
nx0, ny0, nx1, ny1 = 305, 14, 640, 160
d.rounded_rectangle(sc(nx0, ny0, nx1, ny1), radius=8 * S, fill=(255, 246, 214), outline=(214, 160, 30), width=2 * S)
lines = [("Bold", "Testing without batteries"),
         ("Regular", "Don't seat the supply on the rails:"),
         ("Regular", "they are switched by Q1 here, so it"),
         ("Regular", "would bypass the latch."),
         ("Bold", "11: supply 5V → a4"),
         ("Bold", "12: supply GND → left blue rail")]
y = 34
for style, text in lines:
    d.text(sc(nx0 + 14, y), text, font=font(style, 14), fill=(40, 40, 40), anchor="lm")
    y += 22 if style == "Regular" or y == 34 else 21

small = hi.resize((W, top_h), Image.LANCZOS)
out.paste(small.crop((152, 0, W, T)), (152, 0))
out.paste(small.crop((0, 0, 152, T + 93)), (0, 0))
od = ImageDraw.Draw(out)
for x0, col in ((45, BLACK), (96, RED)):   # same pixels as the original wires
    od.rectangle([x0, 160, x0 + 4, T + 95], fill=col)
out.save(DST, optimize=True)
print(out.size)
