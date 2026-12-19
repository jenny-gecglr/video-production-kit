#!/usr/bin/env python3
"""Build a single-file, offline HTML decision form from Markdown tables or JSON.

  python make_form.py list.md                          list the sections
  python make_form.py list.md --section 1 -o form.html build the form for one section
  python make_form.py list.md --all -o form.html       build one form with every row
  python make_form.py items.json -o form.html          build from JSON

Exit codes: 0 done, 1 broken rows or nothing to ask, 2 input error.
"""
import argparse
import os
import hashlib
import html
import io
import json
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # python -I does not add the script folder itself
import decision_lib as lib  # noqa: E402

TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<style>
:root{--bg:#f6f4f7;--surface:#fff;--fg:#241f2b;--muted:#6b6475;--line:#e2dde8;--accent:#8a4f6b;--accent-fg:#fff;--ok:#2f7a55;--no:#a23a3a}
@media (prefers-color-scheme:dark){:root{--bg:#17141b;--surface:#211d27;--fg:#efeaf3;--muted:#a59cb0;--line:#372f40;--accent:#d08aa9;--accent-fg:#1a1220;--ok:#6cc99a;--no:#e48a8a;color-scheme:dark}}
body{background:var(--bg);color:var(--fg);font-family:system-ui,-apple-system,'Segoe UI',sans-serif;font-size:15px;line-height:1.5;margin:0;padding:20px 16px 110px}
.wrap{max-width:760px;margin:0 auto}h1{font-size:24px;line-height:1.2;margin:0 0 10px}.intro{color:var(--muted);margin:0 0 16px;padding-left:18px}
.row{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:12px 14px;margin-bottom:10px;display:flex;flex-direction:column;gap:10px}
.t{font-weight:600}.d{color:var(--muted);font-size:13px;margin-top:2px;white-space:pre-line}.s{font-size:13px;color:var(--accent);margin-top:4px}
.opts{display:flex;gap:8px;flex-wrap:wrap}button{font:inherit;cursor:pointer;min-height:40px;border-radius:8px}
.opts button{padding:8px 18px;border:1px solid var(--line);background:var(--bg);color:var(--fg)}
.opts button.first[aria-pressed="true"]{background:var(--ok);border-color:var(--ok);color:var(--surface);font-weight:600}
.opts button.middle[aria-pressed="true"]{background:var(--accent);border-color:var(--accent);color:var(--accent-fg);font-weight:600}
.opts button.last[aria-pressed="true"]{background:var(--no);border-color:var(--no);color:var(--surface);font-weight:600}
textarea{width:100%;box-sizing:border-box;font:inherit;font-size:14px;background:var(--bg);color:var(--fg);border:1px solid var(--line);border-radius:8px;padding:8px;min-height:44px;resize:vertical}
#out{min-height:200px;font-family:ui-monospace,Consolas,monospace;font-size:13px;background:var(--surface)}
.bar{position:fixed;left:0;right:0;bottom:0;background:var(--surface);border-top:1px solid var(--line);padding:10px 16px;display:flex;align-items:center;gap:12px;justify-content:space-between}
#copy{font-weight:600;padding:9px 16px;border:0;background:var(--accent);color:var(--accent-fg)}
#msg{font-size:13px;color:var(--accent);min-height:18px}button:focus-visible,textarea:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
</style>
</head>
<body>
<div class="wrap"><h1>__TITLE__</h1><ul class="intro">__INTRO__</ul><div id="list"></div>
<h2>Result</h2><textarea id="out" readonly aria-label="Result text"></textarea><div id="msg" role="status"></div></div>
<div class="bar"><span id="count"></span><button id="copy" type="button">Copy result</button></div>
<script>
const ITEMS=__ITEMS__, OPTIONS=__OPTIONS__, KEY=__KEY__;
let picked={}, notes={};
try{const saved=JSON.parse(localStorage.getItem(KEY)||"{}");picked=saved.picked||{};notes=saved.notes||{}}catch(e){}
function save(){try{localStorage.setItem(KEY,JSON.stringify({picked,notes}))}catch(e){}}
function el(tag,cls,text){const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=text;return n}
ITEMS.forEach(item=>{
  const row=el("div","row"), head=el("div");
  head.append(el("div","t",item.id+". "+item.title), el("div","d",item.details.join("\\n")),
              el("div","s",item.suggestion?"Suggested: "+item.suggestion:""));
  const opts=el("div","opts");
  OPTIONS.forEach((label,i)=>{
    const b=el("button",i===0?"first":i===OPTIONS.length-1?"last":"middle",label);
    b.type="button";b.dataset.id=item.id;b.dataset.label=label;
    b.onclick=()=>{picked[item.id]=picked[item.id]===label?undefined:label;save();paint()};
    opts.append(b);
  });
  const note=el("textarea");note.placeholder="Note (optional)";note.setAttribute("aria-label","Note for "+item.id);
  note.value=notes[item.id]||"";note.oninput=()=>{notes[item.id]=note.value;save();paint()};
  row.append(head,opts,note);document.getElementById("list").append(row);
});
function paint(){
  document.querySelectorAll(".opts button").forEach(b=>b.setAttribute("aria-pressed",picked[b.dataset.id]===b.dataset.label?"true":"false"));
  document.getElementById("count").textContent=ITEMS.filter(x=>picked[x.id]).length+" / "+ITEMS.length+" answered";
  let text=document.title+"\\n\\n";
  ITEMS.forEach(x=>{
    const note=(notes[x.id]||"").replace(/\\s*\\n\\s*/g," ").trim();
    text+=x.id+") "+x.title+" => "+(picked[x.id]||"UNANSWERED")+(note?"  | NOTE: "+note:"")+"\\n";
  });
  document.getElementById("out").value=text;
}
paint();
document.getElementById("copy").onclick=async()=>{
  const out=document.getElementById("out"), msg=document.getElementById("msg");
  try{await navigator.clipboard.writeText(out.value);msg.textContent="Copied. Paste it back into the chat."}
  catch(e){out.focus();out.select();msg.textContent="Text selected. Press Ctrl+C (Cmd+C on Mac) to copy."}
};
</script>
</body>
</html>
"""


def render(title, intro, options, items):
    # The storage key covers title, options and rows, so a changed list starts clean.
    fingerprint = hashlib.sha1(json.dumps([title, options, items], sort_keys=True).encode("utf-8")).hexdigest()[:16]

    def script_value(value):
        return json.dumps(value, ensure_ascii=False).replace("<", "\\u003c")

    values = {
        "__TITLE__": html.escape(title),
        "__INTRO__": "".join("<li>%s</li>" % html.escape(line) for line in intro),
        "__ITEMS__": script_value(items),
        "__OPTIONS__": script_value(options),
        "__KEY__": script_value("decision-form-" + fingerprint),
    }
    # One pass, so row text that happens to contain a placeholder is left alone.
    return re.sub("|".join(values), lambda match: values[match.group(0)], TEMPLATE)


def main(argv=None):
    lib.utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("source", help="Markdown file with No/ID tables, or a .json file")
    which = parser.add_mutually_exclusive_group()
    which.add_argument("--section", type=int, help="section number from the listing (Markdown only)")
    which.add_argument("--all", action="store_true", help="put every row in one form (Markdown only)")
    parser.add_argument("-o", "--out", help="HTML file to write")
    parser.add_argument("--options", help='comma separated button labels (default "Take,Merge,Skip")')
    parser.add_argument("--title", help="form title")
    parser.add_argument("--intro", action="append", help="intro bullet, repeatable")
    args = parser.parse_args(argv)
    try:
        options, intro, title = ["Take", "Merge", "Skip"], None, None
        if args.source.lower().endswith(".json"):
            data = lib.load_json_items(args.source)
            items, title = data["items"], data.get("title", "Decisions")
            options, intro = data.get("options", options), data.get("intro")
        else:
            sections, broken = lib.parse_list(lib.read_text(args.source))
            if broken:
                print("broken table rows at line(s): %s" % ", ".join(map(str, broken)))
                return 1
            total = sum(len(s["items"]) for s in sections)
            if not total:
                print("no rows found: the first column header of a question table must be No or ID")
                return 1
            if args.section is None and not args.all:
                for number, section in enumerate(sections, 1):
                    print("%d) %s: %d questions" % (number, section["title"], len(section["items"])))
                print("total questions: %d" % total)
                return 0
            if args.all:
                items, title = [i for s in sections for i in s["items"]], "All questions"
            elif 1 <= args.section <= len(sections):
                chosen = sections[args.section - 1]
                items, title = chosen["items"], chosen["title"]
            else:
                print("no section %d (there are %d)" % (args.section, len(sections)))
                return 2
        if args.options:
            options = [o.strip() for o in args.options.split(",") if o.strip()]
        if len(options) < 2 or lib.duplicates(options) or "UNANSWERED" in options:
            print("give at least two different option labels (UNANSWERED is reserved)")
            return 2
        if not items:
            print("nothing to ask: this section has no rows")
            return 1
        twice = lib.duplicates([i["id"] for i in items])
        if twice:
            print("the same id is used twice: %s" % ", ".join(twice))
            return 1
        if not args.out:
            print("give -o <file.html> to write the form")
            return 2
        if intro is None:
            intro = ["Pick one button per row: %s. Add a note if you like." % ", ".join(options),
                     "Nothing is preselected. When you are done, press Copy result and paste it back."]
        page = render(args.title or title, args.intro or intro, options, items)
        with io.open(args.out, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(page)
    except lib.InputError as error:
        print(error)
        return 2
    except OSError as error:
        print("cannot write: %s" % error)
        return 2
    print("wrote %s: %d rows, options %s" % (args.out, len(items), "/".join(options)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
