# Singing picture frame

Arduino Nano + DFPlayer Mini + 8 Ω speaker + push button. Press the button to play
the next track on the microSD card; press again while it plays to stop.

There are two versions. Both use the same Nano, DFPlayer, speaker, microSD card and
wires 1–8.

| | [Version 1](#version-1-breadboard-power-supply) | [Version 2](#version-2-battery-with-soft-power-latch) |
|---|---|---|
| Power | Breadboard supply, 6.5–9 V barrel jack | 3 × AA battery holder with switch |
| When idle | Always on, waiting for a press | Switched off: close to 0 mA |
| Extra parts | None | 2 transistors, 4 resistors, 2 diodes, 1 capacitor (optional) |
| Firmware | `src/main.cpp` (`-e nano`) | `v2/main.cpp` (`-e nano_v2`) |
| Docs | `docs/schematic.png`, `docs/breadboard.png` | `docs/v2/` |

Version 2 also has a [printed circuit board](#version-2-pcb) that JLCPCB can make
and assemble, with sockets for the Nano and DFPlayer.

## Demo

**[▶ Watch the demo video](docs/demo.mp4)** (39 s, with sound): the version 1
breadboard prototype playing the Christmas songs from `audio/`.

<img src="docs/prototype.jpg" alt="Assembled version 1 breadboard prototype: power supply at the top, DFPlayer Mini with microSD card, push button, Arduino Nano at the bottom, speaker on the left" width="400">

**[▶ Watch the version 2 demo](docs/v2/demo.mp4)** (44 s, with sound): version 2
on the breadboard, powered by the breadboard supply on its own small breadboard
in place of the batteries. A press switches it on and the first song starts about
1.5 s later, keeping on after the button is let go. At the end of the song it
switches itself off, and the next press plays the next song.

<img src="docs/v2/prototype_supply.jpg" alt="Version 2 breadboard prototype playing: the latch transistors, resistors and button on the left, DFPlayer in the middle and Nano at the bottom right, both lit; the breadboard supply's small breadboard at the left edge and the speaker in front" width="560">

## Version 1: breadboard power supply

Power comes from a breadboard supply (6.5–9 V barrel jack, both jumpers on **5V**).
Wire numbers are the same in the schematic, the breadboard layout and both tables.

### Schematic

Seen from above, with the Nano's USB socket and the DFPlayer's notch both at the top.

![Wiring schematic](docs/schematic.png)

| Wire | From                          | To                                        |
|------|-------------------------------|-------------------------------------------|
| 1    | + rail                        | Nano 5V                                   |
| 2    | − rail                        | Nano GND                                  |
| 3    | + rail                        | DFPlayer VCC (left, 1st pin)              |
| 4    | − rail                        | DFPlayer GND (right, 7th pin)             |
| 5    | Nano D11                      | 1 kΩ resistor, then DFPlayer RX (left, 2nd) |
| 6    | Nano D10                      | DFPlayer TX (left, 3rd)                   |
| 7    | DFPlayer SPK2 (left, 6th)     | Speaker wire                              |
| 8    | DFPlayer SPK1 (left, 8th)     | Other speaker wire                        |
| 9    | Nano D3                       | Button leg                                |
| 10   | Diagonally opposite button leg | − rail                                   |

### Breadboard layout

Hold the breadboard with the power supply at the top. **The Nano is turned round
compared with the schematic**: USB points down (so the cable clears the supply), which
puts its D pins on the left and 5V/GND on the right. Any hole in the named rail will do.

<img src="docs/breadboard.png" alt="Breadboard layout" width="480">

**Where each part sits** (each part straddles the centre gap):

- **DFPlayer:** rows 30–37, legs in columns c and h, notch toward the supply.
  Put the microSD card in first; the button sits close to the slot.
- **Button:** rows 42 and 44, legs in columns d and g.
- **Nano:** rows 49–63, legs in columns d and h, USB at the bottom.
  Check that **D12 is in row 63** and **TX1 is in row 49** (both on the left); if
  those match, the other pins will too.

**Breadboard wires:**

| Wire | From                         | To                                                   |
|------|------------------------------|------------------------------------------------------|
| 1    | Right red (+) rail           | **j52** (Nano 5V)                                    |
| 2    | Right blue (−) rail          | **j50** (Nano GND)                                   |
| 3    | Left red (+) rail            | **a30** (DFPlayer VCC)                               |
| 4    | Right blue (−) rail          | **j36** (DFPlayer GND)                               |
| 5    | **a62** (Nano D11)           | **a26**; then the 1 kΩ resistor from **b26** to **b31** (RX) |
| 6    | **a61** (Nano D10)           | **a32** (DFPlayer TX)                                |
| 7    | Speaker wire                 | **a35** (SPK2)                                       |
| 8    | Other speaker wire           | **a37** (SPK1)                                       |
| 9    | **b54** (Nano D3)            | **b42** (button, upper left)                         |
| 10   | **j44** (button, lower right) | Right blue (−) rail                                 |

In each row, the five holes on one side of the gap (a–e or f–j) are connected;
the two sides are separate. If a part doesn't drop in easily, don't force it: moving
it over a column is fine as long as it still straddles the gap, its legs stay in the
same rows, and each wire goes into a free hole in the same row on the same side.

### Before you switch on

1. Keep the supply off while you wire.
2. Check that both jumper caps on the supply are on 5V.
3. If you have a multimeter, check the rails with nothing attached: about 5 V from + to −.
4. Make sure neither speaker wire touches GND.

### Build and upload (version 1)

**Unplug wire 1 first.** USB then powers the Nano; the breadboard supply powers
only the DFPlayer. Leave wire 2 in place so both share ground. Unplug USB before
putting wire 1 back.

```sh
pio run -e nano -t upload  # build and flash
pio device monitor         # serial log at 115200 baud
```

If upload fails with `stk500_recv(): programmer is not responding`, your Nano has
the old bootloader: use `-e nano_old` instead.

## Version 2: battery with soft-power latch

Version 2 runs from 3 × AA batteries and switches itself **completely off**
between songs, so the batteries drain only while a song plays. A press switches
the power on; the Nano holds it on while the song plays, then lets go. The
transistors are from a standard kit: an S8550 (PNP) as the main switch and a
2N3904 or PN2222 (NPN) to hold it on.

The full write-up, including how transistors and diodes work, is in
[`docs/v2/soft-power-latch.pdf`](docs/v2/soft-power-latch.pdf).

### Schematic

![Version 2 schematic](docs/v2/schematic.png)

Ground symbols all join battery −, both blue rails, Nano GND and DFPlayer GND.

Both diodes' stripes face the button. (The drawing in the PDF has D2 the other
way round; this picture is corrected. The PDF's text and breadboard table have
it right.)

### How it works

1. **Off:** R2 holds Q1's base at battery +, so Q1 is off and nothing gets power.
2. **Press:** the button pulls Q1's base low through D1 and R1. Q1 turns on and
   the Nano starts.
3. **Hold:** the Nano sets A0 high. Q2 turns on and keeps Q1's base low after you
   let go. Hold the button until this happens, under a second.
4. **Song ends:** the Nano sets A0 low, and everything switches off.

The diodes keep the two jobs of the button apart. **D1** lets the button switch
the power on, and stops the held-low control wire from making the Nano think the
button is always pressed. **D2** lets the Nano see presses while it plays, and
stops current leaking into the unpowered Nano while off, which could keep Q1
partly on.

### Breadboard layout

The breadboard power supply is removed; the battery holder connects to the
breadboard directly. The DFPlayer, Nano and wires 1–8 stay where they were in
version 1.

<img src="docs/v2/breadboard.png" alt="Version 2 breadboard layout" width="420">

**Parts:**

| Part | Value | Holes | Job |
|------|-------|-------|-----|
| Q1 | S8550 (PNP) | c4, c5, c6 | E, B, C from the top. Flat side facing column a |
| Q2 | 2N3904 or PN2222 (NPN) | h9, h10, h11 | C, B, E from the top. Flat side facing column j |
| R1 | 470 Ω | b5 to b9 | Limits Q1's base current |
| R2 | 100 kΩ | e4 to e9 | Keeps Q1 off |
| R3 | 10 kΩ | g6 to g10 | From the Nano's hold pin to Q2 |
| R4 | 100 kΩ | i10 to i11, standing up | Keeps Q2 off while the Nano starts |
| D1 | 1N4148 | c9 to c13, stripe at c13 | Button turns the power on |
| D2 | 1N4148 | b18 to b13, stripe at b13 | Nano sees presses, no leak when off |
| Button | | Legs in rows 13 and 15, columns d and g | Moved up from rows 42 and 44 |
| R5 | 1 kΩ | b26 to b31 | Unchanged from version 1 (the resistor on wire 5); named R5 to match the PCB |
| C1 | 470 µF, 16 V (optional) | Right rails, row 22, stripe to blue (−) | Smooths loud sounds |

**Wires** (1–8 are unchanged from version 1). First **remove the old wire 9**
(b54 to b42) **and wire 10** (j44 to the rail).

| Wire | From | To | Note |
|------|------|----|------|
| 9 | **a18** | **a54** (Nano D3) | Changed: now goes to D2, not the button |
| 10 | **j15** (button) | Right blue (−) rail | Changed: button moved |
| 11 | Battery + (red) | **a4** | New |
| 12 | Battery − (black) | Left blue (−) rail | New |
| 13 | **a6** (Q1 C) | Left red (+) rail | New: feeds the switched rails |
| 14 | Left red rail | Right red rail | New: both red rails switched |
| 15 | Left blue rail | Right blue rail | New |
| 16 | **d9** | **f9** | New: crosses the centre gap |
| 17 | **j11** (Q2 E) | Right blue (−) rail | New |
| 18 | **i6** | **i60** (Nano A0) | New: the hold signal |

### Before you switch on (version 2)

- **Check the transistor legs.** E, B, C is the usual order, but makers vary.
  Check the printing, or use a multimeter's transistor test. If your PN2222 is a
  P2N2222A, its legs are reversed (C, B, E).
- **Diode stripes** both face the button row (row 13).
- **Test the latch with a multimeter:** in series with the battery, the circuit
  should read close to 0 mA when off.
- The S8550 loses about 0.3 V, so the boards get about 4.2 V. The firmware sets
  the volume to 15 out of 30; raise it once you've heard it.
- A P-channel logic-level MOSFET (e.g. NDP6020P) can later replace Q1 and R1 for
  longer battery life: gate to the control wire, source to battery +, drain to
  the switched rails. It loses only 0.01–0.02 V and needs almost no current to
  stay on.

### Testing with the breadboard supply

**Printable build sheet:** [`docs/v2/build_sheet_supply.pdf`](docs/v2/build_sheet_supply.pdf)
(US Letter, 2 pages: the schematic and parts to gather, then the breadboard layout
with a checkbox for every part and wire). Regenerate it with
`python3 tools/make_build_sheet.py`.

You can try version 2 on the version 1 breadboard supply before using batteries,
but **don't seat the supply on the rails as in version 1**. There it feeds both
red rails directly; in version 2 those are the *switched* rails, after Q1, so the
latch would be bypassed and everything would stay on.

The circuit is the same as the version 2 schematic, with the supply in place of
the battery:

![Version 2 schematic with the breadboard supply](docs/v2/schematic_supply.png)

On the breadboard, everything is the same as the battery layout above; only the
source of wires 11 and 12 changes:

<img src="docs/v2/breadboard_supply.png" alt="Version 2 breadboard layout with the breadboard supply lifted off and wired in place of the battery" width="420">

1. Lift the supply off the breadboard (or put it on a second breadboard) and set
   its jumper to **5V**.
2. Wire it where the battery would go, with male-to-female jumper wires on the
   supply's pins (its output header, or the pins underneath that normally go
   into the rails):
   - Supply **5V** to **a4** (in place of wire 11, Q1's emitter)
   - Supply **GND** to the **left blue (−) rail** (in place of wire 12)
3. The supply's power button now does the job of the battery holder's switch.
   Turn it off before plugging in USB.

The boards get about 4.7 V instead of about 4.2 V, which is if anything more
comfortable for them. To check the off current, measure in the wire to a4, not at
the barrel jack: the supply's own LED and regulator draw a few mA. With the frame
off, the a4 wire should read close to 0 mA. To switch to batteries, move just
those two wires back to the battery holder.

### Troubleshooting (version 2)

If the songs play when the supply powers the rails directly, the Nano, DFPlayer,
firmware and wires 1–10 are fine, and the fault is in the latch. Check each
resistor's value **out of the breadboard** first: measured in place, other paths
through the circuit make it read low. On a meter's 200k setting the display is in
kΩ, so 10 kΩ reads about 10 and 100 kΩ about 100.

Then measure voltages with the frame on the supply, black probe on the left blue
rail. The first wrong reading points to the fault.

**Nothing comes on, even while the button is held** (the turn-on path):

| Red probe at | Should read | If it's wrong |
|---|---|---|
| a4 (Q1 E) | ~5 V | Wire 11 or wire 12 |
| a13 (button), held | ~0 V | The button isn't grounded: wire 10 (j15 to the right blue rail), wire 15 (left blue rail to right blue rail), or a button leg out of row 13 or 15 |
| a9 (control line), held | ~0.7 V | D1 backwards (stripe at c13) |
| a5 (Q1 B), held | ~4.3 V | R1 not from b5 to b9 |
| a6 (Q1 C), held | ~4.8 V | Q1 the wrong part or turned round (S8550, flat side to column a) |
| Both red rails, held | ~4.8 V | Wire 13 or wire 14 |

Without a meter: a jumper from a9 to the blue rail should switch everything on. If
it does, the fault is on the button side (D1, the button, wires 10 and 15). If it
doesn't, a jumper from a4 to a6 bypasses Q1: if that works, check Q1 and R1;
if not, check wires 11–14.

**It plays while the button is held, but goes off when you let go** (the hold
path). Hold until the song plays, keep holding, and measure:

| Red probe at | Should read | If it's wrong |
|---|---|---|
| i6 (A0 end of R3) | ~4.5 V | Wire 18 (i6 to Nano A0, i60), or the Nano isn't running `v2/main.cpp` |
| h10 (Q2 B) | ~0.7 V | About 0.45 V: **R3 and R4 swapped** (5 V × 10k ÷ 110k). R3 is 10 kΩ, R4 is 100 kΩ |
| h9 (Q2 C) | ~0.1–0.2 V | About 0.7 V: Q2 isn't switching on. It's turned round, or wire 17 (j11 to the right blue rail) is missing. (0.7 V is the button pulling the line down through D1, not Q2) |
| a9 | the same as h9 | Wire 16 (d9 to f9) |

The first version 2 breadboard build had three faults, found in this order:

1. **Q2 backwards.** A 2N3904 held with its flat, printed face toward you, legs
   down, reads E, B, C from left to right: C in h9, B in h10, E in h11, so the
   flat face points toward column j.
2. **The button not grounded.** Its leg read about 4.2 V with the button held. On
   the version 1 layout the supply fed both blue rails itself; with the supply
   off the board, wire 15 is the only ground for the right-hand side.
3. **R3 and R4 swapped.** Q2's base read 0.46 V, the 10k-and-100k divider, too low
   to turn Q2 on. With them swapped back it latched straight away.

### Build and upload (version 2)

**Turn the battery holder's switch off before plugging in USB.** USB then powers
everything through the Nano's 5V pin; you no longer need to unplug wire 1.

```sh
pio run -e nano_v2 -t upload   # old-bootloader Nano: -e nano_v2_old
pio device monitor
```

There is also a version of this firmware **without the Arduino framework**, in
[`v2_bare/`](v2_bare/README.md) (`-e nano_v2_bare`). It does the same on the same
wiring in half the flash. It passes a simulator test and runs on the breadboard:
**[▶ watch it](docs/v2/demo_bare.mp4)** (28 s, with sound).

What the firmware (`v2/main.cpp`) does:

- Sets A0 high as its very first step, to latch the power on, then plays the next
  song.
- Ignores the button until the press that woke it is released, so that press
  doesn't count as "stop".
- Switches off (A0 low) when the song finishes, when you press the button again,
  on a DFPlayer error, or after 5 minutes (`MAX_ON_MS`) in case "finished" never
  arrives.
- Keeps the last track number in EEPROM (memory that survives power-off), so each
  press plays the next song instead of always track 1.
- On USB power the latch can't switch anything off, so it logs
  `Still running (USB power?)` and waits for the next press.

## Version 2 PCB

A printed circuit board for version 2, ready to order from JLCPCB with most parts
soldered on. The Nano and DFPlayer plug into sockets; the speaker plugs onto a
2-pin header, and the battery holder's wires go into a screw terminal.

<img src="docs/pcb/angle.png" alt="3D render of the version 2 PCB: Nano sockets at top left, DFPlayer sockets at top right, battery screw terminal bottom left, capacitor, speaker and button headers, 12 mm push button bottom right" width="640">

| [Top](docs/pcb/top.png) | [Bottom](docs/pcb/bottom.png) |
|---|---|
| <img src="docs/pcb/top.png" width="320"> | <img src="docs/pcb/bottom.png" width="320"> |

**Board:** 84 × 56 mm, 2 layers, ground poured on both sides, M3 mounting holes
in the corners. The 3D button in the renders is a stand-in (KiCad has no 12 mm
model); the footprint is the real one.

**[Print it at actual size](docs/pcb/actual_size.pdf)** to check the fit before
ordering: lay the Nano, DFPlayer, button and connectors on the printout, or hold
it up to the picture frame. It's on US Letter paper (landscape). Print at 100%
("Actual size", not "Fit to page"), then check the ruler on the page measures
100 mm.

### PCB schematic

[<img src="docs/pcb/schematic.png" alt="KiCad schematic of the version 2 PCB: battery and soft-power latch, push button, Arduino Nano sockets, DFPlayer Mini sockets and speaker header" width="800">](docs/pcb/schematic.pdf)

The KiCad schematic for the board (`pcb/singing_frame.kicad_sch`; also as a
[PDF](docs/pcb/schematic.pdf)). It's the [version 2 circuit](#schematic-1) with
Q1 as the AO3401A MOSFET, laid out like that drawing: battery + along the top
through Q1 to the switched + rail, the latch below it, the button row along the
bottom. The Nano and DFPlayer are drawn as the modules are, seen from above:
both pin rows side by side with the module's pin names, pin 1 at the top (the
Nano's USB end, the DFPlayer's notch). Unused pins are marked ✕. The net names
on the wires (`CTRL`, `HOLD`, ...) are the board's net names.

### Opening in KiCad

Install KiCad 9 (`sudo apt install kicad` on Debian or Raspberry Pi OS, or from
[kicad.org](https://www.kicad.org/download/)). Then, from the repository folder:

```sh
kicad pcb/singing_frame.kicad_pro          # the whole project
eeschema pcb/singing_frame.kicad_sch       # just the schematic
pcbnew pcb/singing_frame.kicad_pcb         # just the board
```

`kicad` opens the project window: double-click `singing_frame.kicad_sch` for
the schematic and `singing_frame.kicad_pcb` for the board. Or start KiCad from
the applications menu and use *File → Open Project*.

- **3D view:** in the board editor, press **Alt+3** (*View → 3D Viewer*).
- **Cross-probing:** with both open, clicking a part or net in one highlights it
  in the other.
- **Checks:** *Inspect → Electrical Rules Checker* in the schematic, *Inspect →
  Design Rules Checker* on the board (tick the schematic parity test).

### What's on it

- **Nano:** USB socket at the left edge, so a cable reaches it with the board in
  place. Plug it in with the USB end at the board's left edge.
- **DFPlayer:** the SD card slot faces the right edge, so the card comes out
  without unplugging anything. The notch points left, toward the Nano.
- **BATTERY** screw terminal (bottom left): red wire to **+**, black to **−**. The
  wire openings face the board edge.
- **SPEAKER:** two connectors in parallel, below the DFPlayer. Plug the
  speaker into the **JST PH socket (J8)** if it has a JST PH 2.0 mm plug, or onto
  the **2.54 mm header (J5)** with jumper wires. **Connect only one speaker**:
  two in parallel would load the DFPlayer's output with 4 Ω. Either wire can
  go on either pin. (DFRobot's datasheet labels pin 6 SPK2 and pin 8 SPK1; its
  photo shows them the other way round. The output is bridged, so the speaker
  works either way.)
- **SW1**, a 12 mm push button, and the **BUTTON** header are wired in parallel:
  use the soldered button, a button on wires plugged onto the header, or both.

### 3D-printed case

[`case/`](case/README.md) has a printable box for this PCB, the speaker, the battery
holder and a button on the top edge. It has not been test-printed yet; print the
small fit test first.

### Changes from the breadboard version 2

- **Q1 is an AO3401A P-channel MOSFET** instead of the S8550: the upgrade the
  [PDF](docs/v2/soft-power-latch.pdf) recommends. It drops about 0.02 V instead
  of 0.3 V, so the boards get nearly the full battery voltage, and it needs no
  base current, so R1 is gone. Its gate goes where the S8550's base (via R1) went.
- All the small parts are surface-mount, for JLCPCB to place.
- The firmware is unchanged: use `v2/main.cpp` (`-e nano_v2`).

As before, **turn the battery holder's switch off before plugging in USB.** With
the MOSFET, USB power can also reach the battery through Q1's built-in diode.

### Connections

| Net | Connects |
|-----|----------|
| BAT+ | Battery terminal +, Q1 source, R2 |
| CTRL | Q1 gate, R2, Q2 collector, D1 anode |
| VSW (switched +) | Q1 drain, Nano 5V, DFPlayer VCC, C1 + |
| HOLD | Nano A0, R3 |
| Q2B | R3, R4, Q2 base |
| BTN | D1 cathode, D2 cathode, SW1, BUTTON header pin 1 |
| D3 | Nano D3, D2 anode |
| D11 / DF_RX | Nano D11, R5 (1 kΩ), DFPlayer RX |
| D10 | Nano D10, DFPlayer TX |
| SPK1, SPK2 | DFPlayer SPK1/SPK2, SPEAKER header J5 and JST PH socket J8 (pin 2 = SPK1, pin 1 = SPK2 on both) |
| GND | Battery −, Q2 emitter, R4, C1 −, SW1, BUTTON pin 2, Nano GND, DFPlayer GND (both) |

### Parts (all from JLCPCB / LCSC)

| Ref | Part | LCSC | JLCPCB type |
|-----|------|------|-------------|
| Q1 | AO3401A P-MOSFET, SOT-23 | C15127 | Basic |
| Q2 | MMBT3904 NPN, SOT-23 | C20526 | Basic |
| D1, D2 | 1N4148W, SOD-123 | C81598 | Basic |
| R2, R4 | 100 kΩ 0805 | C149504 | Basic |
| R3 | 10 kΩ 0805 | C17414 | Basic |
| R5 | 1 kΩ 0805 | C17513 | Basic |
| C1 | 470 µF 16 V electrolytic, SMD 8×10 mm | C2858857 | Extended |
| SW1 | Omron B3F-4055, 12 × 12 mm push button | C84931 | Extended |
| J1, J2 | 1×15 female header, 2.54 mm (Nano) | C22373901 | Extended |
| J3, J4 | 1×8 female header, 2.54 mm (DFPlayer) | C22373894 | Extended |
| J5, J7 | 1×2 male header, 2.54 mm (speaker, button) | C32713268 | Extended |
| J6 | KF301-5.0-2P screw terminal | C474881 | Extended |
| J8 | JST PH B2B-PH-K-S(LF)(SN), 2-pin, 2.0 mm, vertical, through-hole (speaker) | C131337 | Extended |

Stock and Basic/Extended status were checked on JLCPCB in December 2026; they
change, so the order page has the final word. Each Extended part type adds a
small loading fee.

### Ordering from JLCPCB

The files are in `pcb/jlcpcb/`:

| File | Upload as |
|------|-----------|
| `singing_frame_gerbers.zip` | The PCB: Gerbers, plus separate drill files for plated (PTH) and unplated (NPTH, the mounting holes) holes |
| `bom.csv` | Assembly bill of materials |
| `cpl.csv` | Assembly placement (pick and place) |

1. On jlcpcb.com, start a PCB order and upload `singing_frame_gerbers.zip`.
   The defaults are fine: 2 layers, 1.6 mm, HASL, any colour.
2. Turn on **PCB Assembly**, top side. The sockets, terminal, button, headers and JST socket
   are through-hole: JLCPCB's **Standard** assembly can solder those; **Economic**
   does only the surface-mount parts, leaving you to solder the through-hole
   ones yourself (easy, and cheaper).
3. Upload `bom.csv` and `cpl.csv`, and check that each line matched its LCSC part.
4. **Check the placement preview carefully.** KiCad and JLCPCB sometimes disagree
   about which way round a part is. In the preview, check:
   - **Q1 and Q2:** the single pin of each SOT-23 points right.
   - **D1 and D2:** the stripe (cathode) is on the right-hand end of both,
     matching the board's silkscreen.
   - **C1:** the **+** side faces left, next to the "+" mark.
   - The sockets, terminal, button and headers sit over their holes.
   - **J8 (JST PH socket):** over its two holes, beside the vertical SPEAKER
     label, with its slotted side (the side the plug's wires leave from)
     facing the right-hand board edge, as on the silkscreen outline.
   If anything is turned, rotate it in the preview (90° steps) before ordering.

### Checking the design

Four checks, all runnable with what KiCad installs:

```sh
kicad-cli sch erc pcb/singing_frame.kicad_sch                        # 1. the schematic
kicad-cli pcb drc --schematic-parity pcb/singing_frame.kicad_pcb     # 2. copper, and board vs schematic
python3 pcb/check_board.py                                           # 3. every pin against the circuit
python3 pcb/sim/latch_sim.py                                         # 4. the power latch, simulated
```

1. **Electrical rules check:** nothing in the schematic is left dangling, and
   every unused socket pin is marked as unused. Expect 0 violations.
2. **Design rule check, with schematic comparison:** tracks and pads are far
   enough apart and every connection is actually made in copper; and every
   part, value, footprint and pad connection on the board matches the
   schematic. Expect 0 violations, 0 unconnected and 0 schematic parity issues.
   The schematic and the board are written out separately (in
   `generate_schematic.py` and `generate_pcb.py`), so a mistake in one shows up
   here: reversing D2 in either gives two parity errors. The schematic script
   also traces its own wires before writing, and stops if they don't join
   exactly the right pins.
3. **Board check:** compares all 44 connections with the version 2 circuit, which
   is written out separately in the script from the schematic and the Nano and
   DFPlayer pinouts. It finds shorts, missing or stray connections, and checks
   that the sockets' pin spacing and orientation match the modules.
4. **Simulation:** runs the latch in ngspice (its library comes with KiCad) with
   models of the AO3401A, MMBT3904 and 1N4148, the battery, and the Nano and
   DFPlayer as a load. It presses the button, lets the Nano latch the power,
   presses again mid-song, ends the song, and checks each step:

   | Check | Fresh (4.8 V) | Tired (3.6 V) | Loud (250 mA) |
   |-------|---------------|---------------|---------------|
   | Current when off | 0.007 µA | 0.006 µA | 0.007 µA |
   | Switched + while on | 4.78 V | 3.59 V | 4.71 V |
   | Q1 voltage drop | 3 mV | 3 mV | 16 mV |
   | D3 pressed / released | 0.49 V / 4.78 V | 0.47 V / 3.58 V | 0.49 V / 4.71 V |
   | Off after the song | yes | yes | yes |

   A tap too short for the Nano to boot (30 ms) correctly doesn't latch. The
   simulation also fails as it should when the hold resistor is left out or
   either diode is reversed. It writes a trace of the first case to
   `pcb/sim/latch_sim.csv` for plotting. To see it as graphs, simulate in
   KiCad (below).

### Simulating in KiCad

[<img src="docs/pcb/latch_sim.png" alt="KiCad simulation schematic of the power latch: battery V1 and R6, Q1, R2, D1, Q2, R3, R4, C1, the button S1 pressed by a timed source V2, and stand-ins for the Nano and DFPlayer" width="800">](docs/pcb/latch_sim.pdf)

The same latch, set up for KiCad's simulator (`pcb/sim/latch_sim.kicad_sch`).
It's the board's latch parts plus stand-ins for what can't be simulated:

- **Battery:** V1 (4.8 V) and R6 (0.3 Ω inside the batteries).
- **Button:** a switch, S1, pressed by a timed source, V2: at 0.2 s for 0.3 s to
  turn on, and at 1.2 s for 0.1 s mid-song.
- **Nano and DFPlayer** (dashed box): R7 is the 40 mA they draw; R8 is D3's
  pull-up inside the Nano; D4–D6 are the Nano's input-protection diodes; B1 is
  the "firmware", driving A0 high from boot (0.28 s) until the song ends (2.0 s),
  but only while the switched rail is up.

To run it:

```sh
kicad pcb/sim/latch_sim.kicad_pro
```

1. Open the schematic, then **Inspect → Simulator**.
2. Click **Run** (the green arrow). It runs the 3-second sequence (the
   `.tran` line on the sheet).
3. Click **Probe**, then click wires on the schematic to plot them. Good ones
   to try: **VSW** (switched +: on at 0.2 s, off at 2.0 s), **CTRL** (low while
   on), **D3** (dips at each press) and **A0**.

To try other conditions, double-click a part and change its value: V1 to 3.6
for tired batteries, R7 to 18 for loud playback (250 mA), or the timing in
V2's or B1's simulation settings.

The models are in `pcb/sim/latch_models.lib`, shared with `latch_sim.py`, so
the two can't drift apart. To check that the KiCad schematic behaves like the
script's circuit, run `python3 pcb/sim/latch_sim.py --kicad`: it exports the
schematic as KiCad hands it to the simulator and runs the same checks. They
all pass, with the same numbers as the fresh-battery case above. The sheet is
generated by `pcb/sim/generate_sim_schematic.py`.

**Module measurements, checked against the makers' drawings:**

| | Board says | Source |
|---|---|---|
| Nano rows apart | 15.24 mm | Arduino Nano datasheet (A000005), section 6 |
| Nano pin pitch, pins per row | 2.54 mm, 15 | same |
| DFPlayer rows apart | 18.03 mm (710 mil) | DFRobot [DFR0299 dimension drawing](https://dfimg.dfrobot.com/wiki/20532/DFR0299_mp3-player-module_dimension_v1.1.jpg) and [datasheet](https://dfimg.dfrobot.com/wiki/20532/DFR0299_mp3-player-module_datasheet_V1.0.pdf) figure 5.1 (MP3-TF-16P) |
| DFPlayer pin pitch, pins per row | 2.54 mm, 8 | same |
| DFPlayer pin order | VCC, RX, TX, DAC_R, DAC_L, SPK2, GND, SPK1 | datasheet table 2.2 |

The DFPlayer's rows are 18.03 mm apart, not a multiple of 2.54 mm: on a
breadboard (17.78 mm) the pins just flex a little. Clones can differ slightly, so
it's worth a quick check with a ruler or calipers.

**What these can't check:** the parts' exact pinouts on the order page, and the
firmware. Before ordering several boards, build one and test it on
the breadboard supply first (see [Testing with the breadboard
supply](#testing-with-the-breadboard-supply)).

### Editing the board

The schematic and board are generated by scripts, so changes are made there:

```sh
python3 pcb/generate_schematic.py   # writes pcb/singing_frame.kicad_sch (and its symbols)
python3 pcb/generate_pcb.py         # writes pcb/singing_frame.kicad_pcb
kicad-cli sch erc pcb/singing_frame.kicad_sch                      # expect 0 violations
kicad-cli pcb drc --schematic-parity pcb/singing_frame.kicad_pcb   # expect 0 of everything
python3 pcb/check_board.py          # every pin against the circuit
python3 pcb/sim/generate_sim_schematic.py   # the simulation sheet (if the latch changed)
python3 pcb/sim/latch_sim.py --kicad        # and check it
python3 pcb/export_jlcpcb.py        # Gerbers, BOM, CPL, renders and schematic images
```

You can also edit in KiCad (see [Opening in KiCad](#opening-in-kicad)), but
the next script run will overwrite those edits. Once you've edited in KiCad, keep editing in KiCad (*Tools → Update PCB
from Schematic* carries schematic changes to the board). To open it in **EasyEDA Pro**,
use *File → Import → KiCad*. EasyEDA's importer may lag behind KiCad 9's file
format; if the import fails, order with the files above, which JLCPCB takes
directly.

## microSD card

- FAT16 or FAT32 (MBR partition table), up to 32 GB.
- Put MP3 files in the root, named `0001.mp3`, `0002.mp3`, … The DFPlayer plays
  them in the order they were **copied** onto the card, so copy them one at a time
  in order (or format the card first).

### Christmas songs

`audio/` holds two ready-made tracks, synthesized by `tools/make_songs.py` from
the public-domain melodies (no recordings involved):

| File | Song | Length |
|------|------|--------|
| `0001.mp3` | Jingle Bells (chorus, with sleigh bells) | 24 s |
| `0002.mp3` | We Wish You a Merry Christmas (verse) | 12 s |

To regenerate them (needs `numpy` and `ffmpeg`):

```sh
python3 tools/make_songs.py        # writes audio/0001.mp3 and audio/0002.mp3
```

To load them onto the card from Linux:

1. Put the microSD card in a USB reader and plug it in.
2. Find it with `lsblk -o NAME,SIZE,TRAN,FSTYPE,FSVER,MOUNTPOINTS`: a `usb` disk
   (e.g. `sda`) with a `vfat` partition. Check the size so you don't pick the
   wrong disk.
3. Optional, to start clean (erases the card; `sda1` is the partition from step 2):

   ```sh
   sudo umount /dev/sda1
   sudo mkfs.vfat -F 32 -n DFPLAYER /dev/sda1
   ```

   Then unplug and replug the reader so it mounts again.
4. Delete anything else on the card, including Windows' hidden
   `System Volume Information` folder, which can throw off the track numbering.
5. Copy the tracks one at a time, in order (replace the mount point with yours):

   ```sh
   CARD=/media/$USER/DFPLAYER
   for f in audio/0001.mp3 audio/0002.mp3; do cp "$f" "$CARD/" && sync; done
   ```

6. Eject (`udisksctl unmount -b /dev/sda1`) and move the card to the DFPlayer.
   First button press plays Jingle Bells, second plays We Wish You a Merry
   Christmas.

## Board test (do this first)

`hello/hello.cpp` blinks the Nano's built-in LED (D13, marked "L") once a second
and prints `Blink 1`, `Blink 2`, … to the serial monitor. It needs nothing but a
USB cable, so it checks the board, cable, driver and upload before any wiring.

```sh
pio run -e hello -t upload
pio device monitor         # Ctrl+C to exit
```

Old-bootloader clone? Use `-e hello_old`. If the port isn't found, check that your
user is in the `dialout` group (`groups`); if not, `sudo usermod -aG dialout $USER`
and log out and back in.

## Settings

In `src/main.cpp` (version 1) or `v2/main.cpp` (version 2): `VOLUME` (0–30), pin
numbers, debounce time. Version 2 also has `MAX_ON_MS`, the longest it stays on.

## References

Copies of the datasheets are in [`docs/datasheets/`](docs/datasheets/README.md),
with what each one is used for.

**Arduino Nano**
- [Product docs](https://docs.arduino.cc/hardware/nano/)
- [Datasheet](https://docs.arduino.cc/resources/datasheets/A000005-datasheet.pdf)
- [Full pinout](https://docs.arduino.cc/resources/pinouts/A000005-full-pinout.pdf)
- [Schematic](https://docs.arduino.cc/resources/schematics/A000005-schematics.pdf)
  (the official board uses an FT232 USB chip; most clones, including the one used
  here, use a CH340, but are otherwise the same)

**ATmega328P** (the Nano's microcontroller)
- [Datasheet](https://ww1.microchip.com/downloads/aemDocuments/documents/MCU08/ProductDocuments/DataSheets/ATmega48A-PA-88A-PA-168A-PA-328-P-DS-DS40002061B.pdf)
  (covers the 48/88/168/328 family; see *I/O Ports* for pull-ups, *USART0* for
  serial, and *Memory Programming* for flash / `PROGMEM`)
- [Product page](https://www.microchip.com/en-us/product/ATmega328P)
