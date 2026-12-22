// Every message, in both directions, is 10 bytes:
//   7E FF 06 command ack paramHigh paramLow sumHigh sumLow EF
// The checksum is minus the sum of the six bytes from FF to paramLow.
//
// Section numbers refer to docs/datasheets/DFPlayer-Mini.pdf.

#include "dfplayer.h"

#include "hal.h"

namespace {

// Commands to the player (section 3.2). 0x16 is not in the datasheet; it is the
// stop command in DFRobot's own library.
constexpr uint8_t CMD_PLAY = 0x03;
constexpr uint8_t CMD_VOLUME = 0x06;
constexpr uint8_t CMD_STOP = 0x16;
constexpr uint8_t CMD_TRACK_COUNT = 0x48;  // files on the microSD card

// Messages from the player (section 3.3)
constexpr uint8_t MSG_CARD_INSERTED = 0x3A;
constexpr uint8_t MSG_CARD_REMOVED = 0x3B;
constexpr uint8_t MSG_FINISHED_USB = 0x3C;
constexpr uint8_t MSG_FINISHED_SD = 0x3D;
constexpr uint8_t MSG_ONLINE = 0x3F;
constexpr uint8_t MSG_ERROR = 0x40;
constexpr uint8_t MSG_ACK = 0x41;

constexpr uint16_t SD_CARD = 0x02;  // bit in the card messages' parameter
constexpr uint16_t REPLY_TIMEOUT_MS = 500;
constexpr uint8_t LENGTH = 10;

struct Message {
  uint8_t command;
  uint16_t value;
};

bool ackPending = false;  // the last command isn't acknowledged yet
uint32_t sentMs = 0;      // when the last command was sent

// Messages that arrived while waiting for something else, oldest first.
Message queue[4];
uint8_t queued = 0;

// `frame` is a whole message; its checksum bytes aren't read.
uint16_t checksum(const uint8_t* frame) {
  uint16_t sum = 0;
  for (uint8_t i = 1; i <= 6; i++) sum += frame[i];
  return -sum;
}

// Collects received bytes. Returns true when a complete, valid message is in.
// Acknowledgements are dealt with here and not returned. Damaged messages are
// dropped, and it starts again at the next 7E.
bool receive(Message& message) {
  static uint8_t frame[LENGTH];
  static uint8_t length = 0;

  uint8_t byte;
  while (hal::mp3Read(byte)) {
    frame[length++] = byte;
    const bool wrong = (length == 1 && byte != 0x7E) ||
                       (length == 2 && byte != 0xFF) ||
                       (length == 3 && byte != 0x06);
    if (wrong) {
      // It may still be the first byte of the next message.
      length = byte == 0x7E ? 1 : 0;
      frame[0] = byte;
      continue;
    }
    if (length < LENGTH) continue;

    length = 0;
    const uint16_t sum = (uint16_t(frame[7]) << 8) | frame[8];
    if (byte != 0xEF || sum != checksum(frame)) continue;
    message.command = frame[3];
    message.value = (uint16_t(frame[5]) << 8) | frame[6];
    if (message.command == MSG_ACK) {
      ackPending = false;
      continue;
    }
    return true;
  }
  return false;
}

// Keeps a message for poll(). Drops it if the queue is full.
void enqueue(const Message& message) {
  if (queued < sizeof(queue) / sizeof(queue[0])) queue[queued++] = message;
}

// True once the player has had long enough to answer the last command.
bool timedOut() { return hal::millis() - sentMs > REPLY_TIMEOUT_MS; }

// Sends a command, once the one before it is acknowledged or has timed out.
void send(uint8_t command, uint16_t value = 0) {
  while (ackPending && !timedOut()) {
    Message message;
    if (receive(message)) enqueue(message);
  }

  uint8_t frame[LENGTH] = {0x7E, 0xFF, 0x06, command, 0x01,
                           uint8_t(value >> 8), uint8_t(value), 0, 0, 0xEF};
  const uint16_t sum = checksum(frame);
  frame[7] = sum >> 8;
  frame[8] = sum;
  ackPending = true;
  for (uint8_t byte : frame) hal::mp3Write(byte);
  hal::mp3Flush();
  sentMs = hal::millis();
}

}  // namespace

namespace dfplayer {

Event poll(uint16_t& value) {
  Message message;
  if (queued > 0) {
    message = queue[0];
    queued--;
    for (uint8_t i = 0; i < queued; i++) queue[i] = queue[i + 1];
  } else if (!receive(message)) {
    return Event::None;
  }

  value = message.value;
  switch (message.command) {
    case MSG_FINISHED_SD:
    case MSG_FINISHED_USB:
      return Event::Finished;
    case MSG_CARD_INSERTED:
    case MSG_ONLINE:
      return value & SD_CARD ? Event::CardReady : Event::None;
    case MSG_CARD_REMOVED:
      return value & SD_CARD ? Event::CardRemoved : Event::None;
    case MSG_ERROR:
      return Event::Error;
    default:
      return Event::None;
  }
}

void setVolume(uint8_t volume) { send(CMD_VOLUME, volume); }
void play(uint16_t track) { send(CMD_PLAY, track); }
void stop() { send(CMD_STOP); }

int16_t trackCount() {
  send(CMD_TRACK_COUNT);
  while (!timedOut()) {
    Message message;
    if (!receive(message)) continue;
    if (message.command == CMD_TRACK_COUNT) return message.value;
    if (message.command == MSG_ERROR) return -1;
    enqueue(message);
  }
  return -1;
}

}  // namespace dfplayer
