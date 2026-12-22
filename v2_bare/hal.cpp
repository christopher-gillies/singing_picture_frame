// Section numbers refer to docs/datasheets/ATmega328P.pdf.

#include "hal.h"

#include <avr/interrupt.h>
#include <avr/io.h>
#include <stdlib.h>
#include <util/atomic.h>

namespace {

// Nano pin -> ATmega328P port bit (docs/datasheets/Arduino-Nano-schematic.pdf)
constexpr uint8_t HOLD = _BV(PC0);    // A0,  port C
constexpr uint8_t BUTTON = _BV(PD3);  // D3,  port D
constexpr uint8_t MP3_RX = _BV(PB2);  // D10, port B (pin change interrupt PCINT2)
constexpr uint8_t MP3_TX = _BV(PB3);  // D11, port B

// --- Clock -----------------------------------------------------------------

volatile uint32_t ticks = 0;  // milliseconds, counted by Timer0's interrupt

// --- DFPlayer serial port --------------------------------------------------
//
// The chip's only hardware serial port is wired to USB, so this one is made
// with Timer1, which counts freely at 2 MHz. Compare unit A times the bits
// coming in and compare unit B the bits going out, so both can run at once.

constexpr uint16_t BIT_TICKS = (F_CPU / 8 + 9600 / 2) / 9600;  // 208 (0.2% fast)

volatile uint16_t txFrame = 0;  // bits still to send, lowest first; 0 = idle

// Used only by the receive interrupts
uint8_t rxByte = 0;  // bits so far; they arrive lowest first
uint8_t rxBit = 0;  // 0..7 data bits, 8 stop bit

constexpr uint8_t RX_SIZE = 64;  // six DFPlayer messages; a power of two
// Ring buffer of received bytes. It is empty when head and tail are equal. Each
// index is one byte with one writer, so no locking is needed.
volatile uint8_t rxBuffer[RX_SIZE];
volatile uint8_t rxHead = 0;  // written by the interrupt
volatile uint8_t rxTail = 0;  // written by mp3Read()

// --- USB serial port -------------------------------------------------------

bool usbUsed = false;  // TXC0 is never set if nothing was ever sent

// Waits for room, then sends one character (section 19.6).
void usbWrite(char c) {
  while (!(UCSR0A & _BV(UDRE0))) {}
  UCSR0A = _BV(U2X0) | _BV(TXC0);  // writing 1 clears "transmit complete"
  UDR0 = c;
  usbUsed = true;
}

}  // namespace

// --- Interrupts ------------------------------------------------------------

// Once per millisecond.
ISR(TIMER0_COMPA_vect) { ticks = ticks + 1; }

// The receive line changed. If it fell, a start bit is beginning.
ISR(PCINT0_vect) {
  if (PINB & MP3_RX) return;
  OCR1A = TCNT1 + BIT_TICKS + BIT_TICKS / 2;  // middle of the first data bit
  rxBit = 0;
  TIFR1 = _BV(OCF1A);  // forget an old match (writing 1 clears the flag)
  TIMSK1 |= _BV(OCIE1A);
  PCMSK0 = 0;  // ignore the edges inside the byte
}

// The middle of a received bit.
ISR(TIMER1_COMPA_vect) {
  OCR1A += BIT_TICKS;
  const bool high = PINB & MP3_RX;
  if (rxBit < 8) {
    rxByte >>= 1;
    if (high) rxByte |= 0x80;
    rxBit++;
    return;
  }
  if (high) {  // a valid stop bit
    const uint8_t next = (rxHead + 1) % RX_SIZE;
    if (next != rxTail) {
      rxBuffer[rxHead] = rxByte;
      rxHead = next;
    }
  }
  TIMSK1 &= ~_BV(OCIE1A);
  PCIFR = _BV(PCIF0);
  PCMSK0 = MP3_RX;  // watch for the next start bit
}

// The start of a bit to send.
ISR(TIMER1_COMPB_vect) {
  OCR1B += BIT_TICKS;
  if (txFrame & 1) {
    PORTB |= MP3_TX;
  } else {
    PORTB &= ~MP3_TX;
  }
  txFrame = txFrame >> 1;
  if (txFrame == 0) TIMSK1 &= ~_BV(OCIE1B);
}

namespace hal {

void begin() {
  // First thing: latch the power on. Level before direction, so there is no
  // LOW pulse.
  PORTC = HOLD;
  DDRC = HOLD;

  PORTD = BUTTON;  // input with pull-up
  DDRD = 0;
  PORTB = MP3_TX | MP3_RX;  // sending idles HIGH; receiving has a pull-up
  DDRB = MP3_TX;

  // Every register is written in full, because the bootloader leaves some of
  // these set.

  // Timer0: an interrupt every millisecond (16 MHz / 64 / 250). CTC mode, which
  // restarts the count at OCR0A (section 14.7.2).
  TCCR0A = _BV(WGM01);
  OCR0A = F_CPU / 64 / 1000 - 1;
  TCNT0 = 0;
  TIMSK0 = _BV(OCIE0A);
  TCCR0B = _BV(CS01) | _BV(CS00);

  // Timer1: counts freely at 16 MHz / 8 and wraps (section 15.9.1)
  TCCR1A = 0;
  TIMSK1 = 0;
  TCCR1B = _BV(CS11);

  // Interrupt when D10 changes (section 12.2)
  PCMSK0 = MP3_RX;
  PCIFR = _BV(PCIF0);
  PCICR = _BV(PCIE0);

  // USB serial: 8 data bits, send only. 16 MHz / 8 / (16 + 1) = 117647 baud, 2.1%
  // over 115200, which is the closest setting (section 19.11).
  UBRR0 = 16;
  UCSR0A = _BV(U2X0);
  UCSR0C = _BV(UCSZ01) | _BV(UCSZ00);
  UCSR0B = _BV(TXEN0);

  sei();
}

void holdPower(bool on) {
  if (on) {
    PORTC |= HOLD;
  } else {
    PORTC &= ~HOLD;
  }
}

bool buttonDown() { return !(PIND & BUTTON); }

uint32_t millis() {
  // Four bytes take four reads, so keep the interrupt out in between.
  uint32_t now;
  ATOMIC_BLOCK(ATOMIC_RESTORESTATE) { now = ticks; }
  return now;
}

void delayMs(uint16_t ms) {
  const uint32_t start = millis();
  while (millis() - start < ms) {}
}

void mp3Flush() {
  bool busy;
  do {
    ATOMIC_BLOCK(ATOMIC_RESTORESTATE) { busy = txFrame != 0; }
  } while (busy);
}

void mp3Write(uint8_t byte) {
  mp3Flush();
  // TIMSK1 and Timer1's 16-bit registers are shared with the receive interrupts
  // (section 15.3).
  ATOMIC_BLOCK(ATOMIC_RESTORESTATE) {
    // Start bit (0), 8 data bits, stop bit (1), and one more 1 so that the
    // frame only counts as sent once the stop bit is over.
    txFrame = (uint16_t(byte) << 1) | 0x600;
    OCR1B = TCNT1 + 20;  // 10 us from now
    TIFR1 = _BV(OCF1B);
    TIMSK1 |= _BV(OCIE1B);
  }
}

bool mp3Read(uint8_t& byte) {
  const uint8_t tail = rxTail;
  if (tail == rxHead) return false;
  byte = rxBuffer[tail];
  rxTail = (tail + 1) % RX_SIZE;
  return true;
}

void print(PGM_P text) {
  while (const char c = pgm_read_byte(text++)) usbWrite(c);
}

void print(uint16_t number) {
  char digits[6];
  utoa(number, digits, 10);
  for (const char* p = digits; *p; p++) usbWrite(*p);
}

void printFlush() {
  if (!usbUsed) return;
  while (!(UCSR0A & _BV(TXC0))) {}
}

}  // namespace hal
