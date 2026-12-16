#!/usr/bin/env python3
"""Render a one-photo quote card (default 1080x1350). Never overwrites a file.

    python quote_card.py photo.jpg card.jpg "First line" "Second line" --footer "your name"

The source image is only read. If card.jpg exists, the result is card_v2.jpg.
Exit codes: 0 written, 2 bad input or a broken rule.
"""
import argparse
import io
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kitlib  # noqa: E402
from kitlib import Image, ImageDraw, ImageFont, KitError  # noqa: E402


def fade_mask(width, height, top, bottom):
    """Opaque mask that fades out over `top` pixels above and `bottom` pixels below."""
    mask = Image.new("L", (width, height), 255)
    pen = ImageDraw.Draw(mask)
    for i in range(top):
        pen.line((0, i, width, i), fill=int(255 * i / top))
    for i in range(bottom):
        pen.line((0, height - bottom + i, width, height - bottom + i), fill=int(255 * (1 - i / bottom)))
    return mask


def render(source, lines, size=(1080, 1350), accent="#E8B45A", footer="", font=None,
           font_size=72, focus_y=0.0):
    """Return the finished card as an RGB image."""
    lines = [line.strip() for line in lines if line.strip()]
    if not lines:
        raise KitError("give at least one line of text")
    if not 0.0 <= focus_y <= 1.0:
        raise KitError("--focus-y must be between 0 and 1")
    if not 20 <= font_size <= 200:
        raise KitError("--font-size must be between 20 and 200")
    width, height = size
    scale = width / 1080
    accent = kitlib.color(accent)
    face = ImageFont.truetype(kitlib.find_font(font, "regular"), round(font_size * scale))
    small = ImageFont.truetype(kitlib.find_font(font, "regular"), round(38 * scale))
    kitlib.check_widths(lines, face, width - 140 * scale)
    kitlib.check_widths([footer], small, width - 140 * scale)

    photo = kitlib.open_image(source)
    scaled_height = max(1, round(photo.height * width / photo.width))
    photo = photo.resize((width, scaled_height), Image.LANCZOS)
    top = round(70 * height / 1350)
    photo_height = min(scaled_height, round(700 * height / 1350))
    offset = round((scaled_height - photo_height) * focus_y)
    photo = photo.crop((0, offset, width, offset + photo_height))

    card = Image.new("RGB", size, (0, 0, 0))
    card.paste(photo, (0, top), fade_mask(width, photo_height, min(round(60 * scale), photo_height // 4),
                                          min(round(140 * scale), photo_height // 3)))
    card = card.convert("RGBA")

    pen = ImageDraw.Draw(card)
    rail = tuple(int(c * 0.6) for c in accent)
    edge = round(40 * scale)
    pen.line((width - edge, top + photo_height, width - edge, height - round(260 * height / 1350)), fill=rail, width=2)
    pen.line((0, height - round(60 * scale), width - round(260 * scale), height - round(60 * scale)), fill=rail, width=2)

    line_height = round(font_size * scale * 1.36)
    area_top = top + photo_height + round(40 * scale)
    area_bottom = height - round(190 * scale)
    block = line_height * len(lines)
    if block > area_bottom - area_top:
        raise KitError("{} lines do not fit under the photo; use fewer lines or a smaller --font-size".format(len(lines)))
    kitlib.draw_lines(card, lines, face, area_top + (area_bottom - area_top - block) // 2, line_height,
                      (248, 244, 236, 255), accent, 9 * scale)
    if footer:
        pen = ImageDraw.Draw(card)
        pen.text(((width - pen.textlength(footer, font=small)) / 2, height - round(150 * scale)),
                 footer, font=small, fill=accent)
    return card.convert("RGB")


def save_card(image, output, quality=93):
    extension = os.path.splitext(output)[1].lower()
    formats = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG"}
    if extension not in formats:
        raise KitError("output must end in .jpg, .jpeg or .png")
    buffer = io.BytesIO()
    image.save(buffer, format=formats[extension], quality=quality)
    return kitlib.write_new(output, buffer.getvalue())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("image", help="source photo (read only)")
    parser.add_argument("output", help="card to write (.jpg or .png)")
    parser.add_argument("lines", nargs="+", help="one argument per line of text")
    parser.add_argument("--size", default="1080x1350")
    parser.add_argument("--accent", default="#E8B45A", help="glow, rails and footer colour")
    parser.add_argument("--footer", default="", help="small signature line")
    parser.add_argument("--font", help="TrueType font file")
    parser.add_argument("--font-size", type=int, default=72, help="at 1080 px width")
    parser.add_argument("--focus-y", type=float, default=0.0,
                        help="which part of a tall photo to keep: 0 top, 1 bottom")
    args = parser.parse_args(argv)
    try:
        card = render(args.image, args.lines, kitlib.parse_size(args.size), args.accent, args.footer,
                      args.font, args.font_size, args.focus_y)
        written = save_card(card, args.output)
    except (KitError, OSError) as error:
        print("ERROR: {}".format(error), file=sys.stderr)
        return 2
    print("{} ({}x{})".format(written, *card.size))
    return 0


if __name__ == "__main__":
    sys.exit(main())
