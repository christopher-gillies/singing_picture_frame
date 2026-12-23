# Version 2 firmware without the Arduino framework

Does the same job as [`v2/main.cpp`](../v2/main.cpp) on the same wiring, but talks to
the ATmega328P directly. It uses only avr-libc, the C library that comes with the
compiler: no Arduino core, SoftwareSerial or DFPlayer library.

```sh
pio run -e nano_v2_bare              # build
pio run -e nano_v2_bare -t upload    # build and flash; old bootloader: nano_v2_bare_old
pio device monitor
```

**Turn the battery holder's switch off before plugging in USB.** To go back to the
Arduino version, upload `nano_v2`. Both keep the track number in the same place.

| | Arduino (`nano_v2`) | This (`nano_v2_bare`) |
|---|---|---|
| Flash | 5882 bytes | 3048 bytes |
| RAM | 366 bytes | 117 bytes |

**Status:** passes the simulator test below, and works on a real Nano on the breadboard.

**[▶ Watch the demo](../docs/v2/demo_bare.mp4)** (28 s, with sound): a press switches it
on and plays a song, a press during the song switches it off, and the next press plays
the next song. The video doesn't show it switching itself off at the end of a song.

## Files

| File | What it does |
|---|---|
| [`main.cpp`](main.cpp) | What the frame does: play, stop, switch off, remember the track |
| [`dfplayer.h`](dfplayer.h), [`dfplayer.cpp`](dfplayer.cpp) | Builds and reads the DFPlayer's 10-byte messages |
| [`hal.h`](hal.h), [`hal.cpp`](hal.cpp) | Pins, clock and serial ports: the only file that touches registers ("hal" = hardware abstraction layer) |

## How the chip is used

Section numbers are from the [ATmega328P datasheet](../docs/datasheets/ATmega328P.pdf).

| Job | Nano pin | Chip | Section |
|---|---|---|---|
| Hold the power on | A0 | PC0, output | 13.2 |
| Button | D3 | PD3, input with pull-up | 13.2 |
| From the DFPlayer | D10 | PB2, pin change interrupt PCINT2, then Timer1 compare A | 12.2, 15.7 |
| To the DFPlayer | D11 | PB3, Timer1 compare B | 15.7 |
| Clock | – | Timer0, one interrupt per millisecond | 14.7.2 |
| Messages over USB | D1 | USART0, 115200 baud | 19.6 |
| Last track | – | EEPROM address 0 | 7.4 |

**The DFPlayer's serial port.** The chip has one hardware serial port and USB uses it,
so this one is made in software. Timer1 counts at 2 MHz, so one bit at 9600 baud is 208
counts:

- **Receiving:** the line falling marks a start bit. Compare A then fires 1.5 bits
  later, in the middle of the first data bit, and once per bit after that.
- **Sending:** compare B fires once per bit and sets the pin.

They run separately, so nothing is missed while a command is being sent.

**DFPlayer messages** are described in section 3 of the
[DFPlayer datasheet](../docs/datasheets/DFPlayer-Mini.pdf). The stop command, 0x16, is
not in it; it comes from
[DFRobot's library](https://github.com/DFRobot/DFRobotDFPlayerMini).

## Test without hardware

[`tools/sim_v2.c`](../tools/sim_v2.c) runs the compiled firmware in the simavr
simulator with a pretend DFPlayer and button. The top of the file says how to run it.
It works on the Arduino version too. It can't test the latch circuit or how a real
DFPlayer behaves.

## Settings

At the top of [`main.cpp`](main.cpp): `VOLUME`, `DEBOUNCE_MS`, `DFPLAYER_BOOT_MS` and
`MAX_ON_MS`. Pins are at the top of [`hal.cpp`](hal.cpp). Changing the button or hold
pin is one line if it stays on the same port. D10 also needs its pin change interrupt
changed.
