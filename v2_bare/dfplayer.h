// DFPlayer Mini driver: only the commands and messages the frame needs.
//
// Commands wait for the player to acknowledge the command before, for up to 0.5 s.
// A missing player therefore slows things down but never blocks for good.
#pragma once

#include <stdint.h>

namespace dfplayer {

enum class Event : uint8_t { None, Finished, CardReady, CardRemoved, Error };

// Returns the next message the player sent by itself, or None.
// `value` is the track number (Finished) or the error code (Error).
Event poll(uint16_t& value);

// Commands
void setVolume(uint8_t volume);  // 0..30
void play(uint16_t track);       // 1 = the first file on the card
void stop();

// Asks how many files are on the card and waits up to 0.5 s for the answer.
// Returns -1 if none comes.
int16_t trackCount();

}  // namespace dfplayer
