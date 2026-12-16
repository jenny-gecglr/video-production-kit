#!/usr/bin/env python3
"""Create a small sample project with generated pictures, so you can try the skill without your own.

    python make_sample.py sample
"""
import json
import os
import sys

from PIL import Image, ImageDraw


def picture(size, top, bottom, sun):
    width, height = size
    ramp = Image.new("RGB", (1, height))
    for y in range(height):
        t = y / (height - 1)
        ramp.putpixel((0, y), tuple(round(a + (b - a) * t) for a, b in zip(top, bottom)))
    image = ramp.resize(size)
    pen = ImageDraw.Draw(image)
    x, y, r = width * sun, height * 0.34, min(size) * 0.14
    pen.ellipse((x - r, y - r, x + r, y + r), fill=(250, 214, 150))
    pen.polygon([(0, height), (0, height * 0.72), (width * 0.35, height * 0.52), (width * 0.62, height * 0.74),
                 (width * 0.8, height * 0.6), (width, height * 0.7), (width, height)], fill=(24, 20, 30))
    return image


def main(folder):
    if os.path.exists(folder):
        sys.exit("{} already exists; choose a new folder".format(folder))
    os.makedirs(os.path.join(folder, "library"))
    os.makedirs(os.path.join(folder, "jobs"))
    shots = [
        ("dawn_203001011200.jpg", (1080, 1350), (38, 44, 92), (214, 120, 98), 0.5),
        ("noon_203001021200.jpg", (1600, 900), (40, 96, 140), (196, 204, 190), 0.3),
        ("dusk_203001031200.jpg", (1080, 1920), (52, 24, 66), (222, 96, 70), 0.68),
        ("night_203001041200.jpg", (1080, 1350), (8, 10, 30), (52, 66, 110), 0.72),
    ]
    for name, size, top, bottom, sun in shots:
        picture(size, top, bottom, sun).save(os.path.join(folder, "library", name), quality=92)
    storyboard = {
        "accent": "#E8B45A",
        "scenes": [
            {"image": "library/dawn_203001011200.jpg", "seconds": 3, "lines": ["Some mornings", "start quietly."]},
            {"image": "library/noon_203001021200.jpg", "seconds": 3, "fit": "blur",
             "lines": ["The whole wide picture,", "nothing cut off."]},
            {"image": "library/dusk_203001031200.jpg", "seconds": 3, "focus": 0.6, "lines": ["Then the light turns."]},
            {"seconds": 3, "lines": ["Which one was yours?"], "text_y": 0.5},
        ],
    }
    with open(os.path.join(folder, "storyboard.json"), "w", encoding="utf-8") as handle:
        json.dump(storyboard, handle, indent=2)
    print("sample written to " + folder)


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1].startswith("-"):
        print(__doc__)
        sys.exit(0 if sys.argv[1:] in (["-h"], ["--help"]) else 2)
    main(sys.argv[1])
