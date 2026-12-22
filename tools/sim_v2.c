// Runs a version 2 firmware in the simavr simulator, wired to a pretend
// DFPlayer and button, and checks what it does. No hardware needed.
//
//   sudo apt install simavr libsimavr-dev
//   gcc -O2 -o /tmp/sim_v2 tools/sim_v2.c -lsimavr -lm
//   pio run -e nano_v2_bare
//   /tmp/sim_v2 .pio/build/nano_v2_bare/firmware.hex
//
// Options after the .hex file:
//   baud=9600   the pretend DFPlayer's speed, to test a clock that is off
//   dead        the DFPlayer never answers: checks the 5 minute limit (slow)
//
// The pretend DFPlayer works on the real pin levels, bit by bit, so this also
// tests the firmware's software serial port. It does not simulate the latch
// circuit: the power stays on after A0 goes LOW, as it does on USB.

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <simavr/avr_eeprom.h>
#include <simavr/avr_ioport.h>
#include <simavr/avr_uart.h>
#include <simavr/sim_avr.h>
#include <simavr/sim_hex.h>

#define MS 16000ull  // clock cycles in a millisecond at 16 MHz

static avr_t *avr;
static double bitCycles = 16e6 / 9600;
static int dead = 0, failures = 0;

// --- What the firmware did ---
static int hold = 0;
static avr_cycle_count_t holdUpAt = 0, holdDownAt = 0;
static int plays = 0, lastTrack = 0, stops = 0, volume = -1, counts = 0, badFrames = 0;

static double ms(void) { return (double)avr->cycle / MS; }

// Prints PASS or FAIL for one expectation and counts the failures.
static void check(int ok, const char *what) {
  printf("%s  %9.1f ms  %s\n", ok ? "PASS" : "FAIL", ms(), what);
  if (!ok) failures++;
}

// --- DFPlayer sending to the Nano (D10 = PB2) ---
static uint8_t out[1024];
static avr_cycle_count_t outAt[1024];  // earliest start time of each byte
static int outHead = 0, outTail = 0, outBit = -1;
static double outNext = 0;

// Queues a message from the DFPlayer, to be sent after a delay.
static void reply(uint8_t cmd, uint16_t v, int afterMs) {
  uint8_t f[10] = {0x7E, 0xFF, 6, cmd, 0, v >> 8, v, 0, 0, 0xEF};
  uint16_t sum = 0;
  for (int i = 1; i < 7; i++) sum += f[i];
  sum = -sum;
  f[7] = sum >> 8;
  f[8] = sum;
  for (int i = 0; i < 10; i++) {
    out[outTail] = f[i];
    outAt[outTail] = avr->cycle + afterMs * MS;
    outTail = (outTail + 1) % 1024;
  }
}

// Called every simulated instruction: moves D10 when the next bit is due.
static void sendBits(void) {
  avr_irq_t *pin = avr_io_getirq(avr, AVR_IOCTL_IOPORT_GETIRQ('B'), 2);
  if (outBit < 0) {
    if (outHead == outTail || avr->cycle < outAt[outHead]) return;
    outBit = 0;
    outNext = avr->cycle;
  }
  if (avr->cycle < outNext) return;
  if (outBit == 10) {
    outBit = -1;
    outHead = (outHead + 1) % 1024;
    return;
  }
  int level = outBit == 0 ? 0 : outBit == 9 ? 1 : (out[outHead] >> (outBit - 1)) & 1;
  avr_raise_irq(pin, level);
  outBit++;
  outNext += bitCycles;
}

// --- DFPlayer receiving from the Nano (D11 = PB3) ---
static int txLevel = 1, inBit = -1, inLen = 0;
static uint8_t inByte, in[10];
static double inNext;

// Acts on a complete command from the Nano, as a real DFPlayer would.
static void command(const uint8_t *f) {
  uint16_t sum = 0, v = f[5] << 8 | f[6];
  for (int i = 1; i < 7; i++) sum += f[i];
  sum = -sum;
  if (f[0] != 0x7E || f[1] != 0xFF || f[2] != 6 || f[9] != 0xEF || (f[7] << 8 | f[8]) != sum) {
    badFrames++;
    return;
  }
  printf("      %9.1f ms  -> command %02X value %d\n", ms(), f[3], v);
  if (f[3] == 0x03) plays++, lastTrack = v;
  if (f[3] == 0x06) volume = v;
  if (f[3] == 0x16) stops++;
  if (f[3] == 0x48) counts++;
  if (dead) return;
  if (f[4]) reply(0x41, 0, 10);
  if (f[3] == 0x48) reply(0x48, 3, 12);  // three files on the card
}

// Called every simulated instruction: samples D11 in the middle of each bit.
static void receiveBits(void) {
  if (inBit < 0) {
    if (txLevel) return;
    inBit = 0;
    inNext = avr->cycle + 1.5 * bitCycles;
  }
  if (avr->cycle < inNext) return;
  inNext += bitCycles;
  if (inBit < 8) {
    inByte = inByte >> 1 | (txLevel ? 0x80 : 0);
    inBit++;
    return;
  }
  inBit = -1;
  if (!txLevel) {
    badFrames++;
    inLen = 0;
    return;
  }
  in[inLen++] = inByte;
  if (inLen == 10) {
    command(in);
    inLen = 0;
  }
}

// Called by simavr when D11 changes, when A0 changes, and for each USB character.
static void onTx(struct avr_irq_t *irq, uint32_t v, void *p) { txLevel = v; }

static void onHold(struct avr_irq_t *irq, uint32_t v, void *p) {
  if (v && !hold) holdUpAt = avr->cycle;
  if (!v && hold) holdDownAt = avr->cycle;
  hold = v;
}

static void onUsb(struct avr_irq_t *irq, uint32_t v, void *p) {
  static char line[128];
  static int n = 0;
  if (v == '\n' || n == 127) {
    line[n] = 0;
    printf("      %9.1f ms  \"%s\"\n", ms(), line);
    n = 0;
  } else if (v != '\r') {
    line[n++] = v;
  }
}

// Runs the chip for this many simulated milliseconds.
static void run(double forMs) {
  avr_cycle_count_t end = avr->cycle + forMs * MS;
  while (avr->cycle < end) {
    int state = avr_run(avr);
    if (state == cpu_Done || state == cpu_Crashed) {
      printf("FAIL  the simulated chip crashed\n");
      exit(1);
    }
    sendBits();
    receiveBits();
  }
}

// Presses (1) or releases (0) the button on D3.
static void button(int down) {
  avr_raise_irq(avr_io_getirq(avr, AVR_IOCTL_IOPORT_GETIRQ('D'), 3), !down);
}

int main(int argc, char **argv) {
  if (argc < 2) return fprintf(stderr, "usage: sim_v2 firmware.hex [baud=N] [dead]\n"), 2;
  for (int i = 2; i < argc; i++) {
    if (!strncmp(argv[i], "baud=", 5)) bitCycles = 16e6 / atof(argv[i] + 5);
    if (!strcmp(argv[i], "dead")) dead = 1;
  }
  setvbuf(stdout, NULL, _IOLBF, 0);

  avr = avr_make_mcu_by_name("atmega328p");
  avr_init(avr);
  avr->frequency = 16000000;
  uint32_t size, start;
  uint8_t *code = read_ihex_file(argv[1], &size, &start);
  if (!code) return 2;
  memcpy(avr->flash + start, code, size);
  avr->codeend = start + size;

  uint32_t flags = 0;  // don't let simavr print the serial output itself
  avr_ioctl(avr, AVR_IOCTL_UART_SET_FLAGS('0'), &flags);
  avr_irq_register_notify(avr_io_getirq(avr, AVR_IOCTL_UART_GETIRQ('0'), UART_IRQ_OUTPUT), onUsb, NULL);
  avr_irq_register_notify(avr_io_getirq(avr, AVR_IOCTL_IOPORT_GETIRQ('B'), 3), onTx, NULL);
  avr_irq_register_notify(avr_io_getirq(avr, AVR_IOCTL_IOPORT_GETIRQ('C'), 0), onHold, NULL);
  avr_raise_irq(avr_io_getirq(avr, AVR_IOCTL_IOPORT_GETIRQ('B'), 2), 1);

  button(1);  // the press that switches the power on
  run(5);
  check(hold, "holds the power on");
  printf("      A0 went HIGH %.0f us after the chip started\n", holdUpAt / 16.0);

  if (dead) {
    run(395);
    button(0);
    run(299000);
    check(hold && plays == 1, "still on just before 5 minutes");
    run(10000);
    check(!hold, "time limit switches off without a DFPlayer");
    return failures != 0;
  }

  run(395);
  button(0);
  run(800);
  reply(0x3F, 2, 0);  // card online
  run(700);
  check(volume == 15, "sets the volume to 15");
  check(counts >= 1, "asks for the number of tracks");
  check(plays == 1 && lastTrack == 1, "plays track 1");
  run(2000);
  check(hold && stops == 0, "letting go of the button doesn't stop it");

  reply(0x3D, 1, 0);  // song finished; real players send it twice
  reply(0x3D, 1, 0);
  run(500);
  check(!hold, "switches off when the song ends");
  run(1500);

  button(1); run(3); button(0); run(3); button(1);  // a bouncing press
  run(200);
  button(0);
  run(500);
  check(hold && plays == 2 && lastTrack == 2, "next press plays track 2, once");

  button(1);
  run(200);
  check(!hold, "a press while playing switches off");
  button(0);
  run(1500);

  for (int i = 0; i < 2; i++) {
    button(1); run(100); button(0); run(700);
    if (i == 0) {
      check(lastTrack == 3, "then track 3");
      for (int k = 0; k < 7; k++) reply(0x4E, k, 0);  // unrelated messages, back to back
      out[outTail] = 0x55, outAt[outTail] = avr->cycle, outTail = (outTail + 1) % 1024;  // noise
      reply(0x3D, 3, 0);
      run(2500);
      check(!hold, "finds the end message after a burst and a noise byte");
    }
  }
  check(lastTrack == 1 && hold, "then track 1 again");

  reply(0x40, 6, 0);  // error: file not found
  run(300);
  check(!hold, "a DFPlayer error switches off");
  check(badFrames == 0, "every command was well formed");
  printf("%s\n", failures ? "FAILED" : "ALL PASSED");
  return failures != 0;
}
