// The parts of the ATmega328P this project uses, without the Arduino framework.
// README.md in this folder explains how each one works.
#pragma once

#include <avr/pgmspace.h>
#include <stdint.h>

namespace hal {

// Sets the hold pin HIGH, then sets up the other pins, timers and serial ports.
void begin();

// Power latch (A0): true keeps the power on, false lets it go.
void holdPower(bool on);
// Button (D3): true while pressed. Not debounced.
bool buttonDown();

// Milliseconds since start-up. Wraps after 49 days; subtracting two times still
// gives the right answer across the wrap.
uint32_t millis();
// Waits. Interrupts keep running, so received bytes are still stored.
void delayMs(uint16_t ms);

// Serial port to the DFPlayer: 9600 baud, 8 data bits, no parity, 1 stop bit, on
// D10 (receive) and D11 (send).
void mp3Write(uint8_t byte);  // waits for the byte before it to finish
void mp3Flush();              // waits until everything has been sent
bool mp3Read(uint8_t& byte);  // false if nothing has arrived

// Messages to the computer over USB, 115200 baud
void print(PGM_P text);       // text in flash; PRINT("...") is the easy way
void print(uint16_t number);
void printFlush();            // waits until everything has been sent

}  // namespace hal

// Prints a string literal and keeps it in flash only, not in the 2 KB of RAM.
#define PRINT(text) hal::print(PSTR(text))
