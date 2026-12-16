"""Shared helpers: fonts, colours, safe (never overwriting) writes, glowing text."""
import os
import sys

try:
    from PIL import Image, ImageColor, ImageDraw, ImageFilter, ImageFont, ImageOps
except ImportError:  # pragma: no cover
    sys.exit("ERROR: Pillow is required: python -m pip install Pillow")

IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp")

FONT_CANDIDATES = {
    "regular": (
        "C:/Windows/Fonts/georgia.ttf",
        "/System/Library/Fonts/Supplemental/Georgia.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
        "/usr/share/fonts/dejavu/DejaVuSerif.ttf",
    ),
    "bold": (
        "C:/Windows/Fonts/georgiab.ttf",
        "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
        "/usr/share/fonts/dejavu/DejaVuSerif-Bold.ttf",
    ),
}


class KitError(Exception):
    """A rule was broken or an input cannot be used."""


def find_font(path, style):
    if path:
        if not os.path.isfile(path):
            raise KitError("font file not found: " + path)
        return path
    for candidate in FONT_CANDIDATES[style]:
        if os.path.isfile(candidate):
            return candidate
    raise KitError("no default font found on this system; pass --font FILE.ttf")


def color(text):
    try:
        return ImageColor.getrgb(text)[:3]
    except (ValueError, AttributeError):
        raise KitError("not a colour: {!r} (use for example #E8B45A)".format(text))


def parse_size(text):
    try:
        width, height = (int(part) for part in str(text).lower().split("x"))
    except ValueError:
        raise KitError("size must look like 1080x1920, got {!r}".format(text))
    if width < 200 or height < 200 or width % 2 or height % 2:
        raise KitError("size must be even numbers of at least 200, got {!r}".format(text))
    return width, height


def open_image(path):
    if not os.path.isfile(path):
        raise KitError("file not found: " + path)
    try:
        with Image.open(path) as picture:
            return ImageOps.exif_transpose(picture).convert("RGB")
    except (OSError, ValueError) as error:
        raise KitError("cannot read image {}: {}".format(path, error))


def write_new(path, data):
    """Write bytes to `path`, or to name_v2, name_v3 ... if it exists. Returns the path used.

    The file is opened in exclusive mode, so an existing file is never replaced,
    even if it appears while this runs.
    """
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    stem, extension = os.path.splitext(path)
    target, number = path, 2
    while True:
        try:
            with open(target, "xb") as handle:
                handle.write(data)
            return target
        except FileExistsError:
            target = "{}_v{}{}".format(stem, number, extension)
            number += 1


def check_widths(lines, font, max_width):
    """Lines are never wrapped or shrunk for you: a long line is an error."""
    probe = ImageDraw.Draw(Image.new("L", (1, 1)))
    for line in lines:
        width = probe.textlength(line, font=font)
        if width > max_width:
            raise KitError("line too long, split it: {!r} is {:.0f} px, limit {:.0f} px".format(
                line, width, max_width))


def draw_lines(canvas, lines, font, top, line_height, fill, glow, glow_radius, outline=0):
    """Draw centred lines with a soft glow on an RGBA canvas."""
    width = canvas.size[0]
    probe = ImageDraw.Draw(canvas)
    positions = [((width - probe.textlength(line, font=font)) / 2, top + i * line_height)
                 for i, line in enumerate(lines)]
    halo = Image.new("RGBA", canvas.size, glow + (0,))
    pen = ImageDraw.Draw(halo)
    for line, position in zip(lines, positions):
        pen.text(position, line, font=font, fill=glow + (190,),
                 stroke_width=outline * 2, stroke_fill=glow + (190,))
    canvas.alpha_composite(halo.filter(ImageFilter.GaussianBlur(glow_radius)))
    pen = ImageDraw.Draw(canvas)
    for line, position in zip(lines, positions):
        pen.text(position, line, font=font, fill=fill,
                 stroke_width=outline, stroke_fill=(12, 12, 12, 255))
