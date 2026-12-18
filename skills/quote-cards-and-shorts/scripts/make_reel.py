#!/usr/bin/env python3
"""Build a short vertical video from a JSON storyboard. Never overwrites a file.

    python make_reel.py storyboard.json --sheet sheet.jpg     # look first, no ffmpeg needed
    python make_reel.py storyboard.json --out reel.mp4        # assemble, then verify

Storyboard (paths are relative to the JSON file):

    {"accent": "#E8B45A", "voice": "voice.mp3", "music": "music.mp3",
     "scenes": [
       {"image": "a.jpg", "seconds": 3, "lines": ["First line"], "focus": 0.4},
       {"image": "wide.jpg", "seconds": 3, "fit": "blur", "lines": ["Second line"]},
       {"video": "clip.mp4", "seconds": 4},
       {"seconds": 3, "lines": ["Closing line"], "text_y": 0.5}]}

A scene without "image" or "video" is a black card. Output: H.264 High, yuv420p, AAC.
Exit codes: 0 ok, 1 the finished video failed verification, 2 bad input or ffmpeg failure.
"""
import argparse
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kitlib  # noqa: E402
from kitlib import Image, ImageDraw, ImageFilter, ImageFont, KitError  # noqa: E402

TOP_KEYS = {"accent", "voice", "music", "scenes"}
SCENE_KEYS = {"image", "video", "seconds", "lines", "fit", "focus", "text_y", "font_size", "label"}
FPS = 30
FADE = 0.25


def number(value, low, high, what):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high:
        raise KitError("{} must be a number from {} to {}, got {!r}".format(what, low, high, value))
    return float(value)


def load_plan(path, size=(1080, 1920), font=None, max_seconds=90.0):
    """Read and validate the whole storyboard before anything is rendered."""
    try:
        with open(path, encoding="utf-8-sig") as handle:
            data = json.load(handle)
    except (OSError, ValueError) as error:
        raise KitError("cannot read storyboard {}: {}".format(path, error))
    if not isinstance(data, dict) or not isinstance(data.get("scenes"), list) or not data["scenes"]:
        raise KitError('the storyboard needs a non-empty "scenes" list')
    if set(data) - TOP_KEYS:
        raise KitError("unknown key(s): " + ", ".join(sorted(set(data) - TOP_KEYS)))
    base = os.path.dirname(os.path.abspath(path))

    def media(name, what):
        if not isinstance(name, str) or not os.path.isfile(os.path.join(base, name)):
            raise KitError("{}: file not found: {!r}".format(what, name))
        return os.path.join(base, name)

    font_path = kitlib.find_font(font, "bold")
    width, height = size
    plan = {"size": size, "font": font_path, "accent": kitlib.color(data.get("accent", "#E8B45A")),
            "scenes": []}
    for key in ("voice", "music"):
        plan[key] = media(data[key], key) if data.get(key) else None
    for index, raw in enumerate(data["scenes"], 1):
        where = "scene {}".format(index)
        if not isinstance(raw, dict):
            raise KitError(where + " is not an object")
        if set(raw) - SCENE_KEYS:
            raise KitError("{}: unknown key(s): {}".format(where, ", ".join(sorted(set(raw) - SCENE_KEYS))))
        if raw.get("image") and raw.get("video"):
            raise KitError(where + ': use "image" or "video", not both')
        lines = raw.get("lines", [])
        if not isinstance(lines, list) or not all(isinstance(x, str) and x.strip() for x in lines):
            raise KitError(where + ': "lines" must be a list of non-empty strings')
        fit = raw.get("fit", "crop")
        if fit not in ("crop", "blur"):
            raise KitError(where + ': "fit" must be "crop" or "blur"')
        scene = {
            "seconds": number(raw.get("seconds"), 0.6, 60, where + " seconds"),
            "lines": [x.strip() for x in lines],
            "fit": fit,
            "focus": number(raw.get("focus", 0.5), 0, 1, where + " focus"),
            "text_y": number(raw.get("text_y", 0.78), 0, 1, where + " text_y"),
            "font_size": round(number(raw.get("font_size", 60), 20, 200, where + " font_size") * width / 1080),
            "label": str(raw.get("label", "")),
            "image": media(raw["image"], where) if raw.get("image") else None,
            "video": media(raw["video"], where) if raw.get("video") else None,
        }
        if scene["lines"]:
            face = ImageFont.truetype(font_path, scene["font_size"])
            try:
                kitlib.check_widths(scene["lines"], face, width * 0.92)
            except KitError as error:
                raise KitError("{}: {}".format(where, error))
            half = len(scene["lines"]) * round(scene["font_size"] * 1.28) / 2
            if scene["text_y"] * height - half < 0 or scene["text_y"] * height + half > height:
                raise KitError(where + ": the text block leaves the frame; change text_y or use fewer lines")
        plan["scenes"].append(scene)
    plan["total"] = sum(s["seconds"] for s in plan["scenes"])
    if plan["total"] > max_seconds:
        raise KitError("the video is {:g} s, the limit is {:g} s (--max-seconds)".format(plan["total"], max_seconds))
    return plan


def cover(picture, size, focus):
    """Fill the frame; `focus` chooses which part survives the crop (0 left/top, 1 right/bottom)."""
    width, height = size
    scale = max(width / picture.width, height / picture.height)
    picture = picture.resize((max(width, round(picture.width * scale)), max(height, round(picture.height * scale))),
                             Image.LANCZOS)
    left = round((picture.width - width) * focus)
    top = round((picture.height - height) * focus)
    return picture.crop((left, top, left + width, top + height))


def blur_fit(picture, size):
    """Show the whole picture on a darkened, blurred copy of itself."""
    width, height = size
    back = cover(picture, size, 0.5).filter(ImageFilter.GaussianBlur(40)).point(lambda p: int(p * 0.35))
    scale = min(width / picture.width, height / picture.height)
    front = picture.resize((max(1, round(picture.width * scale)), max(1, round(picture.height * scale))), Image.LANCZOS)
    back.paste(front, ((width - front.width) // 2, (height - front.height) // 2))
    return back


def background(scene, size):
    if not scene["image"]:
        return Image.new("RGB", size, (0, 0, 0))
    picture = kitlib.open_image(scene["image"])
    return blur_fit(picture, size) if scene["fit"] == "blur" else cover(picture, size, scene["focus"])


def text_layer(scene, plan):
    """Transparent layer: a bottom shade under low text, then the glowing lines."""
    width, height = plan["size"]
    layer = Image.new("RGBA", plan["size"], (0, 0, 0, 0))
    if not scene["lines"]:
        return layer
    line_height = round(scene["font_size"] * 1.28)
    top = round(scene["text_y"] * height - line_height * len(scene["lines"]) / 2)
    if scene["text_y"] > 0.55:
        start, ramp = top - round(height * 0.16), round(height * 0.2)
        shade = Image.new("L", (1, height), 0)
        for y in range(height):
            shade.putpixel((0, y), int(204 * min(1.0, max(0.0, (y - start) / ramp))))
        layer.putalpha(shade.resize(plan["size"]))
    face = ImageFont.truetype(plan["font"], scene["font_size"])
    kitlib.draw_lines(layer, scene["lines"], face, top, line_height, (255, 255, 255, 255), plan["accent"],
                      10 * width / 1080, outline=max(1, round(3 * width / 1080)))
    return layer


def contact_sheet(plan, output, columns=4):
    """One picture with every scene, for approval before the video is built."""
    width, height = plan["size"]
    thumb = (270, round(270 * height / width))
    pad, head = 24, 40
    columns = min(columns, len(plan["scenes"]))
    rows = (len(plan["scenes"]) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * (thumb[0] + pad) + pad, rows * (thumb[1] + head + pad) + pad), (24, 24, 24))
    pen = ImageDraw.Draw(sheet)
    label_font = ImageFont.truetype(plan["font"], 20)
    start = 0.0
    for index, scene in enumerate(plan["scenes"]):
        frame = Image.new("RGB", plan["size"], (45, 45, 45)) if scene["video"] else background(scene, plan["size"])
        frame = frame.convert("RGBA")
        frame.alpha_composite(text_layer(scene, plan))
        x = pad + (index % columns) * (thumb[0] + pad)
        y = pad + (index // columns) * (thumb[1] + head + pad)
        label = "{}   {:g}-{:g} s".format(index + 1, start, start + scene["seconds"])
        label += "  video" if scene["video"] else ""
        label += "  " + scene["label"] if scene["label"] else ""
        pen.text((x, y + 8), label, font=label_font, fill=plan["accent"])
        sheet.paste(frame.convert("RGB").resize(thumb, Image.LANCZOS), (x, y + head))
        start += scene["seconds"]
    buffer = io.BytesIO()
    sheet.save(buffer, format="PNG" if output.lower().endswith(".png") else "JPEG", quality=90)
    return kitlib.write_new(output, buffer.getvalue())


def need_tool(name):
    if not shutil.which(name):
        raise KitError("{} is not on PATH; install FFmpeg".format(name))


def ffmpeg(args, cwd):
    result = subprocess.run(["ffmpeg", "-v", "error", "-y"] + args, cwd=cwd, capture_output=True, text=True,
                            errors="replace")
    if result.returncode:
        raise KitError("ffmpeg failed:\n" + result.stderr.strip()[-1500:])


def scene_clip(index, scene, plan, work, zoom):
    """Render one scene to an identically encoded clip, so the clips join without re-encoding."""
    width, height = plan["size"]
    seconds = scene["seconds"]
    frames = round(seconds * FPS)
    text_name, out_name = "text_%02d.png" % index, "clip_%02d.mp4" % index
    text_layer(scene, plan).save(os.path.join(work, text_name))
    if scene["video"]:
        inputs = ["-stream_loop", "-1", "-i", scene["video"]]
        if scene["fit"] == "blur":
            graph = ("[0:v]fps={f},split[a][b];[a]scale=w={w}:h={h}:force_original_aspect_ratio=increase,"
                     "crop={w}:{h},gblur=sigma=40,lutyuv=y=val*0.35[back];"
                     "[b]scale=w={w}:h={h}:force_original_aspect_ratio=decrease[front];"
                     "[back][front]overlay=(W-w)/2:(H-h)/2[base]")
        else:
            graph = ("[0:v]fps={f},scale=w={w}:h={h}:force_original_aspect_ratio=increase,"
                     "crop={w}:{h}:(iw-{w})*{x}:(ih-{h})*{x}[base]")
    else:
        still = "still_%02d.png" % index
        background(scene, plan["size"]).save(os.path.join(work, still))
        inputs = ["-loop", "1", "-framerate", str(FPS), "-i", still]
        if scene["image"] and zoom > 0:
            # zoom on a 2x copy: rounding at 1x makes a slow zoom shake
            graph = ("[0:v]scale={w2}:{h2},zoompan=z='1+{zoom}*on/{n}':x='iw/2-(iw/zoom/2)':"
                     "y='ih/2-(ih/zoom/2)':d=1:s={w}x{h}:fps={f}[base]")
        else:
            graph = "[0:v]null[base]"
    graph = graph.format(f=FPS, w=width, h=height, w2=width * 2, h2=height * 2, x=scene["focus"],
                         zoom=zoom, n=frames)
    # the first frame of the video keeps its text: it is what people see before they press play
    text_filter = "format=rgba" if index == 1 else "format=rgba,fade=t=in:st={}:d=0.4:alpha=1".format(FADE)
    finish = [] if index == 1 else ["fade=t=in:st=0:d={}".format(FADE)]
    if index < len(plan["scenes"]):
        finish.append("fade=t=out:st={}:d={}".format(round(seconds - FADE, 3), FADE))
    graph += ";[1:v]{}[t];[base][t]overlay=0:0,{}[v]".format(
        text_filter, ",".join(finish + ["setsar=1", "format=yuv420p"]))
    ffmpeg(inputs + ["-loop", "1", "-framerate", str(FPS), "-i", text_name, "-filter_complex", graph,
                     "-map", "[v]", "-frames:v", str(frames), "-r", str(FPS), "-c:v", "libx264",
                     "-profile:v", "high", "-preset", "medium", "-crf", "20", "-maxrate", "2800k",
                     "-bufsize", "5600k", out_name], work)
    return out_name


def total_seconds(plan):
    """Length on a whole number of frames."""
    return sum(round(s["seconds"] * FPS) for s in plan["scenes"]) / FPS


def assemble(plan, work, zoom=0.06, music_gain=-18.0):
    """Return the path of the finished video inside `work`."""
    need_tool("ffmpeg")
    clips = [scene_clip(i, s, plan, work, zoom) for i, s in enumerate(plan["scenes"], 1)]
    with open(os.path.join(work, "clips.txt"), "w", encoding="utf-8") as handle:
        handle.write("".join("file '{}'\n".format(c) for c in clips))
    args = ["-f", "concat", "-safe", "0", "-i", "clips.txt"]
    total = total_seconds(plan)
    fade_out = min(2.5, total / 3)
    music_fade = "afade=t=in:d=0.5,afade=t=out:st={:.3f}:d={:.3f}".format(total - fade_out, fade_out)
    graph = None
    if plan["voice"] and plan["music"]:
        args += ["-i", plan["voice"], "-stream_loop", "-1", "-i", plan["music"]]
        graph = ("[1:a]apad,atrim=0:{t}[s];"
                 "[2:a]atrim=0:{t},volume={g}dB,{m}[m];"
                 "[s][m]amix=inputs=2:duration=first:normalize=0,aresample=44100[a]")
    elif plan["voice"]:
        args += ["-i", plan["voice"]]
        graph = "[1:a]apad,atrim=0:{t},aresample=44100[a]"
    elif plan["music"]:
        args += ["-stream_loop", "-1", "-i", plan["music"]]
        graph = "[1:a]atrim=0:{t},volume={g}dB,{m},aresample=44100[a]"
    if graph:
        args += ["-filter_complex", graph.format(t=round(total, 3), m=music_fade, g=music_gain), "-map", "0:v", "-map", "[a]",
                 "-c:a", "aac", "-b:a", "160k", "-ac", "2"]
    ffmpeg(args + ["-c:v", "copy", "-t", str(round(total, 3)), "-movflags", "+faststart", "final.mp4"], work)
    return os.path.join(work, "final.mp4")


def verify(path, size, seconds, max_mb):
    """Measure the file with ffprobe. Returns (facts, problems)."""
    need_tool("ffprobe")
    result = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path],
                            capture_output=True, text=True)
    if result.returncode:
        raise KitError("ffprobe failed: " + result.stderr.strip()[-500:])
    info = json.loads(result.stdout)
    video = next(s for s in info["streams"] if s["codec_type"] == "video")
    audio = next((s["codec_name"] for s in info["streams"] if s["codec_type"] == "audio"), "none")
    facts = {
        "video": "{} {}".format(video["codec_name"], video.get("profile")),
        "pixel_format": video.get("pix_fmt"),
        "size": "{}x{}".format(video["width"], video["height"]),
        "seconds": float(info["format"]["duration"]),
        "audio": audio,
        "megabytes": os.path.getsize(path) / 1_000_000,
    }
    problems = []
    if facts["video"] != "h264 High":
        problems.append("video codec is " + facts["video"])
    if facts["pixel_format"] != "yuv420p":
        problems.append("pixel format is " + str(facts["pixel_format"]))
    if (video["width"], video["height"]) != tuple(size):
        problems.append("frame size is " + facts["size"])
    if abs(facts["seconds"] - seconds) > 0.2:
        problems.append("duration is {:.2f} s, expected {:.2f} s".format(facts["seconds"], seconds))
    if max_mb and facts["megabytes"] > max_mb:
        problems.append("file is {:.1f} MB, over --max-mb {:g}".format(facts["megabytes"], max_mb))
    return facts, problems


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("storyboard", help="JSON file")
    parser.add_argument("--sheet", help="write a contact sheet of all scenes (no ffmpeg needed)")
    parser.add_argument("--out", help="video to write (.mp4)")
    parser.add_argument("--size", default="1080x1920")
    parser.add_argument("--font", help="TrueType font file")
    parser.add_argument("--zoom", type=float, default=0.06, help="slow zoom on still images, 0 to switch off")
    parser.add_argument("--music-gain", type=float, default=-18.0,
                        help="music level in dB, relative to the file's own level (default -18, 0 = unchanged)")
    parser.add_argument("--max-seconds", type=float, default=90)
    parser.add_argument("--max-mb", type=float, default=10, help="size limit checked at the end, 0 for none")
    args = parser.parse_args(argv)
    try:
        if not 0 <= args.zoom <= 0.5:
            raise KitError("--zoom must be between 0 and 0.5")
        if not -60 <= args.music_gain <= 6:
            raise KitError("--music-gain must be between -60 and 6 dB")
        if args.out and not args.out.lower().endswith(".mp4"):
            raise KitError("--out must end in .mp4")
        plan = load_plan(args.storyboard, kitlib.parse_size(args.size), args.font, args.max_seconds)
        print("storyboard OK: {} scene(s), {:g} s".format(len(plan["scenes"]), plan["total"]))
        if args.sheet:
            print("sheet: " + contact_sheet(plan, args.sheet))
        if not args.out:
            return 0
        with tempfile.TemporaryDirectory(prefix="reel_") as work:
            built = assemble(plan, work, args.zoom, args.music_gain)
            with open(built, "rb") as handle:
                written = kitlib.write_new(args.out, handle.read())
        facts, problems = verify(written, plan["size"], total_seconds(plan), args.max_mb)
        print("video: " + written)
        print("{video}, {pixel_format}, {size}, {seconds:.2f} s, audio {audio}, {megabytes:.1f} MB".format(**facts))
        for problem in problems:
            print("- " + problem)
        print("VERIFY " + ("OK" if not problems else "FAIL ({})".format(len(problems))))
        return 1 if problems else 0
    except (KitError, OSError) as error:
        print("ERROR: {}".format(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
