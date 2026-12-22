// Singing picture frame
//
// Press the button to play the next track on the DFPlayer's microSD card.
// Press it again while a track is playing to stop.
//
// Wiring (see README.md):
//   Nano D10 <- DFPlayer TX
//   Nano D11 -> 1 kOhm -> DFPlayer RX
//   Nano D3  -> button -> GND   (INPUT_PULLUP, so pressed reads LOW)

#include <Arduino.h>
#include <SoftwareSerial.h>
#include <DFRobotDFPlayerMini.h>

namespace {

constexpr uint8_t PIN_MP3_RX = 10;  // Nano receives here (DFPlayer TX)
constexpr uint8_t PIN_MP3_TX = 11;  // Nano sends here (DFPlayer RX, via 1k)
constexpr uint8_t PIN_BUTTON = 3;

constexpr uint8_t VOLUME = 20;               // 0..30
constexpr unsigned long DEBOUNCE_MS = 30;

SoftwareSerial mp3Serial(PIN_MP3_RX, PIN_MP3_TX);
DFRobotDFPlayerMini player;

int trackCount = 0;
int currentTrack = 0;  // 0 = nothing played yet
bool playing = false;

// Debounce state
bool lastReading = HIGH;
bool stableState = HIGH;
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
  currentTrack = currentTrack % count + 1;
  Serial.print(F("Playing track "));
  Serial.println(currentTrack);
  player.play(currentTrack);
  playing = true;
}

void stopPlayback() {
  Serial.println(F("Stop"));
  player.stop();
  playing = false;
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
      playing = false;
      break;
    case DFPlayerCardRemoved:
      Serial.println(F("Card removed"));
      playing = false;
      trackCount = 0;
      break;
    case DFPlayerCardInserted:
    case DFPlayerCardOnline:
      Serial.println(F("Card ready"));
      trackCount = player.readFileCounts();
      break;
    case DFPlayerError:
      Serial.print(F("DFPlayer error "));
      Serial.println(value);
      playing = false;
      break;
    default:
      break;
  }
}

}  // namespace

void setup() {
  pinMode(PIN_BUTTON, INPUT_PULLUP);
  Serial.begin(115200);
  mp3Serial.begin(9600);

  Serial.println(F("Singing picture frame starting..."));
  delay(1000);  // give the DFPlayer time to boot and read the card

  if (!player.begin(mp3Serial, /*isACK=*/true, /*doReset=*/true)) {
    Serial.println(F("DFPlayer not responding. Check wires 3-6 and the microSD card."));
    // Keep going: the player sometimes answers late, and commands may still work.
  }

  player.setTimeOut(500);
  player.volume(VOLUME);
  player.EQ(DFPLAYER_EQ_NORMAL);
  player.outputDevice(DFPLAYER_DEVICE_SD);

  trackCount = player.readFileCounts();
  Serial.print(F("Tracks on card: "));
  Serial.println(trackCount);
}

void loop() {
  handlePlayerMessages();

  if (buttonPressed()) {
    if (playing) {
      stopPlayback();
    } else {
      playNext();
    }
  }
}
