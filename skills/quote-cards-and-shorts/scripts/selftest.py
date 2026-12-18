#!/usr/bin/env python3
"""Self-test: builds its own pictures, sound and storyboards, then breaks each rule on purpose.

    python selftest.py        prints SELFTEST OK n/n, exit 0 (1 on failure)

The video cases need ffmpeg and ffprobe; without them they are reported as skipped.
"""
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_reel  # noqa: E402
import pick_images  # noqa: E402
import quote_card  # noqa: E402
from kitlib import Image  # noqa: E402

CASES = []


def case(name, ok):
    CASES.append((name, bool(ok)))


def run(module, *argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        code = module.main([str(a) for a in argv])
    return code, out.getvalue()


def says(module, argv, code, fragment):
    got, text = run(module, *argv)
    return got == code and fragment in text


def read(path):
    with open(path, "rb") as handle:
        return handle.read()


def save_picture(path, size, colour):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.new("RGB", size, colour).save(path)
    return path


def card_cases(tmp):
    photo = save_picture(os.path.join(tmp, "photo.png"), (800, 1000), (90, 60, 120))
    out = os.path.join(tmp, "card.jpg")
    code, _ = run(quote_card, photo, out, "A short line", "and another")
    case("card is written", code == 0 and os.path.isfile(out))
    with Image.open(out) as image:
        case("card is 1080x1350", image.size == (1080, 1350))
    first = read(out)
    run(quote_card, photo, out, "Different text")
    case("existing card is not overwritten", read(out) == first and os.path.isfile(os.path.join(tmp, "card_v2.jpg")))
    run(quote_card, photo, out, "Third text")
    case("third write gets _v3", os.path.isfile(os.path.join(tmp, "card_v3.jpg")))
    with Image.open(photo) as image:
        case("source photo is untouched", image.getpixel((5, 5)) == (90, 60, 120))
    case("too long line is refused", says(quote_card, [photo, out, "very long words " * 8], 2, "line too long"))
    case("too many lines are refused", says(quote_card, [photo, out] + ["line"] * 12, 2, "do not fit"))
    case("blank text is refused", says(quote_card, [photo, out, "  "], 2, "at least one line"))
    case("missing photo is refused", says(quote_card, [photo + "x", out, "hi"], 2, "file not found"))
    broken = os.path.join(tmp, "broken.jpg")
    with open(broken, "w") as handle:
        handle.write("not an image")
    case("unreadable photo is refused", says(quote_card, [broken, out, "hi"], 2, "cannot read image"))
    case("bad colour is refused", says(quote_card, [photo, out, "hi", "--accent", "greenish"], 2, "not a colour"))
    case("bad size is refused", says(quote_card, [photo, out, "hi", "--size", "tall"], 2, "size must"))
    case("bad font size is refused", says(quote_card, [photo, out, "hi", "--font-size", "5"], 2, "--font-size"))
    case("bad focus is refused", says(quote_card, [photo, out, "hi", "--focus-y", "2"], 2, "--focus-y"))
    case("missing font is refused", says(quote_card, [photo, out, "hi", "--font", "no.ttf"], 2, "font file"))
    case("wrong output type is refused", says(quote_card, [photo, out + ".gif", "hi"], 2, "must end in"))


def picker_cases(tmp):
    library, jobs = os.path.join(tmp, "library"), os.path.join(tmp, "jobs")
    paths = [save_picture(os.path.join(library, "img_20300101000{}.png".format(i)), (40, 40), (i * 40, 0, 0))
             for i in range(1, 5)]
    os.makedirs(os.path.join(jobs, "day1"))
    case("all unused at first", says(pick_images, [library, "--used", jobs], 0, "UNUSED: 4"))
    shutil.copy(paths[0], os.path.join(jobs, "day1", os.path.basename(paths[0])))
    case("same name counts as used", says(pick_images, [library, "--used", jobs], 0, "UNUSED: 3"))
    shutil.copy(paths[1], os.path.join(jobs, "day1", "renamed.png"))
    case("renamed copy is found by its bytes", says(pick_images, [library, "--used", jobs], 0, "UNUSED: 2"))
    save_picture(os.path.join(jobs, "day1", "download_203001010003.jpg"), (20, 20), (1, 2, 3))
    case("re-encoded copy is missed without an id", says(pick_images, [library, "--used", jobs], 0, "UNUSED: 2"))
    ids = [library, "--used", jobs, "--id-regex", r"_(\d{12})\."]
    case("re-encoded copy is found by id", says(pick_images, ids, 0, "UNUSED: 1"))
    case("shortage exits 3", says(pick_images, ids + ["--need", "2"], 3, "NOT ENOUGH"))
    target = os.path.join(jobs, "day2")
    run(pick_images, *(ids + ["--need", "2", "--copy-to", target]))
    case("shortage copies nothing", not os.path.exists(target))
    code, _ = run(pick_images, *(ids + ["--need", "1", "--copy-to", target]))
    case("copy marks the image as used", code == 0 and says(pick_images, ids, 0, "UNUSED: 0"))
    case("library files are never changed", len(os.listdir(library)) == 4)
    shutil.copy(paths[3], os.path.join(library, "twin.png"))
    case("two identical library files count once", says(pick_images, [library, "--used", target], 0, "UNUSED: 3"))
    os.remove(os.path.join(library, "twin.png"))
    case("mistyped used folder is an error", says(pick_images, [library, "--used", jobs + "x"], 2, "folder not found"))
    case("copy outside the used folders is refused",
         says(pick_images, ids + ["--need", "1", "--copy-to", os.path.join(tmp, "else")], 2, "inside a --used"))
    case("copy without --need is refused", says(pick_images, ids + ["--copy-to", target], 2, "needs --need"))
    case("used folder around the library is refused",
         says(pick_images, [library, "--used", tmp], 2, "contains the library"))
    case("bad id regex is refused", says(pick_images, [library, "--used", jobs, "--id-regex", "("], 2, "regular"))
    case("name filter limits the library",
         says(pick_images, [library, "--used", jobs, "--name-regex", "0004"], 0, "library: 1 "))


def board(tmp, data, name="board.json"):
    path = os.path.join(tmp, name)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(data, handle)
    return path


def storyboard_cases(tmp):
    save_picture(os.path.join(tmp, "tall.png"), (600, 1000), (30, 90, 60))
    save_picture(os.path.join(tmp, "wide.png"), (1000, 500), (200, 40, 40))
    scene = {"image": "tall.png", "seconds": 1, "lines": ["Hello"]}
    good = {"scenes": [scene, {"seconds": 1, "lines": ["Bye"]}]}
    path = board(tmp, good)
    sheet = os.path.join(tmp, "sheet.jpg")
    case("valid storyboard passes", says(make_reel, [path, "--sheet", sheet], 0, "storyboard OK: 2 scene(s), 2 s"))
    first = read(sheet)
    run(make_reel, path, "--sheet", sheet)
    case("sheet is not overwritten", read(sheet) == first and os.path.isfile(os.path.join(tmp, "sheet_v2.jpg")))

    def refused(data, fragment, *extra):
        return says(make_reel, [board(tmp, data, "bad.json"), *extra], 2, fragment)

    def with_scene(**changes):
        return {"scenes": [dict(scene, **changes)]}

    case("empty scene list", refused({"scenes": []}, "non-empty"))
    case("unknown top key", refused(dict(good, musik="a.mp3"), "unknown key"))
    case("unknown scene key", refused(with_scene(second=2), "unknown key"))
    case("zero seconds", refused(with_scene(seconds=0), "seconds must"))
    case("image and video together", refused(with_scene(video="tall.png"), "not both"))
    case("missing picture", refused(with_scene(image="none.png"), "file not found"))
    case("missing music", refused(dict(good, music="none.mp3"), "file not found"))
    case("wrong fit", refused(with_scene(fit="stretch"), '"fit"'))
    case("focus out of range", refused(with_scene(focus=2), "focus must"))
    case("empty line", refused(with_scene(lines=[""]), '"lines"'))
    case("line wider than the frame", refused(with_scene(lines=["far too many words " * 6]), "line too long"))
    case("text outside the frame", refused(with_scene(text_y=1), "leaves the frame"))
    case("over the length limit", refused(good, "limit is", "--max-seconds", "1"))
    case("zoom out of range", refused(good, "--zoom", "--zoom", "2"))
    broken = os.path.join(tmp, "notjson.json")
    with open(broken, "w") as handle:
        handle.write("{")
    case("broken JSON", says(make_reel, [broken], 2, "cannot read storyboard"))
    wide = {"image": os.path.join(tmp, "wide.png"), "fit": "blur", "focus": 0.5}
    fitted = make_reel.background(wide, (1080, 1920))
    case("blur fit keeps the whole width", fitted.getpixel((2, 960)) == (200, 40, 40) and fitted.getpixel((2, 50))[0] < 120)


def video_cases(tmp):
    def ff(*args):
        subprocess.run(["ffmpeg", "-v", "error", "-y", *args], cwd=tmp, check=True)

    ff("-f", "lavfi", "-i", "sine=frequency=220:duration=1", "tone.wav")
    ff("-f", "lavfi", "-i", "testsrc=size=640x360:rate=25:duration=1", "-pix_fmt", "yuv420p", "clip.mp4")
    data = {"voice": "tone.wav", "music": "tone.wav", "scenes": [
        {"image": "tall.png", "seconds": 1, "lines": ["One"]},
        {"video": "clip.mp4", "seconds": 2, "fit": "blur", "lines": ["Two"]},
        {"video": "clip.mp4", "seconds": 1},
        {"seconds": 1, "lines": ["End"]}]}
    path = board(tmp, data, "video.json")
    out = os.path.join(tmp, "reel.mp4")
    code, text = run(make_reel, path, "--out", out, "--size", "360x640")
    if code:
        print(text)
    case("video is built and verified", code == 0 and "VERIFY OK" in text)
    case("video is H.264 High, yuv420p, 5 s with audio", "h264 High, yuv420p, 360x640, 5.00 s, audio aac" in text)
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=duration",
                            "-of", "csv=p=0", out], capture_output=True, text=True).stdout.split()
    case("voice + music: one audio stream, 5 s long", len(probe) == 1 and abs(float(probe[0]) - 5.0) < 0.2)
    voice_only = board(tmp, dict(data, music=None), "voice_only.json")
    music_only = board(tmp, dict(data, voice=None), "music_only.json")
    for label, sb in (("voice only", voice_only), ("music only", music_only)):
        o = os.path.join(tmp, label.replace(" ", "_") + ".mp4")
        c, t = run(make_reel, sb, "--out", o, "--size", "360x640", "--music-gain", "-12")
        case(label + " reel has audio", c == 0 and "audio aac" in t)
    case("bad music gain refused", says(make_reel, [path, "--music-gain", "20"], 2, "--music-gain"))
    first = read(out)
    run(make_reel, path, "--out", out, "--size", "360x640")
    case("video is not overwritten", read(out) == first and os.path.isfile(os.path.join(tmp, "reel_v2.mp4")))
    case("size limit is reported", says(make_reel, [path, "--out", out, "--size", "360x640", "--max-mb", "0.001"],
                                        1, "over --max-mb"))
    case("wrong video type is refused", says(make_reel, [path, "--out", out + ".mov"], 2, "end in .mp4"))


def main():
    with tempfile.TemporaryDirectory() as tmp:
        for name, group in (("card", card_cases), ("picker", picker_cases), ("storyboard", storyboard_cases)):
            folder = os.path.join(tmp, name)
            os.makedirs(folder)
            group(folder)
        if shutil.which("ffmpeg") and shutil.which("ffprobe"):
            video_cases(os.path.join(tmp, "storyboard"))
        else:
            print("SKIPPED: 5 video cases (ffmpeg and ffprobe not found)")
    passed = sum(ok for _, ok in CASES)
    for name, ok in CASES:
        if not ok:
            print("FAIL: " + name)
    print("SELFTEST {} {}/{}".format("OK" if passed == len(CASES) else "FAIL", passed, len(CASES)))
    return 0 if passed == len(CASES) else 1


if __name__ == "__main__":
    if sys.argv[1:]:
        print(__doc__)
        sys.exit(0 if sys.argv[1] in ("-h", "--help") else 2)
    sys.exit(main())
