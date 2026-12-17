# Singing picture frame

Arduino Nano + DFPlayer Mini + 8 Ω speaker + push button. Press the button to play
the next track on the microSD card; press again while it plays to stop.

## Demo

**[▶ Watch the demo video](docs/demo.mp4)** (39 s, with sound): the breadboard
prototype playing the Christmas songs from `audio/`.

<img src="docs/prototype.jpg" alt="Assembled breadboard prototype: power supply at the top, DFPlayer Mini with microSD card, push button, Arduino Nano at the bottom, speaker on the left" width="400">

## Wiring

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
| 7    | DFPlayer SPK1 (left, 6th)     | Speaker wire                              |
| 8    | DFPlayer SPK2 (left, 8th)     | Other speaker wire                        |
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
| 7    | Speaker wire                 | **a35** (SPK1)                                       |
| 8    | Other speaker wire           | **a37** (SPK2)                                       |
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

## Build and upload

**Unplug wire 1 first.** USB then powers the Nano; the breadboard supply powers
only the DFPlayer. Leave wire 2 in place so both share ground. Unplug USB before
putting wire 1 back.

```sh
pio run -t upload          # build and flash
pio device monitor         # serial log at 115200 baud
```

If upload fails with `stk500_recv(): programmer is not responding`, your Nano has
the old bootloader:

```sh
pio run -e nano_old -t upload
```

## Settings

In `src/main.cpp`: `VOLUME` (0–30), pin numbers, debounce time.

## References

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
