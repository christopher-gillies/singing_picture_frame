// Singing picture frame, version 2: battery with soft-power latch
//
// A button press switches the power on (through Q1). The Nano immediately
// sets A0 HIGH, which turns Q2 on and holds Q1 on after the button is let
// go. When the song ends, the Nano sets A0 LOW and everything switches off,
// so the batteries drain only while a song is playing.
//
// Press again while a song plays to stop it (which also switches off). The
// track number is kept in EEPROM, so each wake-up plays the next song.
//
// Wiring (see README.md, "Version 2"):
//   Nano D10 <- DFPlayer TX
//   Nano D11 -> 1 kOhm -> DFPlayer RX
//   Nano D3  -> D2 (1N4148) -> button -> GND   (INPUT_PULLUP, pressed reads LOW)
//   Nano A0  -> R3 10 kOhm -> Q2 base          (HIGH holds the power on)

#include <Arduino.h>
#include <EEPROM.h>
#include <SoftwareSerial.h>
#include <DFRobotDFPlayerMini.h>

namespace {

constexpr uint8_t PIN_MP3_RX = 10;  // Nano receives here (DFPlayer TX)
constexpr uint8_t PIN_MP3_TX = 11;  // Nano sends here (DFPlayer RX, via 1k)
constexpr uint8_t PIN_BUTTON = 3;
constexpr uint8_t PIN_HOLD = A0;    // HIGH keeps the power latched on

constexpr uint8_t VOLUME = 15;      // 0..30; the boards get about 4.2 V
constexpr unsigned long DEBOUNCE_MS = 30;
// Longest wait for the DFPlayer's "card online" message after power-up.
constexpr unsigned long DFPLAYER_BOOT_MS = 3000;
// Switch off after this long even if "finished" never arrives
// (no card, a missed message, a very long file).
constexpr unsigned long MAX_ON_MS = 5UL * 60UL * 1000UL;

constexpr int EEPROM_TRACK_ADDR = 0;  // last track played (1 byte)

SoftwareSerial mp3Serial(PIN_MP3_RX, PIN_MP3_TX);
DFRobotDFPlayerMini player;

int trackCount = 0;
bool playing = false;
unsigned long onSinceMs = 0;

// Debounce state. Start as "pressed" so the press that woke the frame has
// to be released before it counts; otherwise it would stop the song at once.
bool lastReading = LOW;
bool stableState = LOW;
unsigned long lastChangeMs = 0;

// Returns true once per press (on the HIGH -> LOW transition).
bool buttonPressed() {
  bool reading = digitalRead(PIN_BUTTON);
  if (reading != lastReading) {
    lastChangeMs = millis();
    lastReading = reading;
  }
  if (millis() - lastChangeMs > DEBOUNCE_MS && reading != stableState) {
    stableState = reading;
    return stableState == LOW;
  }
  return false;
}

// Plays the track after the last one, going back to 1 after the last file.
void playNext() {
  if (trackCount <= 0) {
    trackCount = player.readFileCounts();  // retry in case the card was slow
  }
  int count = trackCount > 0 ? trackCount : 1;
  int track = EEPROM.read(EEPROM_TRACK_ADDR) % count + 1;  // 255 on a new chip: fine
  EEPROM.update(EEPROM_TRACK_ADDR, track);
  Serial.print(F("Playing track "));
  Serial.println(track);
  player.play(track);
  playing = true;
  onSinceMs = millis();
}

// Cuts the power. On battery the Nano switches off here. On USB it keeps
// running, so fall back to waiting for the next press.
void powerOff(const __FlashStringHelper* reason) {
  Serial.print(F("Power off: "));
  Serial.println(reason);
  Serial.flush();
  player.stop();
  playing = false;
  digitalWrite(PIN_HOLD, LOW);
  delay(1000);
  Serial.println(F("Still running (USB power?); press the button to play again"));
}

// Acts on what the DFPlayer reports by itself.
void handlePlayerMessages() {
  if (!player.available()) return;
  uint8_t type = player.readType();
  int value = player.read();
  switch (type) {
    case DFPlayerPlayFinished:
      Serial.print(F("Finished track "));
      Serial.println(value);
      if (playing) powerOff(F("song finished"));
      break;
    case DFPlayerCardRemoved:
      trackCount = 0;
      powerOff(F("card removed"));
      break;
    case DFPlayerCardInserted:
    case DFPlayerCardOnline:
      trackCount = player.readFileCounts();
      break;
    case DFPlayerError:
      Serial.print(F("DFPlayer error "));
      Serial.println(value);
      powerOff(F("DFPlayer error"));
      break;
    default:
      break;
  }
}

}  // namespace

void setup() {
  // First thing: latch the power on, so the frame stays on when the
  // button is let go.
  pinMode(PIN_HOLD, OUTPUT);
  digitalWrite(PIN_HOLD, HIGH);

  pinMode(PIN_BUTTON, INPUT_PULLUP);
  Serial.begin(115200);
  mp3Serial.begin(9600);

  Serial.println(F("Singing picture frame v2 starting..."));

  // Don't reset the DFPlayer: it has only just powered up with the Nano, and
  // a reset reboots it, which makes its amplifier pop a second time. Instead
  // wait for the message it sends by itself once it has read the card.
  // The defaults (normal EQ, microSD as the source) need no commands either.
  player.begin(mp3Serial, /*isACK=*/true, /*doReset=*/false);
  player.setTimeOut(500);
  const unsigned long startMs = millis();
  bool online = false;
  while (!online && millis() - startMs < DFPLAYER_BOOT_MS) {
    online = player.available() && player.readType() == DFPlayerCardOnline;
  }
  if (online) {
    Serial.print(F("DFPlayer ready after "));
    Serial.print(millis() - startMs);
    Serial.println(F(" ms"));
  } else {
    // Normal on USB, where the DFPlayer was already on and says nothing.
    // Otherwise check wires 3-6 and the microSD card. Keep going either
    // way: MAX_ON_MS still switches the power off if nothing ever plays.
    Serial.println(F("No start-up message from the DFPlayer; carrying on"));
  }

  player.volume(VOLUME);

  trackCount = player.readFileCounts();
  Serial.print(F("Tracks on card: "));
  Serial.println(trackCount);

  playNext();  // the press that woke the frame plays a song
}

void loop() {
  handlePlayerMessages();

  if (playing && millis() - onSinceMs > MAX_ON_MS) {
    powerOff(F("time limit"));
  }

  if (buttonPressed()) {
    if (playing) {
      powerOff(F("stop pressed"));
    } else {
      // Only reached on USB power, after a power-off that didn't cut power.
      digitalWrite(PIN_HOLD, HIGH);
      playNext();
    }
  }
}
