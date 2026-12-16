#!/usr/bin/env python3
"""Mix narration, music and sound effects to one loudness, with the music ducked under speech.

  python mix.py --voice voice.wav --music a.mp3 b.mp3 --out mix.m4a

What it does, in order:
  1. measures the voice and every music and effect file, and sets their levels
     relative to the voice (music 18 dB below, effects 15 dB below);
  2. finds where someone is speaking (silence detection);
  3. lowers the music by a fixed 8 dB around speech, starting 0.2 s before it
     and coming back over 0.8 s;
  4. normalises the whole mix in two passes to -16 LUFS with a peak limiter;
  5. measures the result, including how deep the ducking really is, and writes
     a report.

Only audio is written (.wav or .m4a). Needs ffmpeg and ffprobe; no Python packages.

Exit codes: 0 all measurements on target, 1 off target or ffmpeg failed, 2 bad input.
"""
import argparse
import array
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile

SR = 48000
ATTACK, RELEASE = 0.2, 0.8      # seconds: duck before speech starts, come back after it ends
SILENCE_BELOW = 20.0            # dB under the voice's mean level that counts as silence
MIN_SILENCE = 0.35              # shorter pauses count as speech
PEAK_MAX = -1.0                 # dBTP allowed in the result
NORM_PEAK = -2.0                # what loudnorm aims for, leaving room for the AAC encoder
MIN_GAP, PER_MINUTE = 15.0, 6   # effects: same one at least 15 s apart, at most 6 in any 60 s
AAC = ["-c:a", "aac", "-b:a", "320k", "-aac_pns", "0", "-aac_tns", "0"]   # see README, "Lessons"
VOICE_CLEAN = ",highpass=f=80,acompressor=threshold=-18dB:ratio=2.5:attack=12:release=160:makeup=2"
FORMAT = "aresample=%d,aformat=sample_fmts=fltp:channel_layouts=stereo" % SR


class MixError(Exception):
    def __init__(self, message, code=2):
        Exception.__init__(self, message)
        self.code = code


def run(cmd, binary=False):
    if binary:
        return subprocess.run(cmd, capture_output=True)
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


# ------------------------------------------------------------ measuring
def duration(path):
    r = run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=index:format=duration",
             "-of", "json", path])
    try:
        data = json.loads(r.stdout)
        if not data["streams"]:
            raise ValueError
        return float(data["format"]["duration"])
    except (ValueError, KeyError):
        raise MixError("no audio found in %s" % path)


def mean_volume(path):
    r = run(["ffmpeg", "-hide_banner", "-i", path, "-vn", "-af", "volumedetect", "-f", "null", "-"])
    m = re.search(r"mean_volume:\s*(-?[\d.]+) dB", r.stderr)
    if not m or float(m.group(1)) <= -90:
        raise MixError("the file is silent or cannot be read: %s" % path)
    return float(m.group(1))


def speech_intervals(path, mean_db, length):
    """Where someone speaks: everything that silencedetect does not call silent."""
    r = run(["ffmpeg", "-hide_banner", "-i", path, "-vn", "-af",
             "silencedetect=noise=%.1fdB:d=%s" % (mean_db - SILENCE_BELOW, MIN_SILENCE), "-f", "null", "-"])
    starts = [float(x) for x in re.findall(r"silence_start:\s*(-?[\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end:\s*(-?[\d.]+)", r.stderr)]
    ends += [length] * (len(starts) - len(ends))
    out, p = [], 0.0
    for a, b in zip(starts, ends):
        if a - p > 1e-3:
            out.append((p, a))
        p = max(p, b)
    if length - p > 1e-3:
        out.append((p, length))
    return out


def merge_intervals(intervals, attack=ATTACK, release=RELEASE):
    """Join intervals whose ramps would overlap, so the music does not pump in short gaps."""
    out = []
    for a, b in sorted(intervals):
        if out and a - attack < out[-1][1] + release:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return [(a, b) for a, b in out]


def duck_expression(intervals, db, attack=ATTACK, release=RELEASE):
    """ffmpeg volume expression: 1 outside speech, -db inside, linear ramps between."""
    if db <= 0:
        return None
    floor = 10 ** (-db / 20.0)
    terms = []
    for a, b in merge_intervals(intervals, attack, release):
        x0, x1 = a - attack, b + release
        terms.append("between(t,%.4f,%.4f)*min(1,min((t-%.4f)/%.4f,(%.4f-t)/%.4f))"
                     % (x0, x1, x0, attack, x1, release))
    if not terms:
        return None
    while len(terms) > 1:        # a balanced sum: ffmpeg limits how deeply an expression may nest
        terms = ["(%s)" % "+".join(terms[i:i + 2]) for i in range(0, len(terms), 2)]
    return "1-%.6f*(%s)" % (1 - floor, terms[0])


def loudness(path):
    """Integrated loudness (LUFS) and true peak (dBTP) with ffmpeg's ebur128."""
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"])
    summary = r.stderr[r.stderr.rfind("Summary:"):]
    i = re.search(r"I:\s*(-?[\d.]+|-inf) LUFS", summary)
    tp = re.search(r"True peak:\s*Peak:\s*(-?[\d.]+|-inf) dBFS", summary)
    if r.returncode or not i or not tp:
        raise MixError("cannot measure the loudness of %s" % path)
    return float(i.group(1)), float(tp.group(1))


# ------------------------------------------------------------ planning
def music_plan(lengths, total, fade=5.0, end_fade=3.0):
    """Each track gets an equal share of the time and repeats inside it.

    Every repeat (or cut) ends with a fade-out; there is no fade-in. Returns a list
    of {"track", "start", "length", "fade"}."""
    share = total / len(lengths)
    pieces = []
    for i, length in enumerate(lengths):
        if length <= 0.05:
            raise MixError("a music track is too short")
        t, end = i * share, (i + 1) * share
        while t < end - 0.05:
            d = min(length, end - t)
            pieces.append({"track": i, "start": t, "length": d, "fade": min(fade, d)})
            t += d
    if pieces:
        pieces[-1]["fade"] = min(end_fade, pieces[-1]["length"])
    return pieces


def read_cue(path):
    """[{"t": 12.0, "file": "bell.wav", "db": -17, "name": "bell"}]; relative files sit next to the cue."""
    try:
        with open(path, encoding="utf-8-sig") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        raise MixError("cannot read the effect cue %s: %s" % (path, e))
    if not isinstance(data, list):
        raise MixError("the effect cue must be a JSON list")
    out = []
    for i, e in enumerate(data, 1):
        try:
            t = float(e["t"])
            db = float(e["db"]) if "db" in e else None
            name = str(e.get("name") or os.path.splitext(os.path.basename(e["file"]))[0])
            file = os.path.join(os.path.dirname(os.path.abspath(path)), e["file"])
            if t < 0:
                raise ValueError
        except (KeyError, TypeError, ValueError, AttributeError):
            raise MixError('effect %d needs "t" (seconds, 0 or more) and "file"' % i)
        out.append({"t": t, "db": db, "name": name, "file": file})
    return sorted(out, key=lambda x: x["t"])


def crowded(cue, min_gap=MIN_GAP, per_minute=PER_MINUTE):
    """(repeats that come too soon, largest number of effects in any 60 s)."""
    last, soon = {}, []
    for e in cue:
        if e["name"] in last and e["t"] - last[e["name"]] < min_gap:
            soon.append((e["name"], e["t"]))
        last[e["name"]] = e["t"]
    times = [e["t"] for e in cue]
    busiest = max([sum(1 for u in times if t <= u < t + 60.0) for t in times] or [0])
    return soon, busiest


# ------------------------------------------------------------ filter graph
def music_graph(pieces, gains, first_input):
    """The repeats follow each other without overlap, so they are concatenated.
    (Delaying and mixing them would get much slower as the video gets longer.)"""
    chains, labels = [], []
    for i, p in enumerate(pieces):
        nxt = pieces[i + 1]["start"] if i + 1 < len(pieces) else p["start"] + p["length"]
        slot = nxt - p["start"]
        chains.append("[%d:a]%s,atrim=0:%.4f,asetpts=PTS-STARTPTS,volume=%.2fdB,afade=t=out:st=%.4f:d=%.4f,"
                      "apad=whole_dur=%.4f,atrim=0:%.4f[m%d]"
                      % (first_input + i, FORMAT, p["length"], gains[p["track"]], p["length"] - p["fade"],
                         p["fade"], slot, slot, i))
        labels.append("[m%d]" % i)
    return chains, "".join(labels) + "concat=n=%d:v=0:a=1," % len(pieces)


def graph_args(graph, folder):
    """Long graphs go into a file: command lines have a length limit."""
    if len(graph) <= 8000:
        return ["-filter_complex", graph]
    path = os.path.join(folder, "graph.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(graph)
    return ["-/filter_complex", path]          # needs ffmpeg 7 or newer


def ffmpeg(args, what):
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-y"] + args)
    if r.returncode:
        raise MixError("ffmpeg failed while %s:\n%s" % (what, r.stderr[-800:]), 1)
    return r.stderr


def loudnorm_json(text):
    m = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", text, re.S)
    if not m:
        raise MixError("loudnorm gave no measurement", 1)
    return json.loads(m[-1])


def samples(path_args, graph, folder, label):
    """Decode a graph to 16 kHz mono 16 bit samples."""
    r = run(["ffmpeg", "-v", "error"] + path_args + graph_args(graph, folder)
            + ["-map", label, "-f", "s16le", "-ac", "1", "-ar", "16000", "-"], binary=True)
    if r.returncode:
        raise MixError("ffmpeg failed while measuring the ducking: " + r.stderr.decode("utf-8", "replace")[-400:], 1)
    return array.array("h", r.stdout)


def energy(x, ranges):
    total, n = 0.0, 0
    for a, b in ranges:
        part = x[int(a * 16000):int(b * 16000)]
        total += sum(map(int.__mul__, part, part))
        n += len(part)
    return total / n if n else 0.0


def change_db(ducked, flat, ranges):
    a, b = energy(ducked, ranges), energy(flat, ranges)
    return round(10 * math.log10(a / b), 2) if a > 0 and b > 0 else None


def quiet_ranges(speech, total):
    """Stretches with no speech and no ramp: the music there must be untouched."""
    out, p = [], 0.0
    for a, b in speech:
        if a - ATTACK - p > 0.1:
            out.append((p, a - ATTACK - 0.03))
        p = b + RELEASE + 0.03
    if total - p > 0.1:
        out.append((p, total))
    return out


# ------------------------------------------------------------ the mix
def mix(a, work):
    out = os.path.abspath(a.out)
    voice_len = duration(a.voice)
    total = voice_len + a.tail
    tracks = a.music or []
    cue = read_cue(a.effects) if a.effects else []
    for p in tracks + [e["file"] for e in cue]:
        if not os.path.isfile(p):
            raise MixError("file not found: %s" % p)
    voice_mean = mean_volume(a.voice)
    speech = merge_intervals(speech_intervals(a.voice, voice_mean, voice_len))
    expression = duck_expression(speech, a.duck_db) if tracks else None
    pieces = music_plan([duration(p) for p in tracks], total, a.fade, a.end_fade) if tracks else []
    gains = [voice_mean + a.music_db - mean_volume(p) for p in tracks]
    warnings = []
    used = []
    for e in cue:
        if e["t"] >= total:
            warnings.append("effect %s at %.1f s is after the end (%.1f s): skipped" % (e["name"], e["t"], total))
        else:
            used.append(e)
    soon, busiest = crowded(used)
    warnings += ["effect %s at %.1f s repeats within %d s" % (n, t, MIN_GAP) for n, t in soon]
    if busiest > PER_MINUTE:
        warnings.append("%d effects inside 60 s (suggested at most %d)" % (busiest, PER_MINUTE))

    inputs = ["-i", a.voice]
    for p in pieces:
        inputs += ["-i", tracks[p["track"]]]
    chains = ["[0:a]%s%s,apad=whole_dur=%.4f,atrim=0:%.4f[sp]"
              % (FORMAT, VOICE_CLEAN if a.voice_clean else "", total, total)]
    mixed = ["[sp]"]
    if pieces:
        more, tail = music_graph(pieces, gains, 1)
        chains += more
        duck = "asetnsamples=n=1024,volume='%s':eval=frame" % expression if expression else "anull"
        chains.append(tail + duck + "[mus]")
        mixed.append("[mus]")
    for k, e in enumerate(used):
        level = e["db"] if e["db"] is not None else a.effect_db
        gain = voice_mean + level - mean_volume(e["file"])
        chains.append("[%d:a]%s,volume=%.2fdB,adelay=%d:all=1[e%d]"
                      % (1 + len(pieces) + k, FORMAT, gain, int(round(e["t"] * 1000)), k))
        inputs += ["-i", e["file"]]
        mixed.append("[e%d]" % k)
    join = "amix=inputs=%d:normalize=0:duration=longest," % len(mixed) if len(mixed) > 1 else ""
    chains.append("".join(mixed) + join + "atrim=0:%.4f[a]" % total)
    graph = ";".join(chains)

    base = "loudnorm=I=%g:TP=%g:LRA=11" % (a.target, NORM_PEAK)
    first = loudnorm_json(ffmpeg(inputs + graph_args(graph + ";[a]%s:print_format=json[o]" % base, work)
                                 + ["-map", "[o]", "-f", "null", "-"], "measuring the mix"))
    second = (base + ":measured_I={input_i}:measured_TP={input_tp}:measured_LRA={input_lra}:"
              "measured_thresh={input_thresh}:offset={target_offset}:linear=true:print_format=json").format(**first)
    codec = ["-c:a", "pcm_s24le"] if out.lower().endswith(".wav") else AAC
    log = ffmpeg(inputs + graph_args(graph + ";[a]%s,alimiter=limit=0.8:level=false,aresample=%d[o]" % (second, SR), work)
                 + ["-map", "[o]"] + codec + ["-ar", str(SR), "-t", "%.4f" % total, out], "writing the mix")
    mode = loudnorm_json(log).get("normalization_type", "unknown")

    ducking = {"setting_db": a.duck_db, "in_speech_db": None, "outside_db": None, "speech_stretches": len(speech)}
    if pieces:
        more, tail = music_graph(pieces, gains, 0)
        music_inputs = inputs[2:2 + 2 * len(pieces)]
        flat_graph = ";".join(more + [tail + "anull[o]"])
        duck_graph = ";".join(more + [tail + ("asetnsamples=n=1024,volume='%s':eval=frame" % expression
                                              if expression else "anull") + "[o]"])
        flat = samples(music_inputs, flat_graph, work, "[o]")
        ducked = samples(music_inputs, duck_graph, work, "[o]")
        if expression:
            ducking["in_speech_db"] = change_db(ducked, flat, [(x + 0.05, y - 0.05) for x, y in speech if y - x > 0.2])
            ducking["outside_db"] = change_db(ducked, flat, quiet_ranges(speech, total))
        if a.stems:
            stem = os.path.splitext(out)[0]
            for name, g in (("music_flat", flat_graph), ("music_ducked", duck_graph)):
                ffmpeg(music_inputs + graph_args(g, work) + ["-map", "[o]", "-c:a", "pcm_s24le",
                                                             "%s.%s.wav" % (stem, name)], "writing a stem")

    lufs, peak = loudness(out)
    length = duration(out)
    checks = {"loudness": abs(lufs - a.target) <= 1.0, "true_peak": peak <= PEAK_MAX,
              "length": abs(length - total) <= 0.1}
    if expression:
        checks["ducking"] = (ducking["in_speech_db"] is not None and abs(ducking["in_speech_db"] + a.duck_db) <= 1.0
                             and (ducking["outside_db"] is None or abs(ducking["outside_db"]) <= 0.5))
    return {"output": out, "length_s": round(length, 2), "voice_s": round(voice_len, 2), "lufs": lufs,
            "true_peak_dbtp": peak, "target_lufs": a.target, "loudnorm_mode": mode, "ducking": ducking,
            "music": [{"file": os.path.basename(tracks[p["track"]]), "start_s": round(p["start"], 2),
                       "length_s": round(p["length"], 2), "fade_s": round(p["fade"], 2)} for p in pieces],
            "effects": [{"name": e["name"], "t": e["t"]} for e in used],
            "checks": checks, "passed": all(checks.values()), "warnings": warnings}


def print_report(r):
    def mark(name):
        return "OK" if r["checks"][name] else "OFF TARGET"

    print("output      %s" % r["output"])
    print("length      %.2f s (voice %.2f s)  %s" % (r["length_s"], r["voice_s"], mark("length")))
    print("loudness    %.1f LUFS (target %g, +-1)  %s" % (r["lufs"], r["target_lufs"], mark("loudness")))
    print("true peak   %.1f dBTP (limit %g)  %s" % (r["true_peak_dbtp"], PEAK_MAX, mark("true_peak")))
    if "ducking" in r["checks"]:
        d = r["ducking"]
        outside = "not measurable" if d["outside_db"] is None else "%+.2f dB" % d["outside_db"]
        print("ducking     %+.2f dB in speech, %s outside (setting -%g dB, %d stretches)  %s"
              % (d["in_speech_db"] or 0.0, outside, d["setting_db"], d["speech_stretches"], mark("ducking")))
    print("music       %d piece(s); effects: %d; loudnorm mode: %s" % (len(r["music"]), len(r["effects"]), r["loudnorm_mode"]))
    for w in r["warnings"]:
        print("WARNING:    %s" % w)
    print("RESULT: %s" % ("PASS" if r["passed"] else "FAIL"))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Narration + music + effects, ducked and normalised.")
    ap.add_argument("--voice", required=True, help="narration (any audio or video file)")
    ap.add_argument("--music", nargs="+", help="one or more tracks; each gets an equal share of the time")
    ap.add_argument("--effects", help='JSON cue: [{"t": 12.0, "file": "bell.wav", "db": -17}]')
    ap.add_argument("--out", required=True, help=".wav or .m4a")
    ap.add_argument("--music-db", type=float, default=-18.0, help="music level under the voice (default -18)")
    ap.add_argument("--duck-db", type=float, default=8.0, help="extra cut during speech, 0 to 30 (default 8)")
    ap.add_argument("--effect-db", type=float, default=-15.0, help="effect level under the voice (default -15)")
    ap.add_argument("--target", type=float, default=-16.0, help="integrated loudness in LUFS (default -16)")
    ap.add_argument("--tail", type=float, default=0.0, help="seconds of music after the voice ends (default 0)")
    ap.add_argument("--fade", type=float, default=5.0, help="fade-out at the end of each music repeat (default 5)")
    ap.add_argument("--end-fade", type=float, default=3.0, help="fade-out at the very end (default 3)")
    ap.add_argument("--voice-clean", action="store_true", help="cut below 80 Hz and compress the voice gently")
    ap.add_argument("--stems", action="store_true", help="also write the music with and without ducking")
    ap.add_argument("--report", help="JSON report (default: <out>.report.json)")
    ap.add_argument("--force", action="store_true", help="replace an existing output")
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    a = ap.parse_args(argv)
    try:
        if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
            raise MixError("ffmpeg and ffprobe must be on PATH")
        if os.path.splitext(a.out)[1].lower() not in (".wav", ".m4a"):
            raise MixError("--out must end in .wav or .m4a")
        if not 0 <= a.duck_db <= 30:
            raise MixError("--duck-db must be between 0 and 30")
        if not -40 <= a.target <= -8:
            raise MixError("--target must be between -40 and -8 LUFS")
        if min(a.tail, a.fade, a.end_fade) < 0:
            raise MixError("--tail, --fade and --end-fade cannot be negative")
        if not os.path.isfile(a.voice):
            raise MixError("file not found: %s" % a.voice)
        given = [a.voice, a.effects] + (a.music or [])
        if os.path.abspath(a.out) in [os.path.abspath(p) for p in given if p]:
            raise MixError("--out must differ from the input files")
        if os.path.exists(a.out) and not a.force:
            raise MixError("%s exists; choose another name or add --force" % a.out)
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="mix_") as work:
            report = mix(a, work)
        path = a.report or os.path.splitext(a.out)[0] + ".report.json"
        with open(path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=1)
        print_report(report)
        return 0 if report["passed"] else 1
    except MixError as e:
        print("ERROR: %s" % e, file=sys.stderr)
        return e.code


if __name__ == "__main__":
    sys.exit(main())
