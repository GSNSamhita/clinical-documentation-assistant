"""Make one web page for labeling: conversation, AI draft and clinician note side by side, with a form.

Run:  python -m src.make_labeling_app
Then open labeling/labeling_app.html in your browser (double click it, or: open labeling/labeling_app.html).

What the page does
- Shows one draft at a time with three panels: conversation, AI draft, clinician note.
- Select text in any panel, press a button, and it fills the form box. No retyping.
- Saves your work in the browser as you go. Press "Download mistake_log.csv" to get the file
  that python -m src.count_mistakes reads. Download it every 5 drafts as a backup.
"""
import argparse
import json

import config
from src.load_data import load_split
from src.make_labeling_files import build_plan, default_basic_ids, hints_text

OUT = config.ROOT / "labeling" / "labeling_app.html"

TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Labeling Drafts</title>
<style>
:root{--bg:#f6f7f9;--card:#fff;--ink:#1c2430;--mute:#5d6877;--line:#d9dee5;--accent:#2457c5;--ok:#1d7a46;--bad:#b3261e;--warn:#8a5a00}
@media (prefers-color-scheme:dark){:root{--bg:#14171c;--card:#1d222a;--ink:#e6e9ee;--mute:#9aa4b2;--line:#323a46;--accent:#7aa2ff;--ok:#5ec98a;--bad:#ff8a80;--warn:#e0b050}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;height:100vh;display:grid;grid-template-rows:auto auto 1fr auto;overflow:hidden}
header{display:flex;flex-wrap:wrap;gap:8px 14px;align-items:center;padding:8px 14px;background:var(--card);border-bottom:1px solid var(--line)}
header h1{font-size:15px;margin:0}
.tag{padding:2px 8px;border-radius:99px;border:1px solid var(--line);font-size:12px;color:var(--mute)}
.method{font-weight:600;color:var(--accent)}
button,select,input,textarea{font:inherit;color:inherit}
button{border:1px solid var(--line);background:var(--card);border-radius:6px;padding:5px 10px;cursor:pointer}
button:hover{border-color:var(--accent)}
button.primary{background:var(--accent);color:#fff;border-color:var(--accent)}
button.small{padding:2px 8px;font-size:12px}
select,textarea,input[type=text]{border:1px solid var(--line);border-radius:6px;background:var(--card);padding:5px 8px;width:100%}
textarea{resize:vertical;min-height:44px}
.spacer{flex:1}
#hints{padding:6px 14px;font-size:12.5px;color:var(--warn);background:var(--card);border-bottom:1px solid var(--line)}
main{display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px;padding:10px 14px;min-height:0}
.panel{background:var(--card);border:1px solid var(--line);border-radius:8px;display:flex;flex-direction:column;min-height:0}
.panel h2{margin:0;padding:6px 10px;font-size:13px;border-bottom:1px solid var(--line);color:var(--mute)}
.panel pre{margin:0;padding:10px;overflow:auto;white-space:pre-wrap;word-wrap:break-word;font:13px/1.5 ui-monospace,Menlo,Consolas,monospace;flex:1;min-height:0}
#bottom{background:var(--card);border-top:1px solid var(--line);padding:10px 14px;display:grid;grid-template-columns:1.4fr 1fr;gap:14px;max-height:40vh;overflow:auto}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:8px}
label{font-size:12px;color:var(--mute);display:block;margin-bottom:2px}
.row{display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin-top:6px}
.item{border:1px solid var(--line);border-radius:6px;padding:6px 8px;margin-bottom:6px;font-size:13px}
.item b{font-weight:600}
.k-made_up{color:var(--bad)}.k-missed{color:var(--warn)}.k-wrong{color:var(--accent)}.k-none{color:var(--ok)}
#msg{font-size:12.5px;color:var(--bad);min-height:16px}
@media (max-width:1000px){body{overflow:auto;height:auto;display:block}main{grid-template-columns:1fr}.panel{height:50vh}#bottom{grid-template-columns:1fr;max-height:none}}
</style>
</head>
<body>
<header>
  <h1>Labeling</h1>
  <span class="tag" id="pos"></span>
  <span class="tag"><span id="eid"></span> &middot; <span class="method" id="method"></span></span>
  <span class="tag" id="progress"></span>
  <span class="spacer"></span>
  <button id="prev">&larr; Previous</button>
  <select id="jump" style="width:auto"></select>
  <button id="next" class="primary">Next &rarr;</button>
</header>
<div id="hints"></div>
<main>
  <div class="panel"><h2>1. Conversation (read first)</h2><pre id="p-dialogue"></pre></div>
  <div class="panel"><h2>2. AI draft</h2><pre id="p-draft"></pre></div>
  <div class="panel"><h2>3. Clinician note (reference)</h2><pre id="p-note"></pre></div>
</main>
<section id="bottom">
  <div>
    <div class="grid">
      <div><label for="f-where">Section of the draft</label>
        <select id="f-where"><option>subjective</option><option>objective</option><option>assessment</option><option>plan</option><option>extra commentary</option></select></div>
      <div class="row" style="margin-top:18px">
        <select id="f-kind" style="width:auto"><option value="">kind...</option><option>made_up</option><option>missed</option><option>wrong</option></select>
        <select id="f-worry" style="width:auto"><option value="">worry level...</option><option>low</option><option>medium</option><option>high</option></select>
      </div>
    </div>
    <div style="margin-top:8px"><label for="f-draft">What the draft says (select text in panel 2, then press the button)</label>
      <textarea id="f-draft" rows="2"></textarea>
      <button class="small" id="grab-draft" onmousedown="event.preventDefault()">Use selected text from the draft</button></div>
    <div style="margin-top:8px"><label for="f-src">What the conversation or clinician note says</label>
      <textarea id="f-src" rows="2"></textarea>
      <button class="small" id="grab-conv" onmousedown="event.preventDefault()">Use selected text from the conversation</button>
      <button class="small" id="grab-note" onmousedown="event.preventDefault()">Use selected text from the clinician note</button></div>
    <div class="row">
      <label style="margin:0"><input type="checkbox" id="f-swap"> speaker label looks swapped</label>
      <span class="spacer"></span>
      <button class="primary" id="add">Add this mistake</button>
      <button id="none">This draft has no mistakes</button>
    </div>
    <div id="msg"></div>
  </div>
  <div>
    <label>Rows for this draft</label>
    <div id="list"></div>
    <div class="row" style="margin-top:12px">
      <button id="export" class="primary">Download mistake_log.csv</button>
      <button id="load">Load a saved CSV</button>
      <input type="file" id="file" accept=".csv" style="display:none">
    </div>
    <div style="font-size:12px;color:var(--mute);margin-top:6px">Your work saves in this browser as you go. Download the CSV every 5 drafts as a backup. Put the file in the results folder.</div>
  </div>
</section>
<script>
const DATA = __DATA__;
const COLS = ["encounter_id","method","where_in_note","what_the_draft_says","what_the_conversation_or_clinician_note_says","kind","worry_level"];
const KEY = "labeling_state_v1";
let state = {idx: 0, rows: []};
try { const s = localStorage.getItem(KEY); if (s) state = JSON.parse(s); } catch (e) {}
if (!state || !Array.isArray(state.rows)) state = {idx: 0, rows: []};
if (!(state.idx >= 0 && state.idx < DATA.length)) state.idx = 0;

const $ = id => document.getElementById(id);
const cur = () => DATA[state.idx];
const rowsFor = d => state.rows.filter(r => r.encounter_id === d.eid && r.method === d.method);
function save(){ try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) {} }
function say(t){ $("msg").textContent = t || ""; }

function render(reset){
  const d = cur();
  const tops = ["p-dialogue", "p-draft", "p-note"].map(id => $(id).scrollTop);
  $("pos").textContent = "Draft " + (state.idx + 1) + " of " + DATA.length;
  $("eid").textContent = d.eid; $("method").textContent = d.method;
  const done = DATA.filter(x => rowsFor(x).length > 0).length;
  $("progress").textContent = done + " of " + DATA.length + " labeled";
  $("hints").textContent = "Automatic hints (only hints, check the conversation yourself): " + d.hints;
  $("p-dialogue").textContent = d.dialogue; $("p-draft").textContent = d.draft; $("p-note").textContent = d.note;
  ["p-dialogue", "p-draft", "p-note"].forEach((id, i) => { $(id).scrollTop = reset ? 0 : tops[i]; });
  const j = $("jump"); j.innerHTML = "";
  DATA.forEach((x, i) => { const o = document.createElement("option"); o.value = i;
    o.textContent = (rowsFor(x).length ? "✓ " : "") + (i + 1) + ". " + x.eid + " " + x.method; j.appendChild(o); });
  j.value = state.idx;
  const list = $("list"); list.innerHTML = "";
  const rs = rowsFor(d);
  if (!rs.length) list.textContent = "No rows yet.";
  rs.forEach(r => {
    const div = document.createElement("div"); div.className = "item";
    const head = document.createElement("div");
    const k = document.createElement("b"); k.className = "k-" + r.kind; k.textContent = r.kind;
    head.appendChild(k);
    if (r.kind !== "none") head.appendChild(document.createTextNode(" · " + r.where_in_note + " · " + r.worry_level));
    const del = document.createElement("button"); del.className = "small"; del.textContent = "delete"; del.style.float = "right";
    del.onclick = () => { state.rows.splice(state.rows.indexOf(r), 1); save(); render(); };
    head.appendChild(del); div.appendChild(head);
    if (r.kind !== "none") {
      const a = document.createElement("div"); a.textContent = "Draft: " + r.what_the_draft_says; div.appendChild(a);
      const b = document.createElement("div"); b.textContent = "Source: " + r.what_the_conversation_or_clinician_note_says; div.appendChild(b);
    }
    list.appendChild(div);
  });
  say("");
}
function go(i){ state.idx = Math.max(0, Math.min(DATA.length - 1, i)); save(); render(true); }
function sel(){ return (window.getSelection().toString() || "").replace(/\s+/g, " ").trim(); }
function grab(fieldId, label){ const t = sel(); if (!t) { say("Select some text first, then press the button."); return; } $(fieldId).value = t; say(""); }

$("prev").onclick = () => go(state.idx - 1);
$("next").onclick = () => go(state.idx + 1);
$("jump").onchange = e => go(parseInt(e.target.value, 10));
$("grab-draft").onclick = () => grab("f-draft");
$("grab-conv").onclick = () => grab("f-src");
$("grab-note").onclick = () => grab("f-src");

$("add").onclick = () => {
  const d = cur(); const kind = $("f-kind").value; const worry = $("f-worry").value;
  let dt = $("f-draft").value.trim(); let st = $("f-src").value.trim();
  if (!kind) return say("Pick a kind: made_up, missed or wrong.");
  if (!worry) return say("Pick a worry level.");
  if (rowsFor(d).some(r => r.kind === "none")) return say("This draft is marked as having no mistakes. Delete that row first.");
  if (kind === "missed" && !dt) dt = "(not mentioned)";
  if (!dt) return say("Fill in what the draft says.");
  if (!st) return say("Fill in what the conversation or clinician note says.");
  if ($("f-swap").checked) st += " (swapped label)";
  state.rows.push({encounter_id: d.eid, method: d.method, where_in_note: $("f-where").value,
    what_the_draft_says: dt, what_the_conversation_or_clinician_note_says: st, kind: kind, worry_level: worry});
  $("f-draft").value = ""; $("f-src").value = ""; $("f-kind").value = ""; $("f-worry").value = ""; $("f-swap").checked = false;
  save(); render();
};
$("none").onclick = () => {
  const d = cur();
  if (rowsFor(d).length) return say("This draft already has rows. Delete them first if it has no mistakes.");
  state.rows.push({encounter_id: d.eid, method: d.method, where_in_note: "", what_the_draft_says: "",
    what_the_conversation_or_clinician_note_says: "", kind: "none", worry_level: ""});
  save(); render();
};

function csvCell(v){ v = String(v == null ? "" : v); return /[",\n\r]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; }
function orderRows(){
  const pos = {}; DATA.forEach((d, i) => pos[d.eid + "|" + d.method] = i);
  return state.rows.slice().sort((a, b) => (pos[a.encounter_id + "|" + a.method] ?? 999) - (pos[b.encounter_id + "|" + b.method] ?? 999));
}
$("export").onclick = () => {
  const lines = [COLS.join(",")].concat(orderRows().map(r => COLS.map(c => csvCell(r[c])).join(",")));
  const blob = new Blob([lines.join("\n") + "\n"], {type: "text/csv"});
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "mistake_log.csv";
  document.body.appendChild(a); a.click(); a.remove();
};
function parseCsv(text){
  const rows = []; let row = [], cell = "", q = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (q) { if (c === '"') { if (text[i + 1] === '"') { cell += '"'; i++; } else q = false; } else cell += c; }
    else if (c === '"') q = true;
    else if (c === ",") { row.push(cell); cell = ""; }
    else if (c === "\n") { row.push(cell); rows.push(row); row = []; cell = ""; }
    else if (c !== "\r") cell += c;
  }
  if (cell !== "" || row.length) { row.push(cell); rows.push(row); }
  return rows;
}
$("load").onclick = () => $("file").click();
$("file").onchange = e => {
  const f = e.target.files[0]; if (!f) return;
  const rd = new FileReader();
  rd.onload = () => {
    const t = parseCsv(String(rd.result)); const head = t.shift() || [];
    if (head.join(",") !== COLS.join(",")) return say("That file's columns do not match. Nothing was loaded.");
    if (state.rows.length && !confirm("Replace the rows in this page with the rows in that file?")) return;
    state.rows = t.filter(r => r.length >= 6 && r[0]).map(r => { const o = {}; COLS.forEach((c, i) => o[c] = r[i] || ""); return o; });
    save(); render(); say("Loaded " + state.rows.length + " rows.");
  };
  rd.readAsText(f); e.target.value = "";
};
render(true);
</script>
</body>
</html>
"""


def build_items(method="fewshot", second_method="basic", second_ids=None):
    df = load_split(config.EVAL_SPLIT).sort_values("encounter_id")
    ids = list(df["encounter_id"])
    second_ids = default_basic_ids(ids) if second_ids is None else second_ids
    plan = build_plan(ids, method, second_method, second_ids)
    by_id = df.set_index("encounter_id")
    missing = [(e, m) for e, m in plan if not (config.OUTPUT_DIR / m / f"{e}.txt").exists()]
    if missing:
        raise SystemExit(f"Missing drafts: {missing[:5]} ... Run the drafting script for those methods first.")
    items = []
    for i, (eid, m) in enumerate(plan, start=1):
        draft = (config.OUTPUT_DIR / m / f"{eid}.txt").read_text()
        row = by_id.loc[eid]
        items.append({"n": i, "eid": eid, "method": m, "hints": hints_text(row["dialogue"], draft),
                      "dialogue": row["dialogue"], "draft": draft, "note": row["note"]})
    return items


def render_page(items):
    data = json.dumps(items).replace("</", "<\\/")
    return TEMPLATE.replace("__DATA__", data)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--method", default="fewshot")
    ap.add_argument("--second-method", default="basic")
    ap.add_argument("--basic-ids", nargs="*", default=None)
    args = ap.parse_args()
    items = build_items(args.method, args.second_method, args.basic_ids)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(render_page(items))
    print(f"Wrote {OUT} with {len(items)} drafts.")
    print("Open it with:  open labeling/labeling_app.html")


if __name__ == "__main__":
    main()
