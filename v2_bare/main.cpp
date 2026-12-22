// Singing picture frame, version 2, without the Arduino framework
//
// Does the same as v2/main.cpp, on the same wiring, using only avr-libc:
// (see README.md in this folder)
//
//   hal.*       pins, clock and the two serial ports
//   dfplayer.*  the DFPlayer's messages
//   main.cpp    what the frame does
//
// A button press switches the power on (through Q1). The Nano immediately
// sets A0 HIGH, which holds the power on after the button is let go. When the
// song ends, or the button is pressed again, it sets A0 LOW and everything
// switches off. The track number is kept in EEPROM, so each wake-up plays the
// next song.

#include <avr/eeprom.h>

#include "dfplayer.h"
#include "hal.h"

namespace {

constexpr uint8_t VOLUME = 15;  // 0..30; the boards get about 4.2 V
constexpr uint32_t DEBOUNCE_MS = 30;  // the button must be steady this long
// Longest wait for the DFPlayer's "card online" message after power-up.
constexpr uint32_t DFPLAYER_BOOT_MS = 3000;
// Switch off after this long even if "finished" never arrives.
constexpr uint32_t MAX_ON_MS = 5UL * 60UL * 1000UL;

// Last track played. The same address as v2/main.cpp uses.
uint8_t* const EEPROM_TRACK = nullptr;

int16_t trackCount = 0;  // files on the card; 0 or less = not known yet
bool playing = false;
uint32_t onSinceMs = 0;  // when the current song started

// Returns true once per press. Starts as "pressed", so the press that woke
// the frame has to be released before it counts.
bool buttonPressed() {
  static bool lastReading = true;
  static bool stableState = true;
  static uint32_t lastChangeMs = 0;

  const bool reading = hal::buttonDown();
  const uint32_t now = hal::millis();
  if (reading != lastReading) {
    lastChangeMs = now;
    lastReading = reading;
  }
  if (now - lastChangeMs > DEBOUNCE_MS && reading != stableState) {
    stableState = reading;
    return stableState;
  }
  return false;
}

// Plays the track after the last one, going back to 1 after the last file.
void playNext() {
  if (trackCount <= 0) trackCount = dfplayer::trackCount();  // the card may be slow
  const int16_t count = trackCount > 0 ? trackCount : 1;
  // A new chip's EEPROM reads 255, which still gives a valid track.
  const uint8_t track = eeprom_read_byte(EEPROM_TRACK) % count + 1;
  eeprom_update_byte(EEPROM_TRACK, track);
  PRINT("Playing track ");
  hal::print(track);
  PRINT("\r\n");
  dfplayer::play(track);
  playing = true;
  onSinceMs = hal::millis();
}

// Cuts the power. On battery the Nano switches off here. On USB it keeps
// running, so fall back to waiting for the next press.
void powerOff(PGM_P reason) {
  PRINT("Power off: ");
  hal::print(reason);
  PRINT("\r\n");
  hal::printFlush();
  dfplayer::stop();
  playing = false;
  hal::holdPower(false);
  hal::delayMs(1000);
  PRINT("Still running (USB power?); press the button to play again\r\n");
}

// Acts on what the DFPlayer reports by itself.
void handlePlayerEvents() {
  uint16_t value;
  switch (dfplayer::poll(value)) {
    case dfplayer::Event::Finished:
      PRINT("Finished track ");
      hal::print(value);
      PRINT("\r\n");
      if (playing) powerOff(PSTR("song finished"));
      break;
    case dfplayer::Event::CardRemoved:
      trackCount = 0;
      powerOff(PSTR("card removed"));
      break;
    case dfplayer::Event::CardReady:
      trackCount = dfplayer::trackCount();
      break;
    case dfplayer::Event::Error:
      PRINT("DFPlayer error ");
      hal::print(value);
      PRINT("\r\n");
      powerOff(PSTR("DFPlayer error"));
      break;
    case dfplayer::Event::None:
      break;
  }
}

// The DFPlayer powers up together with the Nano and sends a message once it
// has read the card. Resetting it instead would make its amplifier pop twice.
void waitForPlayer() {
  const uint32_t startMs = hal::millis();
  while (hal::millis() - startMs < DFPLAYER_BOOT_MS) {
    uint16_t value;
    if (dfplayer::poll(value) == dfplayer::Event::CardReady) {
      PRINT("DFPlayer ready after ");
      hal::print(uint16_t(hal::millis() - startMs));
      PRINT(" ms\r\n");
      return;
    }
  }
  // Normal on USB, where the DFPlayer was already on and says nothing.
  PRINT("No start-up message from the DFPlayer; carrying on\r\n");
}

}  // namespace

int main() {
  hal::begin();  // latches the power on first
  PRINT("Singing picture frame v2 (bare metal) starting...\r\n");

  waitForPlayer();
  dfplayer::setVolume(VOLUME);
  trackCount = dfplayer::trackCount();
  PRINT("Tracks on card: ");
  hal::print(trackCount > 0 ? trackCount : 0);
  PRINT("\r\n");

  playNext();  // the press that woke the frame plays a song

  for (;;) {
    handlePlayerEvents();

    if (playing && hal::millis() - onSinceMs > MAX_ON_MS) {
      powerOff(PSTR("time limit"));
    }

    if (buttonPressed()) {
      if (playing) {
        powerOff(PSTR("stop pressed"));
      } else {
        // Only reached on USB power, after a power-off that didn't cut power.
        hal::holdPower(true);
        playNext();
      }
    }
  }
}
