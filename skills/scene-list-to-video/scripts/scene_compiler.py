#!/usr/bin/env python3
"""Compile a JSON scene list into a video with ffmpeg.

Each scene becomes its own cached clip, then the clips are joined. A scene is
rendered again only when something that affects its pixels has changed.

Examples:
  python scene_compiler.py movie.json --out build --check
  python scene_compiler.py movie.json --out build                  # 480p preview
  python scene_compiler.py movie.json --out build --chapter intro  # one chapter
  python scene_compiler.py movie.json --out build --final --approve-final

Exit codes: 0 done, 1 ffmpeg failed, 2 bad input or missing approval.
"""
import argparse
import functools
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

VERSION = "1.0"
LOW_PRIORITY = getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)
MAX_RUN = 24                # most clips joined by one xfade graph; longer runs are joined in stages
LONG_GRAPH = 6000           # longer filtergraphs go to a file (Windows command line limit)
PREVIEW_HEIGHT = 480

MOTIONS = ("none", "zoom_in", "zoom_out", "pan_right", "pan_left", "pan_down", "pan_up")
EASES = ("linear", "easeIn", "easeOut", "easeInOut", "backOut", "bounceOut", "elastic", "gravity")
IDLES = ("bob", "float", "breathe", "sway", "shake", "orbit", "spin", "bounce", "walk",
         "spring", "pendulum", "drift", "push", "stretch", "pulse")
BUILTIN = ("fade", "fadeblack", "fadewhite", "dissolve", "wipeleft", "wiperight", "wipeup", "wipedown",
           "slideleft", "slideright", "slideup", "slidedown", "smoothleft", "smoothright",
           "circleopen", "circleclose", "radial", "pixelize")
# Own transitions. ffmpeg's P runs from 1 (old scene) to 0 (new scene), so progress is 1-P.
# All coordinates are relative, so the edge matches on every colour plane and at every resolution.
_EDGE = "((1-P)*1.08-0.04+0.012*sin(Y/H*75)+0.006*sin(Y/H*313+1.3))"
CUSTOM = {
    "paper_wipe": f"if(lt(X/W,{_EDGE}),B,A)",
    "paper_wipe_rtl": f"if(gt(X/W,1-{_EDGE}),B,A)",
    "paint_circle": "if(lt(hypot(X-W/2,Y-H/2),(1-P)*1.1*hypot(W/2,H/2)+W*0.03*sin(atan2(Y-H/2,X-W/2)*9)*P*(1-P)*4),B,A)",
    "diagonal_tear": "if(lt((X/W+Y/H)*0.5,(1-P)*1.12-0.06+0.012*sin(Y/H*97+X/W*58)),B,A)",
    "blinds": "if(lt(X/W,clip((1-P)*1.5-0.5*floor(Y*8/H)/7,0,1)),B,A)",
}
# "auto": the more that moves in a scene, the calmer the transition next to it.
AUTO = {"soft": (("fade", "smoothleft"), 0.4),
        "medium": (("paper_wipe", "paper_wipe_rtl", "smoothright"), 0.9),
        "lively": (("paint_circle", "diagonal_tear", "blinds"), 0.9)}
FONT_CANDIDATES = ("C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/arial.ttf",
                   "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                   "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
                   "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
                   "/System/Library/Fonts/Supplemental/Arial Bold.ttf")

KEYS = {
    "movie": {"width", "height", "fps", "font", "audio", "scenes"},
    "scene": {"id", "chapter", "duration", "background", "layers", "text", "transition"},
    "background": {"image", "video", "start", "motion", "zoom"},
    "layer": {"image", "x", "y", "width", "enter", "exit", "fade", "rotate", "pivot", "move", "leave", "idle", "parallax"},
    "move": {"from", "duration", "ease"},
    "from": {"x", "y", "scale", "rotate"},
    "leave": {"x", "y", "scale", "rotate", "duration", "ease"},
    "idle": {"type", "amplitude", "frequency", "damping", "axis", "direction", "start"},
    "parallax": {"dx", "dy", "ease"},
    "text": {"text", "x", "y", "size", "color", "outline_color", "box", "box_opacity", "start", "end", "typewriter"},
    "transition": {"type", "duration"},
}


def major_of(version_text):
    """Major version from the text of `ffmpeg -version`. A git build does not name one: libavfilter 10 or newer
    is ffmpeg 7 or newer, and a build that says neither counts as new."""
    found = re.search(r"ffmpeg version n?(\d+)\.", version_text)
    if found:
        return int(found.group(1))
    lavfi = re.search(r"libavfilter\s+(\d+)\.", version_text)
    return (7 if int(lavfi.group(1)) >= 10 else 6) if lavfi else 99


@functools.lru_cache(maxsize=None)
def ffmpeg_major():
    try:
        out = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    except OSError:
        return 99
    return major_of(out)


class SpecError(Exception):
    pass


class RenderError(Exception):
    pass


# ---------------------------------------------------------------- reading and checking the movie file
def _keys(d, kind, where):
    if not isinstance(d, dict):
        raise SpecError(f"{where}: must be an object")
    bad = sorted(set(d) - KEYS[kind])
    if bad:
        raise SpecError(f"{where}: unknown key {', '.join(bad)} (allowed: {', '.join(sorted(KEYS[kind]))})")


def _num(d, key, where, default=None, low=None):
    v = d.get(key, default)
    if v is None:
        raise SpecError(f"{where}: '{key}' is required")
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise SpecError(f"{where}: '{key}' must be a number")
    if low is not None and v < low:
        raise SpecError(f"{where}: '{key}' must be at least {low}")
    return float(v)


def _pick(value, allowed, where, what):
    if value not in allowed:
        raise SpecError(f"{where}: unknown {what} '{value}' (use one of: {', '.join(allowed)})")


def _file(base, name, where):
    if not isinstance(name, str) or not name:
        raise SpecError(f"{where}: file name is missing")
    p = Path(name)
    p = p if p.is_absolute() else base / p
    if not p.is_file():
        raise SpecError(f"{where}: file not found: {p}")
    return str(p.resolve())


def _colour(value, where):
    s = str(value).lstrip("#")
    if not re.fullmatch(r"[0-9A-Fa-f]{6}", s):
        raise SpecError(f"{where}: colour must be 6 hex digits, got '{value}'")
    return s


def load_movie(path):
    """Read and validate a movie file. File names are resolved against its folder."""
    path = Path(path)
    try:
        movie = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as e:
        raise SpecError(f"cannot read {path}: {e}")
    base = path.resolve().parent
    _keys(movie, "movie", "movie")
    for key, default in (("width", 1920), ("height", 1080), ("fps", 30)):
        movie[key] = int(_num(movie, key, "movie", default, 1))
    if movie["width"] % 2 or movie["height"] % 2:
        raise SpecError("movie: width and height must be even numbers")
    for key in ("font", "audio"):
        if movie.get(key):
            movie[key] = _file(base, movie[key], f"movie {key}")
    scenes = movie.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        raise SpecError("movie: 'scenes' must be a list with at least one scene")
    seen = set()
    for n, s in enumerate(scenes, 1):
        _keys(s, "scene", f"scene {n}")
        sid = str(s.get("id", n))
        if not re.fullmatch(r"[\w\-]{1,40}", sid):
            raise SpecError(f"scene {n}: id '{sid}' may use letters, digits, - and _ only")
        if sid.lower() in seen:
            raise SpecError(f"scene {n}: id '{sid}' is used twice")
        seen.add(sid.lower())
        s["id"], w = sid, f"scene '{sid}'"
        s["duration"] = _num(s, "duration", w, low=0.1)
        _check_background(s, base, w)
        for i, layer in enumerate(s.setdefault("layers", []), 1):
            _check_layer(layer, base, f"{w} layer {i}")
        for i, t in enumerate(s.setdefault("text", []), 1):
            _check_text(t, f"{w} text {i}", s["duration"])
        _check_transition(s, w)
    return movie


def _check_background(s, base, where):
    bg = s.get("background")
    if bg is None:
        raise SpecError(f"{where}: 'background' is required")
    _keys(bg, "background", f"{where} background")
    if ("image" in bg) == ("video" in bg):
        raise SpecError(f"{where} background: give exactly one of 'image' or 'video'")
    kind = "image" if "image" in bg else "video"
    bg[kind] = _file(base, bg[kind], f"{where} background")
    bg.setdefault("motion", "none")
    _pick(bg["motion"], MOTIONS, where, "motion")
    if kind == "video" and bg["motion"] != "none":
        raise SpecError(f"{where}: a video background has its own movement; remove 'motion'")
    bg["zoom"] = _num(bg, "zoom", where, 0.08, 0.0)
    bg["start"] = _num(bg, "start", where, 0.0, 0.0)


def _check_layer(k, base, where):
    _keys(k, "layer", where)
    k["image"] = _file(base, k.get("image"), where)
    for key in ("x", "y"):
        _num(k, key, where)
    _num(k, "width", where, low=2)
    _num(k, "enter", where, 0.0, 0.0)
    if "exit" in k and _num(k, "exit", where) <= k.get("enter", 0):
        raise SpecError(f"{where}: 'exit' must be later than 'enter'")
    _num(k, "fade", where, 0.3, 0.0)
    _num(k, "rotate", where, 0.0)
    _pick(k.get("pivot", "center"), ("center", "top"), where, "pivot")
    if "move" in k:
        _keys(k["move"], "move", f"{where} move")
        _keys(k["move"].get("from", {}), "from", f"{where} move from")
        for key in k["move"].get("from", {}):
            _num(k["move"]["from"], key, f"{where} move from")
        _num(k["move"], "duration", where, 1.0, 0.05)
        _pick(k["move"].get("ease", "easeOut"), EASES, where, "ease")
    if "leave" in k:
        if "exit" not in k:
            raise SpecError(f"{where}: 'leave' needs 'exit' (the time the layer is gone)")
        _keys(k["leave"], "leave", f"{where} leave")
        for key in ("x", "y"):
            _num(k["leave"], key, f"{where} leave")
        _num(k["leave"], "duration", where, 0.8, 0.05)
        _pick(k["leave"].get("ease", "easeIn"), EASES, where, "ease")
    for idle in k.setdefault("idle", []):
        _keys(idle, "idle", f"{where} idle")
        _pick(idle.get("type"), IDLES, where, "idle type")
        for key in ("amplitude", "frequency", "damping", "direction", "start"):
            if key in idle:
                _num(idle, key, f"{where} idle")
    if "parallax" in k:
        _keys(k["parallax"], "parallax", f"{where} parallax")
        for key in ("dx", "dy"):
            _num(k["parallax"], key, where, 0.0)
        _pick(k["parallax"].get("ease", "linear"), EASES, where, "ease")


def _check_text(t, where, duration):
    _keys(t, "text", where)
    if not isinstance(t.get("text"), str) or not t["text"]:
        raise SpecError(f"{where}: 'text' is required")
    _num(t, "y", where)
    _num(t, "size", where, 56, 4)
    _num(t, "start", where, 0.0, 0.0)
    if _num(t, "end", where, duration) <= t.get("start", 0):
        raise SpecError(f"{where}: 'end' must be later than 'start'")
    if "typewriter" in t:
        _num(t, "typewriter", where, low=0.1)
        if "x" not in t:
            raise SpecError(f"{where}: 'typewriter' needs 'x', otherwise centred text would shift while typing")
    if "x" in t:
        _num(t, "x", where)
    for key in ("color", "outline_color", "box"):
        if key in t:
            t[key] = _colour(t[key], where)
    _num(t, "box_opacity", where, 0.75, 0.0)


def _check_transition(s, where):
    tr = s.get("transition", "cut")
    if isinstance(tr, str):
        tr = {"type": tr}
    _keys(tr, "transition", f"{where} transition")
    _pick(tr.get("type"), ("cut", "auto") + BUILTIN + tuple(CUSTOM), where, "transition")
    if "duration" in tr:
        _num(tr, "duration", where, low=0.05)
    s["transition"] = tr


# ---------------------------------------------------------------- timeline
def frames(seconds, fps):
    return max(1, int(round(seconds * fps)))


def plan_transitions(scenes, fps):
    """Transition after each scene as (type, frames). The last scene never has one."""
    out, used, previous = [], {}, None
    for i, s in enumerate(scenes):
        tr = s["transition"]
        kind = tr["type"]
        if i == len(scenes) - 1 or kind == "cut":
            out.append(("cut", 0))
            continue
        seconds = tr.get("duration")
        if kind == "auto":
            score = max(len(s["layers"]), len(scenes[i + 1]["layers"]))
            level = "soft" if score >= 3 else "medium" if score == 2 else "lively"
            choices, default = AUTO[level]
            n = used.get(level, 0)
            if choices[n % len(choices)] == previous:
                n += 1
            kind, used[level] = choices[n % len(choices)], n + 1
            seconds = seconds or default
        previous = kind
        limit = min(frames(s["duration"], fps), frames(scenes[i + 1]["duration"], fps)) // 2
        out.append((kind, max(1, min(frames(seconds or 0.6, fps), limit))))
    return out


# ---------------------------------------------------------------- expressions
def ease(kind, p):
    """An ffmpeg expression that maps progress p (0 to 1) through an easing curve."""
    if kind == "linear":
        return p
    if kind == "easeIn":
        return f"pow({p},3)"
    if kind == "gravity":
        return f"pow({p},2)"
    if kind == "easeInOut":
        return f"({p}*{p}*(3-2*{p}))"
    if kind == "backOut":
        return f"(1+2.70158*pow({p}-1,3)+1.70158*pow({p}-1,2))"
    if kind == "elastic":
        return f"if(lte({p},0),0,if(gte({p},1),1,pow(2,-10*{p})*sin(({p}*10-0.75)*2*PI/3)+1))"
    if kind == "bounceOut":
        n, d = 7.5625, 2.75
        return (f"if(lt({p},{1/d}),{n}*{p}*{p},if(lt({p},{2/d}),{n}*({p}-{1.5/d})*({p}-{1.5/d})+0.75,"
                f"if(lt({p},{2.5/d}),{n}*({p}-{2.25/d})*({p}-{2.25/d})+0.9375,"
                f"{n}*({p}-{2.625/d})*({p}-{2.625/d})+0.984375)))")
    return f"(1-pow(1-{p},3))"  # easeOut


def idle_motion(idle, t0, sf):
    """Continuous movement from time t0: (dx, dy, dscale_x, dscale_y, dangle) expressions."""
    kind = idle["type"]
    amp = float(idle.get("amplitude", 6))
    f = float(idle.get("frequency", 0.5))
    k = f"(t-{t0:.4f})"
    on = f"gte(t,{t0:.4f})"
    w = f"clip({k}/0.6,0,1)"          # fade the movement in over 0.6 s so it does not start with a jerk
    s = f"sin(2*PI*{f}*{k})"
    c = f"cos(2*PI*{f}*{k})"
    a = amp * sf
    dx = dy = dsx = dsy = da = "0"
    if kind == "bob":
        dy = f"{a}*{s}*{w}"
    elif kind == "float":
        dx = f"{a}*{s}*{w}"
        dy = f"{a * 0.7}*sin(2*PI*{f * 0.73}*{k}+1.3)*{w}"
    elif kind == "breathe":
        dsx = dsy = f"{amp / 100}*{s}*{w}"
    elif kind == "sway":
        da = f"{amp}*{s}*{w}"
    elif kind == "shake":
        dx = f"{a}*{s}*exp(-3*{k})*{w}"
        dy = f"{a * 0.6}*cos(2*PI*{f * 1.3}*{k})*exp(-3*{k})*{w}"
    elif kind == "orbit":
        dx = f"{a}*{c}*{w}"
        dy = f"{a}*{s}*{w}"
    elif kind == "spin":
        da = f"360*{f}*max(0,{k})"
    elif kind == "bounce":
        dy = f"-{a}*abs({s})*{w}"
    elif kind == "walk":
        dy = f"-{a}*abs({s})*{w}"
        da = f"{amp * 0.35}*{s}*{w}"
    elif kind == "spring":
        wave = f"{a}*exp(-{float(idle.get('damping', 1.5))}*{k})*{c}*{on}"
        dx, dy = (wave, "0") if idle.get("axis") == "x" else ("0", wave)
    elif kind == "pendulum":
        da = f"{amp}*exp(-{float(idle.get('damping', 0.35))}*{k})*{c}*{on}"
    elif kind == "drift":
        dx = f"{a}*(sin(2*PI*{f}*{k})+0.6*sin(2*PI*{f * 2.3}*{k}+1)+0.4*sin(2*PI*{f * 3.7}*{k}+2))*{w}"
        dy = f"{a}*(sin(2*PI*{f * 1.7}*{k}+0.5)+0.6*sin(2*PI*{f * 3.1}*{k}+2)+0.4*sin(2*PI*{f * 4.3}*{k}+1))*{w}"
    elif kind == "push":
        dx = f"{float(idle.get('direction', 1)) * a}*(1-exp(-6*max(0,{k})))"
    elif kind == "stretch":
        dsy = f"{amp / 100}*{s}*{w}"
        dsx = f"-{amp / 200}*{s}*{w}"
    elif kind == "pulse":
        dsx = dsy = f"{amp / 100}*pow(max(0,{s}),3)*{w}"
    return dx, dy, dsx, dsy, da


def camera(motion, amount, total):
    """(zoom, x position, y position) expressions for the perspective filter."""
    p = f"(on/{max(1, total - 1)})"
    if motion == "zoom_in":
        return f"(1+{amount}*{p})", "0.5", "0.5"
    if motion == "zoom_out":
        return f"(1+{amount}-{amount}*{p})", "0.5", "0.5"
    z = f"{1 + amount}"
    go, back = f"(0.2+0.6*{p})", f"(0.8-0.6*{p})"
    return {"pan_right": (z, go, "0.5"), "pan_left": (z, back, "0.5"),
            "pan_down": (z, "0.5", go), "pan_up": (z, "0.5", back)}[motion]


# ---------------------------------------------------------------- ffmpeg
def run(cmd, cwd=None):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", creationflags=LOW_PRIORITY)


def probe_size(path):
    c = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
             "-of", "csv=p=0", str(path)])
    try:
        w, h = c.stdout.strip().split("\n")[0].split(",")[:2]
        return int(w), int(h)
    except ValueError:
        raise SpecError(f"not a readable picture or video: {path}")


def check_picture(path):
    """Decode one frame first: with -loop 1, ffmpeg retries an undecodable picture for ever."""
    c = run(["ffmpeg", "-v", "error", "-xerror", "-i", str(path), "-frames:v", "1", "-f", "null", "-"])
    if c.returncode != 0 or c.stderr.strip():
        raise SpecError(f"cannot decode: {path}")


@functools.lru_cache(maxsize=None)
def _digest(path, size, mtime_ns):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def signature(path):
    """Path, size and a hash of the content: a file edited in place keeps its size and time stamp
    more often than you would think (copy tools, restores, same-size edits)."""
    st = Path(path).stat()
    return f"{path}|{st.st_size}|{_digest(str(path), st.st_size, st.st_mtime_ns)}"


def sha(data):
    return hashlib.sha1(data.encode("utf-8")).hexdigest()[:12]


class Compiler:
    def __init__(self, movie, out, final=False, threads=2, hardware=False):
        self.movie, self.final, self.fps = movie, final, movie["fps"]
        self.out = Path(out).resolve()
        for sub in ("clips", "runs", "text", "fonts", "graphs"):
            (self.out / sub).mkdir(parents=True, exist_ok=True)
        if final:
            self.width, self.height = movie["width"], movie["height"]
        else:
            self.height = min(PREVIEW_HEIGHT, movie["height"])
            self.width = int(round(movie["width"] * self.height / movie["height"] / 2)) * 2
        self.sf = self.width / movie["width"]
        self.threads = str(threads)
        self.codec = self._codec(hardware)
        self.font = self._font()

    def _codec(self, hardware):
        common = ["-pix_fmt", "yuv420p", "-r", str(self.fps), "-g", str(self.fps * 2)]
        if not self.final:
            return ["-c:v", "libx264", "-preset", "ultrafast", "-crf", "28", "-threads", self.threads] + common
        if hardware:
            for name, extra in (("h264_nvenc", ["-preset", "p5", "-rc", "vbr", "-cq", "19", "-b:v", "0"]),
                                ("h264_qsv", ["-preset", "slower", "-global_quality", "20"])):
                args = ["-c:v", name] + extra + common
                test = run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=640x360:r=30:d=1"]
                           + args + ["-f", "null", "-"])
                if test.returncode == 0:
                    print(f"encoder: {name}")
                    return args
            print("encoder: no working hardware encoder, using libx264")
        return ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-threads", self.threads] + common

    def _font(self):
        """Copy the font into the build folder so the filtergraph only holds a plain relative name."""
        source = self.movie.get("font") or next((f for f in FONT_CANDIDATES if Path(f).is_file()), None)
        if not source:
            if any(s["text"] for s in self.movie["scenes"]):
                raise SpecError('no font found for on-screen text; add "font": "path/to/font.ttf" to the movie file')
            return None
        name = f"fonts/{sha(signature(source))}{Path(source).suffix.lower()}"
        if not (self.out / name).exists():
            shutil.copyfile(source, self.out / name)
        return name

    def _text_file(self, content):
        name = f"text/{sha(content)}.txt"
        (self.out / name).write_text(content, encoding="utf-8", newline="\n")
        return name

    def graph_args(self, graph):
        if len(graph) < LONG_GRAPH:
            return ["-filter_complex", graph]
        name = f"graphs/{sha(graph)}.txt"
        (self.out / name).write_text(graph, encoding="utf-8")
        # "-/filter_complex <file>" needs ffmpeg 7; older ffmpeg (Ubuntu 24.04 has 6.1) reads the file with -filter_complex_script
        return ["-/filter_complex" if ffmpeg_major() >= 7 else "-filter_complex_script", name]

    # ------------------------------------------------------------ one scene
    def scene_job(self, s, head, tail):
        """Everything needed to render one clip. head/tail are extra frames that a transition overlaps."""
        fps, W, H, sf = self.fps, self.width, self.height, self.sf
        total = head + frames(s["duration"], fps) + tail
        length = total / fps
        lead = head / fps                     # scene time 0 is this far into the clip
        bg = s["background"]
        cover = f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},setsar=1"
        sources = []
        if "video" in bg:
            inputs = ["-ss", f"{bg['start']}", "-i", bg["video"]]
            sources.append(bg["video"])
            hold = f"tpad=start_mode=clone:start_duration={lead:.4f}," if head else ""
            graph = [f"[0:v]fps={fps},{cover},{hold}tpad=stop_mode=clone:stop_duration={length + 2:.4f},format=yuv420p[b0]"]
        else:
            check_picture(bg["image"])
            inputs = ["-loop", "1", "-framerate", str(fps), "-t", f"{length + 1:.4f}", "-i", bg["image"]]
            sources.append(bg["image"])
            if bg["motion"] == "none":
                graph = [f"[0:v]{cover},format=yuv420p[b0]"]
            else:
                # perspective with cubic sampling moves in sub-pixel steps; zoompan jumps by whole pixels
                z, px, py = camera(bg["motion"], bg["zoom"], total)
                left, top = f"((W-W/{z})*{px})", f"((H-H/{z})*{py})"
                right, bottom = f"({left}+W/{z})", f"({top}+H/{z})"
                graph = [f"[0:v]{cover},format=gbrp,perspective=x0='{left}':y0='{top}':x1='{right}':y1='{top}':"
                         f"x2='{left}':y2='{bottom}':x3='{right}':y3='{bottom}':"
                         f"interpolation=cubic:sense=source:eval=frame,format=yuv420p[b0]"]
        last = "b0"
        for i, k in enumerate(s["layers"], 1):
            check_picture(k["image"])
            inputs += ["-loop", "1", "-framerate", str(fps), "-t", f"{length + 1:.4f}", "-i", k["image"]]
            sources.append(k["image"])
            chain, x, y = self._layer(k, i, lead, s["duration"])
            graph.append(chain)
            graph.append(f"[{last}][l{i}]overlay=x='{x}':y='{y}':eval=frame:format=auto[b{i}]")
            last = f"b{i}"
        for j, t in enumerate(s["text"]):
            last = self._text(graph, last, t, j, lead, s["duration"])
        if not self.final and self.font:
            stamp = self._text_file(s["id"])
            graph.append(f"[{last}]drawtext=fontfile='{self.font}':textfile='{stamp}':expansion=none:fontsize=20:"
                         f"fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=5:x=10:y=10[stamp]")
            last = "stamp"
        graph.append(f"[{last}]format=yuv420p[v]")
        graph = ";".join(graph)
        key = sha(json.dumps([VERSION, [signature(p) for p in sources], inputs, graph, self.codec, total,
                              self.font]))
        return {"target": self.out / "clips" / f"{s['id']}_{key}.mp4", "inputs": inputs, "graph": graph,
                "frames": total, "scene": s["id"]}

    def _layer(self, k, i, lead, duration):
        sf = self.sf
        iw, ih = probe_size(k["image"])
        width = float(k["width"])
        height = width * ih / iw
        top = k.get("pivot") == "top"
        enter = float(k.get("enter", 0))
        fade = float(k.get("fade", 0.3))
        move, leave = k.get("move"), k.get("leave")
        rest = {"x": k["x"], "y": k["y"], "scale": 1.0, "rotate": float(k.get("rotate", 0))}
        start = dict(rest, **(move or {}).get("from", {}))

        def anchor(d):
            sc = d.get("scale", 1.0)
            cy = d["y"] if top else d["y"] + height * sc / 2
            return (d["x"] + width * sc / 2) * sf, cy * sf

        (x0, y0), (x1, y1) = anchor(start), anchor(rest)
        hs = float((move or {}).get("duration", 1.0))
        e = ease((move or {}).get("ease", "easeOut"), f"clip((t-{enter + lead:.4f})/{hs},0,1)") if move else "1"
        ex = ey = es = ea = "0"
        if leave:
            out_s = float(leave.get("duration", 0.8))
            q = ease(leave.get("ease", "easeIn"), f"clip((t-{k['exit'] - out_s + lead:.4f})/{out_s},0,1)")
            end = dict(rest, **{key: v for key, v in leave.items() if key in ("x", "y", "scale", "rotate")})
            lx, ly = anchor(end)
            ex, ey = f"({lx - x1})*{q}", f"({ly - y1})*{q}"
            es = f"({end['scale'] - 1.0})*{q}"
            ea = f"({end['rotate'] - rest['rotate']})*{q}"
        dx, dy, dsx, dsy, da = ["0"], ["0"], ["0"], ["0"], ["0"]
        for idle in k["idle"]:
            t0 = lead + float(idle.get("start", enter + (hs if move else 0)))
            for bucket, value in zip((dx, dy, dsx, dsy, da), idle_motion(idle, t0, sf)):
                bucket.append(value)
        base = f"({start['scale']}+({1.0 - start['scale']})*{e}+{es}"
        scale_x, scale_y = f"{base}+{'+'.join(dsx)})", f"{base}+{'+'.join(dsy)})"
        angle = f"({start['rotate']}+({rest['rotate'] - start['rotate']})*{e}+{ea}+{'+'.join(da)})"

        chain = f"[{i}:v]format=rgba"
        # fade comes before scale: with scale eval=frame the size changes, which the fade filter rejects
        if enter > 0:
            chain += f",fade=t=in:st={enter + lead:.4f}:d={max(fade, 1 / self.fps):.4f}:alpha=1"
        if "exit" in k:
            d = max(fade, 1 / self.fps)
            chain += f",fade=t=out:st={max(enter, k['exit'] - d) + lead:.4f}:d={d:.4f}:alpha=1"
        bw, bh = width * sf, height * sf
        if top:   # double the canvas so that its centre is the top edge of the picture
            chain += ",pad=w=2*iw:h=2*ih:x=iw/2:y=ih:color=black@0.0"
            bw, bh = 2 * bw, 2 * bh
        if top or start["rotate"] or rest["rotate"] or leave or any(v != "0" for v in da):
            chain += (f",rotate=a='{angle}*PI/180':ow='ceil(hypot(iw,ih)/2)*2':"
                      f"oh='ceil(hypot(iw,ih)/2)*2':c=none")
            bw = bh = math.hypot(bw, bh)
        chain += f",scale=w='max(2,trunc({bw}*{scale_x}/2)*2)':h='max(2,trunc({bh}*{scale_y}/2)*2)':eval=frame[l{i}]"
        par = k.get("parallax") or {}
        pe = ease(par.get("ease", "linear"), f"clip((t-{lead:.4f})/{duration},0,1)")
        x = f"{x0}+({x1 - x0})*{e}+{ex}+{'+'.join(dx)}+({float(par.get('dx', 0)) * sf})*{pe}-w/2"
        y = f"{y0}+({y1 - y0})*{e}+{ey}+{'+'.join(dy)}+({float(par.get('dy', 0)) * sf})*{pe}-h/2"
        return chain, x, y

    def _text(self, graph, last, t, j, lead, duration):
        sf, content = self.sf, t["text"]
        start = float(t.get("start", 0))
        end = float(t.get("end", duration))
        size = max(4, int(t.get("size", 56) * sf))
        x = f"{t['x'] * sf:.2f}" if "x" in t else "(w-text_w)/2"
        box = ""
        if "box" in t:
            box = f":box=1:boxcolor=0x{t['box']}@{t.get('box_opacity', 0.75)}:boxborderw={max(4, int(16 * sf))}"
        fade = 0.3
        alpha = []
        if start > 0:
            alpha.append(f"min(1,max(0,(t-{start + lead:.4f})/{fade}))")
        if "end" in t:
            alpha.append(f"min(1,max(0,({end + lead:.4f}-t)/{fade}))")
        alpha = "*".join(alpha) or "1"

        def draw(source, target, words, extra):
            graph.append(f"[{source}]drawtext=fontfile='{self.font}':textfile='{self._text_file(words)}':expansion=none:"
                         f"fontsize={size}:fontcolor=0x{t.get('color', 'FFFFFF')}:borderw={max(1, int(4 * sf))}:"
                         f"bordercolor=0x{t.get('outline_color', '101010')}:x={x}:y={int(t['y'] * sf)}{box}:"
                         f"alpha='{alpha}'{extra}[{target}]")
            return target

        if "typewriter" not in t:
            visible = f":enable='between(t,{start + lead:.4f},{end + lead:.4f})'" if "end" in t or start else ""
            return draw(last, f"t{j}", content, visible)
        typing = float(t["typewriter"])
        steps = max(2, int(round(typing * 12)))          # 12 typing steps per second
        for n in range(steps):
            letters = max(1, -(-len(content) * (n + 1) // steps))
            a = start + typing * n / steps + lead
            b = f"lt(t,{start + typing * (n + 1) / steps + lead:.4f})" if n < steps - 1 else f"lte(t,{end + lead:.4f})"
            last = draw(last, f"t{j}_{n}", content[:letters], f":enable='gte(t,{a:.4f})*{b}'")
        return last

    def render(self, job):
        """Render a clip unless it is cached. Returns (path, seconds spent, was cached)."""
        target = job["target"]
        if target.exists():
            return target, 0.0, True
        cmd = (["ffmpeg", "-y", "-loglevel", "error", "-threads", self.threads, "-filter_complex_threads", self.threads]
               + job["inputs"] + self.graph_args(job["graph"])
               + ["-map", "[v]", "-an", "-frames:v", str(job["frames"])] + self.codec)
        started = time.time()
        self._produce(cmd, target, f"scene '{job['scene']}'")
        return target, time.time() - started, False

    def _produce(self, cmd, target, what):
        """Write to a temporary name first, so an interrupted run never leaves a broken file in the cache."""
        part = target.with_name(target.stem + ".part.mp4")
        c = run(cmd + [str(part)], cwd=str(self.out))
        if c.returncode != 0 or not part.exists():
            part.unlink(missing_ok=True)
            raise RenderError(f"ffmpeg failed on {what}:\n{c.stderr[-900:]}")
        os.replace(part, target)

    # ------------------------------------------------------------ joining
    def join(self, clips, lengths, transitions):
        """Join clips. Cuts are stream copies; transitions are xfade, in stages for long runs."""
        groups, begin = [], 0
        for i in range(len(clips)):
            if i == len(clips) - 1 or transitions[i][1] == 0:
                groups.append((begin, i + 1))
                begin = i + 1
        parts = [self._fade_run(clips[a:b], lengths[a:b], transitions[a:b - 1])[0] for a, b in groups]
        if len(parts) == 1:
            return parts[0]
        listing = self.out / "concat.txt"
        listing.write_text("".join("file '" + p.as_posix().replace("'", "'\\''") + "'\n" for p in parts),
                           encoding="utf-8")
        target = self.out / "runs" / f"cut_{sha('|'.join(p.name for p in parts))}.mp4"
        if not target.exists():
            self._produce(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
                           "-c", "copy"], target, "the final join")
        return target

    def _fade_run(self, clips, lengths, transitions):
        """One run of clips linked by transitions. Returns (path, frame count)."""
        total = sum(lengths) - sum(d for _, d in transitions)
        if len(clips) == 1:
            return clips[0], total
        if len(clips) > MAX_RUN:
            parts, sizes, between = [], [], []
            for a in range(0, len(clips), MAX_RUN):
                b = min(a + MAX_RUN, len(clips))
                path, size = self._fade_run(clips[a:b], lengths[a:b], transitions[a:b - 1])
                parts.append(path)
                sizes.append(size)
                if b < len(clips):
                    between.append(transitions[b - 1])
            return self._fade_run(parts, sizes, between)
        key = sha(json.dumps([VERSION, [c.name for c in clips], lengths, transitions, self.codec]))
        target = self.out / "runs" / f"fade_{key}.mp4"
        if target.exists():
            return target, total
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-threads", self.threads, "-filter_complex_threads", self.threads]
        for clip in clips:
            cmd += ["-i", str(clip)]
        graph, last, size = [], "[0:v]", lengths[0]
        for i, (kind, d) in enumerate(transitions, 1):
            what = f"transition=custom:expr='{CUSTOM[kind]}'" if kind in CUSTOM else f"transition={kind}"
            graph.append(f"{last}[{i}:v]xfade={what}:duration={d / self.fps}:offset={(size - d) / self.fps}[v{i}]")
            last, size = f"[v{i}]", size - d + lengths[i]
        cmd += self.graph_args(";".join(graph)) + ["-map", last, "-frames:v", str(total)] + self.codec
        self._produce(cmd, target, "a transition")
        return target, total

    def add_audio(self, video, audio, offset, seconds, target):
        if audio:
            cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-ss", f"{offset:.4f}", "-i", str(audio),
                   "-map", "0:v", "-map", "1:a:0", "-c:v", "copy", "-af", "apad", "-c:a", "aac",
                   "-b:a", "192k" if self.final else "128k", "-t", f"{seconds:.4f}", "-movflags", "+faststart"]
        else:
            cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-c", "copy", "-movflags", "+faststart"]
        self._produce(cmd, target, "the output file")


# ---------------------------------------------------------------- command line
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("movie", help="movie JSON file")
    ap.add_argument("--out", help="build folder: cache and output (required unless --check)")
    ap.add_argument("--check", action="store_true", help="only validate the movie file")
    ap.add_argument("--plan", action="store_true", help="list which scenes are cached and which would render")
    ap.add_argument("--chapter", help="preview or render only the scenes of one chapter")
    ap.add_argument("--audio", help="sound track to lay under the picture (overrides the movie file)")
    ap.add_argument("--final", action="store_true", help="full resolution; needs --approve-final")
    ap.add_argument("--approve-final", action="store_true", help="explicit approval for a final render")
    ap.add_argument("--hw", action="store_true", help="final only: try NVENC, then Quick Sync, else libx264")
    ap.add_argument("--threads", type=int, default=2, help="ffmpeg threads (default 2, the computer stays usable)")
    a = ap.parse_args(argv)
    try:
        if a.final and not a.approve_final:
            raise SpecError("--final does nothing on its own. A final render is slow: show the preview first, "
                            "and add --approve-final only after the owner of the video says yes.")
        if a.approve_final and not a.final:
            print("note: --approve-final without --final renders a preview")
        movie = load_movie(a.movie)
        scenes = movie["scenes"]
        if a.chapter:
            picked = [i for i, s in enumerate(scenes) if s.get("chapter") == a.chapter]
            if not picked:
                names = sorted({str(s.get("chapter")) for s in scenes if s.get("chapter")})
                raise SpecError(f"no chapter '{a.chapter}' (chapters: {', '.join(names) or 'none'})")
            if picked != list(range(picked[0], picked[-1] + 1)):
                raise SpecError(f"chapter '{a.chapter}' is split; its scenes must follow each other")
        else:
            picked = list(range(len(scenes)))
        fps = movie["fps"]
        for s in scenes:
            if len(s["layers"]) > 3:
                print(f"warning: scene '{s['id']}' has {len(s['layers'])} layers; more than 3 moving things is hard to follow")
        audio = a.audio or movie.get("audio")
        if audio and not Path(audio).is_file():
            raise SpecError(f"audio file not found: {audio}")
        offset = sum(frames(s["duration"], fps) for s in scenes[:picked[0]]) / fps
        selected = [scenes[i] for i in picked]
        seconds = sum(frames(s["duration"], fps) for s in selected) / fps
        if a.check:
            print(f"OK: {len(selected)} scenes, {seconds:.2f} s, {movie['width']}x{movie['height']} at {fps} fps")
            return 0
        if not a.out:
            raise SpecError("--out is required")
        if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
            raise SpecError("ffmpeg and ffprobe must be on PATH")

        comp = Compiler(movie, a.out, a.final, a.threads, a.hw)
        transitions = plan_transitions(selected, fps)
        # a transition is centred on the scene boundary, so scene start times never move
        heads = [0] + [d // 2 for _, d in transitions[:-1]]
        tails = [d - d // 2 for _, d in transitions]
        jobs = [comp.scene_job(s, h, t) for s, h, t in zip(selected, heads, tails)]
        print(f"{'final' if a.final else 'preview'} {comp.width}x{comp.height} at {fps} fps, "
              f"{len(jobs)} scene{'s' if len(jobs) > 1 else ''}, {seconds:.2f} s")
        if a.plan:
            for j in jobs:
                print(f"  {j['scene']}: {'cached' if j['target'].exists() else 'to render'} ({j['frames']} frames)")
            return 0
        clips, rendered = [], 0
        for s, j, (kind, d) in zip(selected, jobs, transitions):
            path, spent, cached = comp.render(j)
            clips.append(path)
            rendered += not cached
            after = f", then {kind} {d / fps:.2f} s" if d else ""
            print(f"  {s['id']}: {'cached' if cached else f'rendered in {spent:.1f} s'}{after}")
        video = comp.join(clips, [j["frames"] for j in jobs], transitions)
        name = "final" if a.final else "preview"
        if a.chapter:
            name += "_" + re.sub(r"[^\w\-]+", "_", a.chapter)
        target = comp.out / f"{name}.mp4"
        comp.add_audio(video, audio, offset, seconds, target)
        print(f"rendered {rendered} of {len(jobs)} scenes; wrote {target}")
        return 0
    except SpecError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except RenderError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
