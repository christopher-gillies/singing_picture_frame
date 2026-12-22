# 3D-printed case

A standalone box for the [version 2 PCB](../README.md), the speaker, a 3 × AA
holder and a push button on the top edge. Outside it is about 118 × 138 × 36 mm,
so it fits a 180 mm print bed and hides behind a 5 × 7 in photo.

![Preview](preview.png)

**Not test-printed yet.** The PCB positions come from the KiCad file. The speaker
size is an estimate from photos, and the battery holder is a common size
(70 × 49 × 19.6 mm). Measure yours first, change the values at the top of
`case.scad`, and run `./export.sh`.

| File in `stl/` | What it is |
|---|---|
| `fit_test.stl` | Speaker corner and button hole. **Print this first** |
| `box.stl` | The box. Its front face, with the speaker grille, is on the bed |
| `lid.stl` | The back. Outside face on the bed |
| `clamp.stl` | Bar that holds the speaker in |

**Printing:** PLA or PETG, 0.2 mm layers, 3 walls, 15–20% infill. The files are
already the right way up and need no supports.

**Also needed:**

- M3 screws, which cut their own threads: 4 × 6 mm for the PCB, 2 × 8 mm for the
  clamp, 4 × 12 mm for the lid
- A momentary (not latching) push button for a 12 mm hole, no more than 25 mm deep
  behind the panel, on two wires to the PCB's BUTTON header
- Thin foam: behind the speaker and on top of the battery holder

**Assembly:**

1. Speaker face down in its pocket, foam on its back, then the clamp.
2. Button through the top edge. Plug its wires onto the BUTTON header.
3. PCB onto its four posts, USB toward the hole in the side.
4. Battery holder into its bay, foam on top, then the lid.

**Turn the battery holder's switch off before plugging in USB.** The USB hole can
be reached with the lid on, but the switch can't, so take the lid off first.
Set `usb_hole = false` to leave the hole out.
