#!/usr/bin/env python3
"""Make a small test set with ffmpeg: a "voice" (tone bursts with pauses), two
music beds, a bell and an effect cue. Nothing here is a recording.

  python examples/make_sample.py --out sample
"""
import argparse
import json
import os
import subprocess
import sys

SPEECH = ((0.8, 7.0), (10.0, 17.5), (21.0, 27.0), (27.6, 32.0))   # seconds in which the "voice" talks


def ffmpeg(args):
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + args, check=True)


def make(folder, speech=SPEECH, voice_length=34.0):
    os.makedirs(folder, exist_ok=True)
    gate = "+".join("between(t,%g,%g)" % s for s in speech)
    ffmpeg(["-f", "lavfi", "-i",
            "aevalsrc='0.22*(%s)*(sin(2*PI*180*t)+0.5*sin(2*PI*360*t))*(0.65+0.35*sin(2*PI*4*t))':d=%g:s=48000"
            % (gate, voice_length), os.path.join(folder, "voice.wav")])
    for name, notes, length in (("music_a", (220.0, 277.2, 329.6), 12.0), ("music_b", (196.0, 246.9, 293.7), 9.0)):
        chord = "+".join("sin(2*PI*%g*t)" % n for n in notes)
        ffmpeg(["-f", "lavfi", "-i", "aevalsrc='0.1*(%s)':d=%g:s=48000" % (chord, length),
                "-ac", "2", os.path.join(folder, name + ".wav")])
    ffmpeg(["-f", "lavfi", "-i", "aevalsrc='0.4*sin(2*PI*1568*t)*exp(-4*t)':d=1.2:s=48000",
            os.path.join(folder, "bell.wav")])
    with open(os.path.join(folder, "cue.json"), "w", encoding="utf-8") as f:
        json.dump([{"t": 8.2, "file": "bell.wav"}, {"t": 33.0, "file": "bell.wav", "db": -17}], f, indent=1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Generate sample audio for mix.py")
    ap.add_argument("--out", default="sample")
    args = ap.parse_args()
    try:
        make(args.out)
    except (OSError, subprocess.CalledProcessError) as e:
        sys.exit("ERROR: ffmpeg is needed: %s" % e)
    print("sample files written to %s" % args.out)
