# Singing picture frame

Arduino Nano + DFPlayer Mini + 8 Ω speaker + push button. Press the button to play
the next track on the microSD card; press again while it plays to stop.

## Wiring

Power comes from a breadboard supply (6.5–9 V barrel jack, both jumpers on **5V**).

Seen from above, with the Nano's USB socket and the DFPlayer's notch both at the top.
Wire numbers match the table.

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

Make sure neither speaker wire touches GND.

## microSD card

- FAT32, up to 32 GB.
- Put MP3 files in the root, named `0001.mp3`, `0002.mp3`, … The DFPlayer plays
  them in the order they were **copied** onto the card, so copy them one at a time
  in order (or format the card first).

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
