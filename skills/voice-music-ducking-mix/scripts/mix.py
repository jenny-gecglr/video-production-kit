#!/usr/bin/env python3
"""Mix a narration with music and effects, ducking the music from word timings.

Exit codes: 0 written, 1 written with warnings, 2 error (nothing written).
"""
import argparse
import array
import json
import math
import os
import re
import subprocess
import sys
import tempfile

RATE = 48000
ENV_RATE = 2000
MEASURE_RATE = 4000
PEAK_CEILING = -1.0


class MixError(Exception):
    pass


def run(cmd):
    try:
        p = subprocess.run(cmd, capture_output=True)
    except FileNotFoundError:
        raise MixError("%s was not found on PATH" % cmd[0])
    err = p.stderr.decode("utf-8", "replace")
    if p.returncode != 0:
        tail = "\n".join(err.strip().splitlines()[-4:])
        raise MixError("%s failed:\n%s" % (cmd[0], tail))
    return p.stdout, err


def ffmpeg(args):
    return run(["ffmpeg", "-hide_banner", "-nostdin", "-nostats"] + args)


def probe(path):
    """Return (duration_seconds, channels) of the first audio stream."""
    if not os.path.isfile(path):
        raise MixError("file not found: %s" % os.path.basename(path))
    out, _ = run(["ffprobe", "-v", "error", "-select_streams", "a:0",
                  "-show_entries", "stream=channels:format=duration",
                  "-of", "json", path])
    info = json.loads(out)
    try:
        return float(info["format"]["duration"]), int(info["streams"][0]["channels"])
    except (KeyError, IndexError, ValueError):
        raise MixError("no readable audio in %s" % os.path.basename(path))


def to_stereo(channels):
    """Filters that give 48 kHz stereo. Mono is copied to both sides at full level."""
    if channels == 1:
        return "aresample=%d,aformat=sample_fmts=flt,pan=stereo|c0=c0|c1=c0" % RATE
    return "aresample=%d,aformat=sample_fmts=flt:channel_layouts=stereo" % RATE


def load_json(path, what):
    try:
        with open(path, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError) as e:
        raise MixError("cannot read %s file: %s" % (what, e))


def number(value, what):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise MixError("%s must be a number" % what)
    return float(value)


def load_words(path):
    data = load_json(path, "words")
    if isinstance(data, dict):
        data = data.get("words")
    if not isinstance(data, list) or not data:
        raise MixError("words file holds no words")
    words = []
    for i, item in enumerate(data):
        if not isinstance(item, dict):
            raise MixError("word %d is not an object" % (i + 1))
        if "start" not in item or "end" not in item:
            raise MixError('word %d needs the keys "word", "start" and "end" (seconds): %r' % (i + 1, item))
        start = number(item["start"], "start of word %d" % (i + 1))
        end = number(item["end"], "end of word %d" % (i + 1))
        if start < 0 or end < start:
            raise MixError("word %d has impossible times" % (i + 1))
        words.append((start, end))
    return sorted(words)


def load_plan(path):
    sections = []
    try:
        with open(path, encoding="utf-8-sig") as f:
            lines = f.read().splitlines()
    except (OSError, UnicodeDecodeError) as e:
        raise MixError("cannot read plan file: %s" % e)
    base = os.path.dirname(os.path.abspath(path))
    for n, line in enumerate(lines, 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        left, sep, right = line.partition("|")
        name = re.split(r"\s+#", right)[0].strip()
        try:
            start = float(left.strip())
        except ValueError:
            start = -1.0
        if not sep or not name or not 0 <= start < float("inf"):
            raise MixError("plan line %d: expected 'start_seconds | music_file'" % n)
        if sections and start <= sections[-1][0]:
            raise MixError("plan line %d: start times must increase" % n)
        sections.append((start, os.path.join(base, name)))
    if not sections:
        raise MixError("plan file holds no sections")
    return sections


def load_effects(path):
    if not path:
        return []
    data = load_json(path, "effects")
    if not isinstance(data, list):
        raise MixError("effects file must be a list")
    base = os.path.dirname(os.path.abspath(path))
    effects = []
    for i, item in enumerate(data):
        if not isinstance(item, dict) or not isinstance(item.get("file"), str):
            raise MixError("effect %d needs 'at' and 'file'" % (i + 1))
        at = number(item.get("at"), "'at' of effect %d" % (i + 1))
        db = number(item.get("db", 0), "'db' of effect %d" % (i + 1))
        effects.append((at, os.path.join(base, item["file"]), db))
    return effects


def speech_intervals(words, pause):
    """Join words whose gap is shorter than the pause threshold."""
    merged = [list(words[0])]
    for start, end in words[1:]:
        if start - merged[-1][1] < pause:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return [tuple(m) for m in merged]


def envelope(intervals, total, under_db, pause_db, ramp, rate=ENV_RATE):
    """Linear music gain per envelope sample, with raised cosine ramps in dB."""
    count = int(math.ceil(total * rate)) + rate
    level = array.array("f", [pause_db]) * count
    for start, end in intervals:
        first = max(0, int((start - ramp) * rate))
        last = min(count, int((end + ramp) * rate) + 2)
        for i in range(first, last):
            t = i / rate
            away = max(start - t, t - end, 0.0)
            if away >= ramp:
                continue
            weight = 0.5 - 0.5 * math.cos(math.pi * away / ramp)
            db = under_db + (pause_db - under_db) * weight
            if db < level[i]:
                level[i] = db
    return array.array("f", (10 ** (v / 20.0) for v in level))


def pause_windows(intervals, total, ramp):
    """Stretches where the music sits fully at the pause level."""
    windows, cursor = [], 0.0
    for start, end in intervals:
        if start - ramp > cursor:
            windows.append((cursor, start - ramp))
        cursor = end + ramp
    if total > cursor:
        windows.append((cursor, total))
    return windows


def read_mono(path):
    out, _ = ffmpeg(["-i", path, "-ac", "1", "-ar", str(MEASURE_RATE), "-f", "f32le", "-"])
    samples = array.array("f")
    samples.frombytes(out)
    return samples


def energy(samples, windows):
    total = 0.0
    for start, end in windows:
        part = samples[int(start * MEASURE_RATE):int(end * MEASURE_RATE)]
        total += sum(v * v for v in part)
    return total


def measured_duck(raw_path, ducked_path, intervals, pauses):
    """dB difference of the applied music gain, read back from the rendered beds."""
    raw, ducked = read_mono(raw_path), read_mono(ducked_path)
    gains = []
    for windows in (intervals, pauses):
        before, after = energy(raw, windows), energy(ducked, windows)
        if before <= 1e-9 or after <= 0:
            return None
        gains.append(10 * math.log10(after / before))
    return gains[1] - gains[0]


def loudness(path):
    """Integrated loudness (LUFS) and true peak (dBFS) from ffmpeg ebur128."""
    _, err = ffmpeg(["-i", path, "-af", "ebur128=peak=true:framelog=verbose", "-f", "null", "-"])
    summary = err[err.rfind("Summary:"):]
    i = re.search(r"I:\s+(-?[\d.]+|-inf)\s+LUFS", summary)
    p = re.search(r"Peak:\s+(-?[\d.]+|-inf)\s+dBFS", summary)
    if not i or not p:
        raise MixError("could not read the ebur128 summary")
    return float(i.group(1)), float(p.group(1))


def build_bed(sections, offset, total, xfade, tail_fade, out, warnings):
    starts = [0.0] + [s + offset - xfade / 2 for s, _ in sections[1:]]
    used = [(max(0.0, a), sections[i][1]) for i, a in enumerate(starts) if a < total]
    if len(used) < len(sections):
        warnings.append("%d plan section(s) start after the end and were ignored"
                        % (len(sections) - len(used)))
    args, graph = [], []
    for i, (start, path) in enumerate(used):
        is_last = i == len(used) - 1
        end = total if is_last else min(total, used[i + 1][0] + xfade)
        length = end - start
        if length <= 0 or (not is_last and used[i + 1][0] - start < xfade):
            raise MixError("plan section %d is shorter than the crossfade" % (i + 1))
        duration, channels = probe(path)
        if duration < length - 0.05:
            warnings.append("%s is shorter than its section and was looped" % os.path.basename(path))
        args += ["-stream_loop", "-1", "-t", "%.4f" % length, "-i", path]
        chain = to_stereo(channels)
        if i and xfade > 0:
            chain += ",afade=t=in:d=%.4f:curve=qsin" % min(xfade, length)
        if not is_last and xfade > 0:
            chain += ",afade=t=out:st=%.4f:d=%.4f:curve=qsin" % (length - xfade, xfade)
        delay = int(round(start * RATE))
        if delay:
            chain += ",adelay=%dS:all=1" % delay
        graph.append("[%d:a]%s[m%d]" % (i, chain, i))
    labels = "".join("[m%d]" % i for i in range(len(used)))
    fade = min(tail_fade, total)
    final = "amix=inputs=%d:duration=longest:normalize=0," % len(used) if len(used) > 1 else ""
    final += "apad,atrim=end_sample=%d" % int(round(total * RATE))
    if fade > 0:
        final += ",afade=t=out:st=%.4f:d=%.4f" % (total - fade, fade)
    graph.append("%s%s[out]" % (labels, final))
    ffmpeg(args + ["-filter_complex", ";".join(graph), "-map", "[out]",
                   "-c:a", "pcm_f32le", "-y", out])


def mix(a):
    warnings = []
    ext = os.path.splitext(a.output)[1].lower()
    if ext not in (".wav", ".flac"):
        raise MixError("--output must end in .wav or .flac")
    if os.path.exists(a.output):
        raise MixError("output already exists, choose a new name: %s" % os.path.basename(a.output))
    if not os.path.isdir(os.path.dirname(os.path.abspath(a.output))):
        raise MixError("the output folder does not exist")
    for name in ("pause", "ramp", "crossfade", "tail", "music_intro"):
        if not 0 <= getattr(a, name) < float("inf"):
            raise MixError("--%s cannot be negative" % name)
    if a.ramp <= 0:
        raise MixError("--ramp must be above 0")
    if not a.under_db <= a.pause_db <= 0:
        raise MixError("levels must satisfy --under-db <= --pause-db <= 0")

    words = load_words(a.words)
    sections = load_plan(a.plan)
    effects = load_effects(a.effect_cues)
    voice_len, voice_ch = probe(a.narration)
    if words[-1][1] > voice_len + 0.1:
        warnings.append("word timings run past the end of the voice file; check they match")

    offset = max(0.0, a.music_intro - words[0][0])
    total = max(voice_len, words[-1][1] + a.tail) + offset
    intervals = speech_intervals([(s + offset, e + offset) for s, e in words], a.pause)
    pauses = pause_windows(intervals, total, a.ramp)

    with tempfile.TemporaryDirectory() as tmp:
        raw = os.path.join(tmp, "bed_raw.wav")
        ducked = os.path.join(tmp, "bed_ducked.wav")
        env = os.path.join(tmp, "envelope.f32")
        mixed = os.path.join(tmp, "mixed.wav")
        build_bed(sections, offset, total, a.crossfade, 1.0, raw, warnings)

        values = envelope(intervals, total, a.under_db, a.pause_db, a.ramp)
        if sys.byteorder == "big":
            values.byteswap()
        with open(env, "wb") as f:
            values.tofile(f)
        frames = int(round(total * RATE))
        ffmpeg(["-i", raw, "-f", "f32le", "-ar", str(ENV_RATE), "-ac", "1", "-i", env,
                "-filter_complex",
                "[1:a]%s,atrim=end_sample=%d[g];[0:a]aformat=sample_fmts=flt[b];"
                "[b][g]amultiply[out]" % (to_stereo(1), frames),
                "-map", "[out]", "-c:a", "pcm_f32le", ducked])

        args = ["-i", a.narration, "-i", ducked]
        chain = to_stereo(voice_ch)
        if offset:
            chain += ",adelay=%dS:all=1" % int(round(offset * RATE))
        graph = ["[0:a]%s[v]" % chain]
        labels = "[v][1:a]"
        index = 2
        for at, path, db in effects:
            start = at + offset
            if not 0 <= start < total:
                warnings.append("effect at %.2f s is outside the mix and was skipped" % at)
                continue
            duration, channels = probe(path)
            if start + duration > total + 0.05:
                warnings.append("effect at %.2f s is cut off by the end of the mix" % at)
            args += ["-i", path]
            graph.append("[%d:a]%s,volume=%.3fdB,adelay=%dS:all=1[e%d]"
                         % (index, to_stereo(channels), db, int(round(start * RATE)), index))
            labels += "[e%d]" % index
            index += 1
        graph.append("%samix=inputs=%d:duration=longest:normalize=0,apad,atrim=end_sample=%d[out]"
                     % (labels, index, frames))
        ffmpeg(args + ["-filter_complex", ";".join(graph), "-map", "[out]",
                       "-c:a", "pcm_f32le", mixed])

        duck = measured_duck(raw, ducked, intervals, pauses)
        level, peak = loudness(mixed)
        if level <= -69.0 or peak == float("-inf"):
            raise MixError("the mix is silent; check the input files")
        wanted = a.loudness - level
        gain = min(wanted, PEAK_CEILING - 0.05 - peak)
        if gain < wanted - 0.01:
            warnings.append("gain held back by %.1f dB to keep the peak at or under %.0f dB; "
                            "target not reached" % (wanted - gain, PEAK_CEILING))

        codec = ["-c:a", "pcm_s24le"] if ext == ".wav" else ["-c:a", "flac", "-sample_fmt", "s32"]
        ffmpeg(["-n", "-i", mixed, "-af", "volume=%.4fdB" % gain, "-ar", str(RATE)]
               + codec + [a.output])

    out_level, out_peak = loudness(a.output)
    if duck is None:
        warnings.append("music level difference could not be measured (silent music)")
    print("written:      %s (%.2f s)" % (os.path.basename(a.output), total))
    print("loudness:     %.1f LUFS (target %.1f)" % (out_level, a.loudness))
    print("true peak:    %.1f dB" % out_peak)
    print("applied:      one constant gain of %+.2f dB on the whole mix" % gain)
    print("music:        %s" % ("not measured" if duck is None else
                                "%.1f dB quieter under speech than in pauses (measured)" % duck))
    print("speech:       %d block(s); music rises in gaps of %.2f s or more"
          % (len(intervals), a.pause))
    print("voice offset: %.2f s" % offset)
    print("warnings:     %s" % (len(warnings) or "none"))
    for w in warnings:
        print("  - " + w)
    return 1 if warnings else 0


def main(argv=None):
    p = argparse.ArgumentParser(description="Mix narration, music and effects from word timings.")
    p.add_argument("--narration", required=True, help="narration audio file")
    p.add_argument("--words", required=True, help="JSON word timings")
    p.add_argument("--plan", required=True, help="text file: start_seconds | music_file")
    p.add_argument("--effect-cues", help="JSON list of {at, file, db}")
    p.add_argument("--output", required=True, help="new .wav or .flac file")
    p.add_argument("--pause", type=float, default=1.5, help="gap that lets the music rise (s)")
    p.add_argument("--loudness", type=float, default=-14.0, help="loudness target (LUFS)")
    p.add_argument("--under-db", type=float, default=-22.0, help="music gain under speech")
    p.add_argument("--pause-db", type=float, default=-10.0, help="music gain in pauses")
    p.add_argument("--ramp", type=float, default=0.35, help="ramp length (s)")
    p.add_argument("--crossfade", type=float, default=1.0, help="crossfade between tracks (s)")
    p.add_argument("--music-intro", type=float, default=0.5, help="music alone before the first word (s)")
    p.add_argument("--tail", type=float, default=1.5, help="least time kept after the last word (s)")
    a = p.parse_args(argv)
    try:
        return mix(a)
    except (MixError, OSError) as e:
        print("error: %s" % e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
