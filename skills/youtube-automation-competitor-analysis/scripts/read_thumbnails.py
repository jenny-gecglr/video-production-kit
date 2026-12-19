"""Read competitor thumbnails in great detail with Gemini (the agy CLI), in small controlled batches.

Usage:
  python -I -X utf8 scripts/read_thumbnails.py <data folder> <work folder> channel1 [channel2 ...]
      [--figure "the recurring person of this niche"] [--dry-run]

Each channel folder must contain videos/*/thumbnail.jpg (the output of fetch_competitor_data.py).
Output: <work>/out/cNN.txt (a JSON array per batch) and <work>/log.txt (ends with a DONE line).
Limits: 6 thumbnails per batch, at most 2 parallel jobs started 30 s apart, a separate folder and
output file per job, --print-timeout 300s, 3 attempts when the answer is empty or incomplete.
An incomplete last attempt is kept and the missing files are logged. The run stops when the first
3 batches fail and none has succeeded.
agy is found through the AGY environment variable, otherwise on PATH.
"""
import argparse, glob, json, os, shutil, subprocess, sys, threading, time

PROMPT = """You are an expert art director and thumbnail analyst. The folder contains YouTube thumbnails (jpg). LOOK at every image carefully and describe each one in great detail. Never guess what you cannot see: write UNSURE. Do NOT invent text; copy the text on the image exactly as written.
For EACH image output one JSON object with these keys (all values short strings, numbers where asked):
file; text_exact (all words on the thumbnail, exact); text_words (count); text_position (top band / top box / bottom / left / right / center); text_area_pct (rough % of the image covered by the text block, number); text_lines (number); font_class (serif / sans / slab / script / condensed / blackletter); text_case (ALL CAPS / Title Case / lower / mixed); text_colors (list, plain color names); emphasis_word (word or none) and emphasis_color_effect; text_has_outline_shadow_glow (describe or none);
art_style (choose and explain: baroque oil painting / renaissance oil painting / romantic painting / watercolor / ink drawing / pencil sketch / flat vector / digital illustration / 3D render / photo / photo collage / surreal digital painting / comic / other); art_style_detail (brush look, texture, light, 1 sentence); era_or_reference (e.g. 'looks like Caravaggio style chiaroscuro' or none);
main_subject; person_present (none / silhouette / hand / face / full body); person_description (age, gender, clothing, pose, gaze, expression);{figure} other_people_count; objects (every visible object and symbol); animals; setting_background (type and place); background_main_colors (top 4 plain color names with approximate %); overall_palette_mood (warm/cold, dark/bright, saturated/muted); lighting; composition (subject position, symmetry, focal point, depth); color_accent_elements (anything red or glowing that draws the eye); emotion_triggered; text_readable_at_small_size (YES/NO and why); extra_graphics (arrows, circles, logos, watermarks, borders).
Output ONLY a JSON array, one object per image, no commentary."""

def batches(base, channels):
    out = []
    for c in channels:
        files = sorted(glob.glob(os.path.join(base, c, "videos", "*", "thumbnail.jpg")))
        if not files:
            print(f"UNAVAILABLE: no thumbnails for {c}")
        out += [(c, files[i:i + 6]) for i in range(0, len(files), 6)]
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("work")
    ap.add_argument("channels", nargs="+")
    ap.add_argument("--figure", default="")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    plan = batches(a.data, a.channels)
    if a.dry_run:
        print(f"{len(plan)} batches, {sum(len(f) for _, f in plan)} thumbnails")
        return 0 if plan else 1
    agy = os.environ.get("AGY") or shutil.which("agy")
    if not agy:
        print("agy (Gemini CLI) not found: install it or set the AGY environment variable.")
        return 2
    figure = f" shows_recurring_figure (YES / MAYBE / NO; the figure is: {a.figure});" if a.figure else ""
    prompt = PROMPT.replace("{figure}", figure)
    os.makedirs(os.path.join(a.work, "out"), exist_ok=True)
    lock = threading.Lock()

    def log(message):
        with lock:
            with open(os.path.join(a.work, "log.txt"), "a", encoding="utf-8") as fh:
                fh.write(time.strftime("%H:%M:%S ") + message + "\n")

    results = {}
    stop = threading.Event()

    def run(index, channel, files):
        folder = os.path.join(a.work, "in", f"c{index:02d}")
        os.makedirs(folder, exist_ok=True)
        names = []
        for f in files:
            video = os.path.basename(os.path.dirname(f))
            name = f"{channel}_{video}.jpg"
            shutil.copy(f, os.path.join(folder, name))
            names.append(name)
        best, missing = "", names
        for attempt in range(1, 4):
            if stop.is_set():
                return False
            start = time.time()
            try:
                r = subprocess.run([agy, "-p", prompt + "\nImages in this folder: " + ", ".join(names),
                                    "--add-dir", folder, "--print-timeout", "300s"],
                                   capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=360)
                text = r.stdout or ""
            except (OSError, subprocess.SubprocessError):
                text = ""
            absent = [n for n in names if n not in text]
            try:
                json.loads(text[text.index("["):text.rindex("]") + 1])
            except ValueError:
                absent = names
            log(f"batch {index:02d} {channel} attempt {attempt} {round(time.time() - start)}s "
                f"{len(text)}b missing={len(absent)}")
            if text and (not best or len(absent) < len(missing)):
                best, missing = text, absent
            if not missing:
                break
            time.sleep(30)
        if best:
            with open(os.path.join(a.work, "out", f"c{index:02d}.txt"), "w", encoding="utf-8") as fh:
                fh.write(best)
        if missing:
            log(f"batch {index:02d} MISSING: " + ", ".join(missing))
        return not missing

    items = [(i, c, f) for i, (c, f) in enumerate(plan)]

    def worker(chunk):
        for index, channel, files in chunk:
            if stop.is_set():
                return
            results[index] = run(index, channel, files)
            first_three = [results.get(i) for i in range(min(3, len(items)))]
            if all(v is False for v in first_three) and not any(results.values()):
                stop.set()
                log("FIRST BATCHES FAILED, STOPPED")

    log(f"total {len(items)} batches")
    first = threading.Thread(target=worker, args=(items[0::2],))
    second = threading.Thread(target=lambda: (time.sleep(30), worker(items[1::2])))
    first.start(); second.start(); first.join(); second.join()
    done = sum(1 for v in results.values() if v)
    log(f"DONE ok:{done}/{len(items)}")
    print(f"DONE ok:{done}/{len(items)}")
    return 0 if done == len(items) else 1

if __name__ == "__main__":
    sys.exit(main())
