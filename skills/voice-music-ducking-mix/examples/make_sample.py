#!/usr/bin/env python3
"""Build a small synthetic sample: tones stand in for voice, music and an effect."""
import json
import math
import os
import struct
import sys
import wave

RATE = 48000
# (start, end) of each pretend word, in seconds
WORDS = [(0.0, 0.4), (0.5, 0.9), (1.0, 1.6), (2.2, 2.7), (2.8, 3.4),
         (5.4, 5.9), (6.0, 6.5), (6.6, 7.2), (9.2, 9.7), (9.8, 10.4)]


def tone(path, seconds, freq, amp, gate=None):
    frames = bytearray()
    for i in range(int(seconds * RATE)):
        t = i / RATE
        level = amp
        if gate is not None:
            # 10 ms edges so the pretend words do not click
            inside = max((min(t - s, e - t) for s, e in gate), default=0)
            level = amp * max(0.0, min(1.0, inside / 0.01))
        frames += struct.pack("<h", int(32767 * level * math.sin(2 * math.pi * freq * t)))
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(bytes(frames))


def make(folder):
    os.makedirs(folder, exist_ok=True)
    names = ["voice.wav", "chapter1.wav", "chapter2.wav", "chime.wav",
             "words.json", "plan.txt", "effects.json"]
    taken = [n for n in names if os.path.exists(os.path.join(folder, n))]
    if taken:
        raise SystemExit("refusing to overwrite: %s" % ", ".join(taken))
    at = lambda n: os.path.join(folder, n)
    tone(at("voice.wav"), 10.8, 440, 0.4, gate=WORDS)
    tone(at("chapter1.wav"), 10.0, 220, 0.3)
    tone(at("chapter2.wav"), 8.0, 330, 0.3)
    tone(at("chime.wav"), 0.3, 880, 0.3)
    with open(at("words.json"), "w", encoding="utf-8") as f:
        json.dump({"words": [{"word": "w%d" % i, "start": s, "end": e}
                             for i, (s, e) in enumerate(WORDS, 1)]}, f, indent=1)
    with open(at("plan.txt"), "w", encoding="utf-8") as f:
        f.write("# start_seconds | music_file\n0 | chapter1.wav\n8.2 | chapter2.wav\n")
    with open(at("effects.json"), "w", encoding="utf-8") as f:
        json.dump([{"at": 4.2, "file": "chime.wav", "db": -6}], f)


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "sample")
    make(target)
    print("sample files created")
