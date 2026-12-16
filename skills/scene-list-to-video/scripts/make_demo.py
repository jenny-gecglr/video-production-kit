#!/usr/bin/env python3
"""Paint the demo pictures, a short tone track and demo.json into a folder.

Usage: python make_demo.py [folder]    (default: ./demo)
"""
import argparse
import json
import math
import struct
import sys
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pngdraw import Canvas  # noqa: E402

INK = (38, 34, 58, 255)


def sky(path, top, bottom, stars=False):
    c = Canvas(1280, 720)
    c.gradient(top, bottom)
    if stars:
        for i in range(90):
            x, y = (i * 271 + 37) % 1280, (i * 149 + 11) % 460
            c.ellipse(x, y, 1.5 + i % 3 * 0.6, 1.5 + i % 3 * 0.6, (255, 247, 220, 210))
    for cx, cy, rx, ry, shade in ((180, 760, 520, 230, 0.55), (940, 790, 640, 250, 0.40), (560, 820, 560, 210, 0.28)):
        colour = tuple(int(bottom[i] * shade + INK[i] * (1 - shade)) for i in range(3)) + (255,)
        c.ellipse(cx, cy, rx, ry, colour)
    c.save(path)


def balloon(path):
    c = Canvas(240, 340)
    c.line(72, 170, 104, 278, 3, INK)
    c.line(168, 170, 136, 278, 3, INK)
    c.ellipse(120, 116, 108, 112, (214, 88, 74, 255))
    c.ellipse(120, 116, 64, 112, (240, 190, 96, 255))
    c.ellipse(120, 116, 24, 112, (214, 88, 74, 255))
    c.rect(96, 276, 144, 318, (120, 78, 48, 255))
    c.rect(92, 272, 148, 284, (92, 58, 36, 255))
    c.save(path)


def cloud(path):
    c = Canvas(320, 150)
    for cx, cy, r in ((80, 95, 52), (150, 70, 66), (225, 90, 56), (270, 108, 36), (45, 112, 32)):
        c.ellipse(cx, cy, r, r * 0.82, (255, 252, 246, 235))
    c.rect(45, 100, 272, 134, (255, 252, 246, 235))
    c.save(path)


def sun(path):
    c = Canvas(220, 220)
    for i in range(12):
        a = i * math.pi / 6
        c.line(110 + 70 * math.cos(a), 110 + 70 * math.sin(a), 110 + 104 * math.cos(a), 110 + 104 * math.sin(a),
               10, (255, 214, 102, 255))
    c.ellipse(110, 110, 58, 58, (255, 205, 80, 255))
    c.save(path)


def lantern(path):
    c = Canvas(160, 340)
    c.line(80, 0, 80, 190, 4, (235, 225, 200, 255))
    c.ellipse(80, 255, 74, 74, (255, 214, 120, 60))
    c.ellipse(80, 255, 46, 62, (245, 160, 70, 255))
    c.ellipse(80, 255, 20, 48, (255, 224, 140, 255))
    c.rect(56, 188, 104, 202, (92, 58, 36, 255))
    c.rect(62, 312, 98, 324, (92, 58, 36, 255))
    c.save(path)


def tone(path, seconds=13, rate=22050):
    with wave.open(str(path), "wb") as w:
        w.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        notes = (261.63, 329.63, 392.00, 329.63)
        data = bytearray()
        for i in range(int(seconds * rate)):
            t = i / rate
            envelope = math.sin(math.pi * (t % 0.8) / 0.8) ** 2
            data += struct.pack("<h", int(3000 * envelope * math.sin(2 * math.pi * notes[int(t / 0.8) % 4] * t)))
        w.writeframes(bytes(data))


MOVIE = {
    "width": 1280, "height": 720, "fps": 30, "audio": "tone.wav",
    "scenes": [
        {"id": "s1", "chapter": "morning", "duration": 4,
         "background": {"image": "day.png", "motion": "zoom_in"},
         "layers": [
             {"image": "sun.png", "x": 990, "y": 70, "width": 180, "idle": [{"type": "spin", "frequency": 0.05}]},
             {"image": "balloon.png", "x": 500, "y": 170, "width": 230,
              "move": {"from": {"y": 760}, "duration": 2.0, "ease": "backOut"},
              "idle": [{"type": "float", "amplitude": 14, "frequency": 0.45}]}],
         "text": [{"text": "A JSON file in, a video out", "x": 70, "y": 90, "size": 58, "start": 0.4,
                   "typewriter": 1.6, "box": "26223A"}],
         "transition": "auto"},
        {"id": "s2", "chapter": "morning", "duration": 4,
         "background": {"image": "evening.png", "motion": "pan_right"},
         "layers": [
             {"image": "cloud.png", "x": 120, "y": 110, "width": 300, "parallax": {"dx": 180}},
             {"image": "cloud.png", "x": 820, "y": 260, "width": 190, "parallax": {"dx": 70}},
             {"image": "balloon.png", "x": 200, "y": 250, "width": 190,
              "move": {"from": {"x": -260, "rotate": -14}, "duration": 2.2, "ease": "easeInOut"},
              "idle": [{"type": "bob", "amplitude": 12, "frequency": 0.5}]}],
         "text": [{"text": "Layers, easing, parallax", "y": 620, "size": 46, "start": 0.6, "end": 3.6}],
         "transition": {"type": "paper_wipe", "duration": 0.9}},
        {"id": "s3", "chapter": "night", "duration": 4,
         "background": {"image": "night.png", "motion": "zoom_out"},
         "layers": [
             {"image": "lantern.png", "x": 560, "y": 0, "width": 170, "pivot": "top",
              "idle": [{"type": "pendulum", "amplitude": 22, "frequency": 0.55, "damping": 0.25, "start": 0}]}],
         "text": [{"text": "Change one scene, render one scene", "y": 610, "size": 44, "start": 0.8}]},
    ],
}


def build(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    sky(folder / "day.png", (112, 176, 214), (250, 226, 190))
    sky(folder / "evening.png", (96, 78, 134), (238, 150, 112))
    sky(folder / "night.png", (20, 22, 48), (72, 74, 118), stars=True)
    balloon(folder / "balloon.png")
    cloud(folder / "cloud.png")
    sun(folder / "sun.png")
    lantern(folder / "lantern.png")
    tone(folder / "tone.wav")
    (folder / "demo.json").write_text(json.dumps(MOVIE, indent=2) + "\n", encoding="utf-8")
    return folder / "demo.json"


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", nargs="?", default="demo")
    print(f"wrote {build(ap.parse_args().folder)}")
