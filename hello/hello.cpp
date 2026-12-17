// Board test: blinks the Nano's built-in LED (D13, marked "L") and prints
// to the serial monitor. Needs nothing wired to the Nano, just USB.
//
//   pio run -e hello -t upload && pio device monitor

#include <Arduino.h>

void setup() {
  pinMode(LED_BUILTIN, OUTPUT);
  Serial.begin(115200);
  Serial.println(F("Hello from the Nano!"));
}

void loop() {
  static unsigned long count = 0;

  digitalWrite(LED_BUILTIN, HIGH);
  delay(500);
  digitalWrite(LED_BUILTIN, LOW);
  delay(500);

  Serial.print(F("Blink "));
  Serial.println(++count);
}
