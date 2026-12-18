#!/usr/bin/env python3
"""Test the compiler on pictures it paints itself in a temporary folder.

Every validation rule gets one deliberately broken movie file, and the rendering
promises (frame count, cache, chapters, approval gate, transition direction) are
checked by looking at real output. Needs ffmpeg and ffprobe.
"""
import argparse
import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import scene_compiler as sc  # noqa: E402
from pngdraw import Canvas  # noqa: E402

results = []


def check(name, ok, detail=""):
    results.append(bool(ok))
    if not ok:
        print(f"FAIL {name} {detail}")


def cli(*args):
    c = subprocess.run([sys.executable, "-B", str(HERE / "scene_compiler.py")] + [str(a) for a in args],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return c.returncode, c.stdout + c.stderr


def probe_frames(path):
    c = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                        "stream=nb_read_frames", "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    return int(c.stdout.strip().split(",")[0])


def pixel(path, frame, x, y):
    """RGB of one pixel; x and y are fractions of the picture."""
    c = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf",
                        f"select=eq(n\\,{frame}),crop=2:2:iw*{x}:ih*{y},format=rgb24", "-frames:v", "1",
                        "-f", "rawvideo", "-"], capture_output=True)
    return tuple(c.stdout[:3])


def is_red(p):
    return len(p) == 3 and p[0] > 180 and p[2] < 80


def is_blue(p):
    return len(p) == 3 and p[2] > 180 and p[0] < 80


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        print("error: ffmpeg and ffprobe must be on PATH", file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory(prefix="scene_selftest_", ignore_cleanup_errors=True) as tmp:
        d = Path(tmp) / "it's a folder"          # quote and space on purpose
        d.mkdir()
        for name, colour in (("red.png", (255, 0, 0, 255)), ("blue.png", (0, 0, 255, 255)),
                             ("dot.png", (255, 255, 255, 255))):
            Canvas(*(64, 36) if name != "dot.png" else (8, 8), colour).save(d / name)
        (d / "broken.png").write_bytes(b"not a picture")
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=frequency=440:duration=8",
                        str(d / "tone.wav")], check=True)
        good = {"width": 640, "height": 360, "fps": 10, "scenes": [
            {"id": "a", "chapter": "one", "duration": 2, "background": {"image": "red.png"},
             "transition": {"type": "paper_wipe", "duration": 1}},
            {"id": "b", "chapter": "two", "duration": 2, "background": {"image": "blue.png"}}]}

        def movie(change=None, name="m.json"):
            m = copy.deepcopy(good)
            if change:
                change(m)
            path = d / name
            path.write_text(json.dumps(m), encoding="utf-8")
            return path

        def scene(m):
            return m["scenes"][0]

        def layer(**extra):
            return dict({"image": "dot.png", "x": 1, "y": 1, "width": 20}, **extra)

        code, out = cli(movie(), "--check")
        check("valid movie passes", code == 0 and "OK: 2 scenes" in out, out)

        broken = {
            "unknown key": (lambda m: scene(m).update(durration=2), "unknown key"),
            "missing duration": (lambda m: scene(m).pop("duration"), "'duration' is required"),
            "negative duration": (lambda m: scene(m).update(duration=-1), "at least"),
            "odd size": (lambda m: m.update(width=641), "even"),
            "duplicate id": (lambda m: scene(m).update(id="b"), "used twice"),
            "bad id": (lambda m: scene(m).update(id="a/b"), "letters"),
            "missing background": (lambda m: scene(m).pop("background"), "'background' is required"),
            "image and video": (lambda m: scene(m)["background"].update(video="red.png"), "exactly one"),
            "missing file": (lambda m: scene(m)["background"].update(image="nope.png"), "file not found"),
            "unknown motion": (lambda m: scene(m)["background"].update(motion="spiral"), "unknown motion"),
            "unknown transition": (lambda m: scene(m).update(transition="teleport"), "unknown transition"),
            "unknown ease": (lambda m: scene(m).update(layers=[layer(move={"ease": "wobbly"})]), "unknown ease"),
            "unknown idle": (lambda m: scene(m).update(layers=[layer(idle=[{"type": "dance"}])]), "unknown idle"),
            "leave without exit": (lambda m: scene(m).update(layers=[layer(leave={"x": 0, "y": 0})]), "needs 'exit'"),
            "exit before enter": (lambda m: scene(m).update(layers=[layer(enter=1, exit=0.5)]), "later than"),
            "typewriter without x": (lambda m: scene(m).update(text=[{"text": "hi", "y": 1, "typewriter": 1}]),
                                     "needs 'x'"),
            "bad colour": (lambda m: scene(m).update(text=[{"text": "hi", "y": 1, "color": "red"}]), "hex"),
        }
        for name, (change, expect) in broken.items():
            code, out = cli(movie(change), "--check")
            check(name, code == 2 and expect in out, f"(exit {code}) {out}")

        build = d / "build"
        code, out = cli(movie(), "--out", build, "--final")
        check("final needs approval", code == 2 and "approve-final" in out and not build.exists(), out)

        code, out = cli(movie(), "--out", build, "--approve-final", "--audio", d / "tone.wav")
        preview = build / "preview.mp4"
        check("approval alone stays a preview", code == 0 and "preview 854" not in out and preview.exists(), out)
        check("transition keeps the length", preview.exists() and probe_frames(preview) == 40, out)

        if preview.exists():
            # the wipe is centred on frame 20: old scene at frame 14, both half way, new scene at frame 26
            check("wipe starts on the old scene", is_red(pixel(preview, 15, 0.1, 0.5))
                  and is_red(pixel(preview, 15, 0.9, 0.5)), str(pixel(preview, 15, 0.1, 0.5)))
            check("wipe half way shows both", is_blue(pixel(preview, 20, 0.1, 0.8))
                  and is_red(pixel(preview, 20, 0.9, 0.8)), str(pixel(preview, 20, 0.1, 0.8)))
            check("wipe ends on the new scene", is_blue(pixel(preview, 26, 0.9, 0.8)), str(pixel(preview, 26, 0.9, 0.8)))
            streams = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of",
                                      "csv=p=0", str(preview)], capture_output=True, text=True).stdout.split()
            check("audio is laid under the picture", "audio" in streams, str(streams))

        code, out = cli(movie(), "--out", build)
        check("second run renders nothing", code == 0 and "rendered 0 of 2" in out, out)

        code, out = cli(movie(lambda m: m["scenes"][1]["background"].update(motion="zoom_in")), "--out", build)
        check("one edit renders one scene", code == 0 and "rendered 1 of 2" in out and "a: cached" in out, out)

        code, out = cli(movie(), "--out", build, "--plan")
        check("plan renders nothing", code == 0 and "cached" in out and "wrote" not in out, out)

        code, out = cli(movie(), "--out", build, "--chapter", "two")
        chapter = build / "preview_two.mp4"
        check("chapter preview", code == 0 and chapter.exists() and probe_frames(chapter) == 20, out)

        code, out = cli(movie(), "--out", build, "--chapter", "three")
        check("unknown chapter", code == 2 and "no chapter" in out, out)

        code, out = cli(movie(), "--out", build, "--final", "--approve-final")
        final = build / "final.mp4"
        check("approved final has full size", code == 0 and final.exists() and sc.probe_size(final) == (640, 360), out)

        def everything(m):
            m["scenes"][0]["background"]["motion"] = "pan_right"
            m["scenes"][0]["layers"] = [
                layer(enter=0.2, exit=1.8, move={"from": {"x": -40, "rotate": 30, "scale": 0.3}, "ease": "bounceOut"},
                      leave={"x": 600, "y": 10, "rotate": 90}, parallax={"dx": 30},
                      idle=[{"type": t} for t in sc.IDLES]),
                layer(pivot="top", idle=[{"type": "pendulum", "amplitude": 20}])] + [
                layer(move={"from": {"y": 300}, "ease": e, "duration": 0.5}) for e in sc.EASES]
            m["scenes"][0]["text"] = [{"text": "it's 100%: [ok]", "x": 20, "y": 300, "typewriter": 1, "box": "202020"}]
            m["scenes"][0]["transition"] = "auto"

        code, out = cli(movie(everything), "--out", d / "all")
        check("every ease, idle and a typewriter render", code == 0 and probe_frames(d / "all" / "preview.mp4") == 40,
              out[-600:])
        check("busy scene is warned about", "more than 3" in out, out[:300])

        for kind in sc.BUILTIN + tuple(sc.CUSTOM):
            code, out = cli(movie(lambda m: scene(m)["transition"].update(type=kind)), "--out", d / "tr")
            if code != 0 or probe_frames(d / "tr" / "preview.mp4") != 40:
                check(f"transition {kind}", False, out[-400:])
                break
        else:
            check("every transition renders", True)

        def many(m):
            # one cut after scene 2, then 27 scenes in one run: longer than MAX_RUN, so it is joined in stages
            m["scenes"] = [{"id": f"s{i}", "duration": 0.6, "background": {"image": "red.png" if i % 2 else "blue.png"},
                            "transition": "cut" if i == 2 else {"type": "fade", "duration": 0.2}} for i in range(30)]

        code, out = cli(movie(many), "--out", d / "many")
        check("30 scenes with cuts and staged joins", code == 0 and probe_frames(d / "many" / "preview.mp4") == 180,
              out[-400:])

        check("ffmpeg version text is read",
              [sc.major_of(v) for v in ("ffmpeg version 6.1.1-3ubuntu5.2 Copyright", "ffmpeg version 7.0.2 Copyright",
                                        "ffmpeg version n7.1 Copyright", "ffmpeg version 9.1-full_build-www.gyan.dev",
                                        "ffmpeg version N-118000-gabcdef Copyright")] == [6, 7, 7, 9, 99]
              and [sc.major_of("ffmpeg version N-1-g1 libavfilter  9. 12.100 /  9. 12.100"),
                   sc.major_of("ffmpeg version N-2-g2 libavfilter 10.  4.100 / 10.  4.100")] == [6, 7])

        def crowded(m):
            # many layers make the filtergraph longer than LONG_GRAPH, so it is passed to ffmpeg as a file
            scene(m)["layers"] = [layer(x=i % 60, y=i % 30) for i in range(60)]

        code, out = cli(movie(crowded), "--out", d / "crowded")
        graph_files = list((d / "crowded").glob("graphs/*.txt"))
        check("a filtergraph over LONG_GRAPH characters is read from a file and renders",
              code == 0 and graph_files and max(len(g.read_text(encoding="utf-8")) for g in graph_files) >= sc.LONG_GRAPH
              and probe_frames(d / "crowded" / "preview.mp4") == 40, out[-400:])

        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=blue:s=64x36:r=25:d=0.5", "-pix_fmt",
                        "yuv420p", str(d / "short.mp4")], check=True)
        code, out = cli(movie(lambda m: m["scenes"][1].update(background={"video": "short.mp4"})), "--out", d / "vid")
        clip = d / "vid" / "preview.mp4"
        check("short video background holds its last frame", code == 0 and probe_frames(clip) == 40
              and is_blue(pixel(clip, 39, 0.5, 0.8)), out[-500:])

        # same path, same byte size, same modified time, different picture: the old clip must not come back
        stale = d / "stale.png"
        red_bytes = (d / "red.png").read_bytes()
        stale.write_bytes(red_bytes)
        sm = movie(lambda m: m.update(scenes=[
            {"id": "a", "duration": 1, "background": {"image": "stale.png"}},
            {"id": "b", "duration": 1, "background": {"image": "blue.png"}}]), name="stale.json")
        code, out = cli(sm, "--out", d / "stale")
        check("stale test: first build renders both", code == 0 and "rendered 2 of 2" in out, out)
        first = stale.stat()
        blue_bytes = (d / "blue.png").read_bytes()
        if len(blue_bytes) <= len(red_bytes):
            stale.write_bytes(blue_bytes + b"\0" * (len(red_bytes) - len(blue_bytes)))   # bytes after IEND are ignored
            os.utime(stale, ns=(first.st_atime_ns, first.st_mtime_ns))
            now = stale.stat()
            check("stale test: size and time stamp really are equal",
                  (now.st_size, now.st_mtime_ns) == (first.st_size, first.st_mtime_ns), str(now))
            code, out = cli(sm, "--out", d / "stale")
            check("same size and time, new content: the scene renders again",
                  code == 0 and "rendered 1 of 2" in out and "b: cached" in out, out)
            check("the new picture is what shows", is_blue(pixel(d / "stale" / "preview.mp4", 5, 0.5, 0.8)),
                  str(pixel(d / "stale" / "preview.mp4", 5, 0.5, 0.8)))
        else:
            check("stale test: blue picture fits in the red one's size", False, f"{len(blue_bytes)} > {len(red_bytes)}")

        half = (d / "red.png").read_bytes()
        (d / "half.png").write_bytes(half[:len(half) // 2])
        for bad in ("broken.png", "half.png"):     # without a decode check ffmpeg would loop on these for ever
            code, out = cli(movie(lambda m: scene(m)["background"].update(image=bad)), "--out", d / "bad")
            check(f"{bad} stops cleanly", code == 2 and not list((d / "bad" / "clips").glob("*.mp4")),
                  f"(exit {code}) {out}")
    print(f"SELFTEST {'OK' if all(results) else 'FAILED'} {sum(results)}/{len(results)}")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
