"""Synthesize short public-domain Christmas tunes as DFPlayer-ready MP3s.

Usage: python3 tools/make_songs.py [outdir]      (default: audio/)
Needs numpy and ffmpeg (with libmp3lame).

Writes 0001.mp3 (Jingle Bells chorus) and 0002.mp3 (We Wish You a Merry
Christmas verse). Both melodies are traditional and in the public domain;
the audio is generated here, so there is no recording copyright either.
"""
import os
import subprocess
import sys
import tempfile
import wave
import numpy as np

SR = 44100
NOTE = {n: i for i, n in enumerate(
    ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])}


def freq(name):
    """Frequency in Hz of a note such as "A4" (440 Hz)."""
    pitch, octave = name[:-1], int(name[-1])
    midi = 12 * (octave + 1) + NOTE[pitch]
    return 440.0 * 2 ** ((midi - 69) / 12)


def tone(f, dur, amp, decay):
    """One bell-like note as samples. A higher decay dies away faster."""
    t = np.arange(int(SR * dur)) / SR
    # bell/piano-ish timbre: a few harmonics with faster decay on higher ones
    sig = (np.sin(2 * np.pi * f * t) * np.exp(-t * decay)
           + 0.5 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * decay * 1.6)
           + 0.25 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t * decay * 2.2)
           + 0.1 * np.sin(2 * np.pi * 4.2 * f * t) * np.exp(-t * decay * 3))
    attack = min(len(t), int(0.008 * SR))
    sig[:attack] *= np.linspace(0, 1, attack)
    release = min(len(t), int(0.03 * SR))
    sig[-release:] *= np.linspace(1, 0, release)
    return amp * sig


def render(melody, bass, bpm, jingle=False):
    """Mix a melody and a bass line, each a list of (note, beats), into samples."""
    beat = 60.0 / bpm
    total = sum(d for _, d in melody) * beat + 1.5
    out = np.zeros(int(SR * total))

    def place(seq, amp, decay, legato):
        """Add a sequence of notes to the mix. "R" is a rest."""
        pos = 0.0
        for name, d in seq:
            if name != "R":
                s = tone(freq(name), d * beat * legato + 0.4, amp, decay)
                i = int(pos * SR)
                end = min(len(out), i + len(s))
                out[i:end] += s[:end - i]
            pos += d * beat

    place(melody, 0.5, 3.0, 0.95)
    place(bass, 0.3, 2.0, 1.0)

    if jingle:  # sleigh-bell shimmer on every beat
        rng = np.random.default_rng(1)
        n = int(0.12 * SR)
        t = np.arange(n) / SR
        bell = rng.standard_normal(n) * np.exp(-t * 35)
        bell = np.diff(bell, prepend=0)  # high-pass for a brighter shimmer
        beats = int(sum(d for _, d in melody))
        for b in range(beats):
            i = int(b * beat * SR)
            out[i:i + n] += 0.06 * bell[:len(out) - i]

    out /= np.max(np.abs(out)) / 0.9
    return out


def write_wav(path, data):
    """Save samples (-1 to 1) as a 16-bit mono WAV file."""
    pcm = (data * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


# --- Jingle Bells (chorus), C major, 4/4 -----------------------------------
q, h, w, e, dq = 1, 2, 4, 0.5, 1.5
jb_melody = [
    ("E4", q), ("E4", q), ("E4", h),
    ("E4", q), ("E4", q), ("E4", h),
    ("E4", q), ("G4", q), ("C4", dq), ("D4", e),
    ("E4", w),
    ("F4", q), ("F4", q), ("F4", dq), ("F4", e),
    ("F4", q), ("E4", q), ("E4", q), ("E4", e), ("E4", e),
    ("E4", q), ("D4", q), ("D4", q), ("E4", q),
    ("D4", h), ("G4", h),
    ("E4", q), ("E4", q), ("E4", h),
    ("E4", q), ("E4", q), ("E4", h),
    ("E4", q), ("G4", q), ("C4", dq), ("D4", e),
    ("E4", w),
    ("F4", q), ("F4", q), ("F4", dq), ("F4", e),
    ("F4", q), ("E4", q), ("E4", q), ("E4", e), ("E4", e),
    ("G4", q), ("G4", q), ("F4", q), ("D4", q),
    ("C4", w),
]
jb_bass_roots = ["C3", "C3", "C3", "C3", "F2", "C3", "D3", "G2",
                 "C3", "C3", "C3", "C3", "F2", "C3", "G2", "C3"]
jb_bass = [(r, h) for root in jb_bass_roots for r in (root, root)]

# --- We Wish You a Merry Christmas (verse), G major, 3/4 -------------------
ww_melody = [
    ("D4", q),
    ("G4", q), ("G4", e), ("A4", e), ("G4", e), ("F#4", e),
    ("E4", q), ("E4", q), ("E4", q),
    ("A4", q), ("A4", e), ("B4", e), ("A4", e), ("G4", e),
    ("F#4", q), ("D4", q), ("D4", q),
    ("B4", q), ("B4", e), ("C5", e), ("B4", e), ("A4", e),
    ("G4", q), ("E4", q), ("D4", e), ("D4", e),
    ("E4", q), ("A4", q), ("F#4", q),
    ("G4", 3),
]
ww_bass = [("R", q)] + [(r, 3) for r in
                        ["G2", "C3", "A2", "D3", "B2", "E3"]] + \
    [("C3", h), ("D3", q), ("G2", 3)]

SONGS = [
    ("0001.mp3", "Jingle Bells",
     lambda: render(jb_melody, jb_bass, bpm=168, jingle=True)),
    ("0002.mp3", "We Wish You a Merry Christmas",
     lambda: render(ww_melody, ww_bass, bpm=150)),
]


def write_mp3(path, data):
    """Save samples as an MP3 the DFPlayer can play. Needs ffmpeg."""
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "song.wav")
        write_wav(wav, data)
        # Strip all tags: the DFPlayer doesn't need them and some modules
        # stall on large ID3 headers.
        subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-y", "-i", wav,
             "-codec:a", "libmp3lame", "-b:a", "128k", "-ar", "44100",
             "-ac", "1", "-map_metadata", "-1", "-id3v2_version", "0",
             "-write_xing", "0", path],
            check=True)


if __name__ == "__main__":
    outdir = sys.argv[1] if len(sys.argv) > 1 else "audio"
    os.makedirs(outdir, exist_ok=True)
    for filename, title, make in SONGS:
        path = os.path.join(outdir, filename)
        write_mp3(path, make())
        print(f"{path}  {title}")
