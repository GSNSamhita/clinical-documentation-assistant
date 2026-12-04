"""AI judge: a second model checks the drafts you already labeled by hand, and we compare it with your labels.

Run:  python -m src.ai_judge --dry-run --limit 1     # print the prompt, no API call
      python -m src.ai_judge --limit 2               # cheap trial on 2 drafts
      python -m src.ai_judge                         # every draft you labeled
      python -m src.ai_judge --report                # compare the judge with your labels (no API call)
Which drafts: every fewshot draft (all 20 were labeled), the 3 basic drafts, and the evidence drafts in
every results/mistake_log_evidence*.csv file.
The judge is a different model from the one that wrote the drafts (Opus, drafts are Sonnet), and it gets the same
rules you used. It only counts as a check on the check: your labels stay the reference.
Cost: about 4 cents per draft, so about $1.20 for 32 drafts. Results go in results/ai_judge/.
"""
import argparse
import json
import time
import datetime as dt

import pandas as pd

import config
from src.count_mistakes import KINDS, load_log
from src.evidence import extract_json
from src.load_data import load_split
from src.make_labeling_files import default_basic_ids

JUDGE_MODEL = "claude-opus-5-5"
JUDGE_DIR_NAME = "ai_judge"

JUDGE_PROMPT = """You are checking a draft SOAP note against the doctor and patient conversation it was written from.
The conversation is the truth. The clinician's note is only a guide to what a doctor thought mattered.

Find mistakes of three kinds:
- made_up: the draft states something the conversation does not support (an invented number, duration, drug, dose, diagnosis, or a "denies" or "no" statement nobody said).
- missed: an important fact IS in the conversation and the draft leaves it out. Count it only if a doctor would care: a diagnosis, a medication or dose change, a test or referral, a follow up, an allergy, or a key symptom.
- wrong: the fact is in the draft but is incorrect (wrong side, number, drug, or yes versus no).

These are NOT mistakes:
- The same fact in different words, a different order, or clinical wording (for example "type 2 diabetes" for "type two diabetes", "non tender to palpation" for "no tenderness as I push", mmHg after "120 over 80").
- A fact in a different SOAP section than the clinician used.
- Extra detail that really was said in the conversation.
- Speaker labels that look swapped. Judge the clinical content.
- A fact that is only in the clinician's note and was never said in the conversation.
- Lines addressed to a scribe tool ("hey Dragon", "Dax") are commands, not clinical facts. But a real order said inside them (for example "order an echocardiogram") is a real fact.
- Garbled transcript wording that the draft reads correctly (for example "34 and 3 week" for 34 weeks plus 3 days).

Be careful and conservative: report a mistake only if you can point to what the conversation says. Log the same wrong fact once.

Reply with JSON only, in this shape:
{"mistakes": [{"kind": "made_up|missed|wrong", "where": "subjective|objective|assessment|plan", "draft_says": "short", "conversation_says": "short quote or 'not said'", "worry": "low|medium|high"}]}
If there are no mistakes reply {"mistakes": []}.

CONVERSATION:
%(dialogue)s

DRAFT NOTE:
%(draft)s

CLINICIAN NOTE (guide only):
%(note)s
"""


def build_judge_prompt(dialogue, draft, note):
    return JUDGE_PROMPT % {"dialogue": dialogue.strip(), "draft": draft.strip(), "note": note.strip()}


def parse_judge(text):
    """Reply text -> list of mistake dicts with kind in made_up/missed/wrong. Raises ValueError if unusable."""
    data = extract_json(text)
    out = []
    for m in data.get("mistakes", []):
        kind = str(m.get("kind", "")).strip().lower()
        if kind not in KINDS:
            raise ValueError(f"unknown kind {kind!r}")
        out.append({"kind": kind, "where": str(m.get("where", "")).lower(), "draft_says": str(m.get("draft_says", "")),
                    "conversation_says": str(m.get("conversation_says", "")), "worry": str(m.get("worry", "")).lower()})
    return out


def sam_counts():
    """{(encounter_id, method): number of mistake rows you logged}, for every draft you labeled by hand."""
    res = config.RESULTS_DIR
    ids = sorted(load_split(config.EVAL_SPLIT)["encounter_id"])
    counts = {}
    first = load_log(res / "mistake_log.csv")
    for eid in ids:
        counts[(eid, "fewshot")] = int(((first["encounter_id"] == eid) & (first["method"] == "fewshot") & first["kind"].isin(KINDS)).sum())
    for eid in default_basic_ids(ids):
        counts[(eid, "basic")] = int(((first["encounter_id"] == eid) & (first["method"] == "basic") & first["kind"].isin(KINDS)).sum())
    for p in sorted(res.glob("mistake_log_evidence*.csv")):
        ev = load_log(p)
        for eid in sorted(ev["encounter_id"].str.strip().unique()):
            counts[(eid, "evidence")] = int(((ev["encounter_id"].str.strip() == eid) & ev["kind"].isin(KINDS)).sum())
    return counts


def agreement(table):
    """table rows: sam, judge (counts). Draft level: does each say 'has a mistake'?"""
    s, j = table["sam"] > 0, table["judge"] > 0
    return {"both_flag": int((s & j).sum()), "only_you": int((s & ~j).sum()), "only_judge": int((~s & j).sum()),
            "both_clean": int((~s & ~j).sum()), "drafts": len(table)}


def judge_dir():
    d = config.RESULTS_DIR / JUDGE_DIR_NAME
    d.mkdir(parents=True, exist_ok=True)
    return d


def report():
    sam = sam_counts()
    rows, details = [], []
    for (eid, method), n in sorted(sam.items()):
        f = judge_dir() / f"{method}_{eid}.json"
        if not f.exists():
            continue
        items = json.loads(f.read_text())["mistakes"]
        rows.append({"encounter_id": eid, "method": method, "sam": n, "judge": len(items)})
        for m in items:
            details.append({"encounter_id": eid, "method": method, "sam": n, **m})
    if not rows:
        raise SystemExit("No judge results yet. Run: python -m src.ai_judge")
    t = pd.DataFrame(rows)
    a = agreement(t)
    t.to_csv(config.RESULTS_DIR / "ai_judge_vs_labels.csv", index=False)
    print(t.to_string(index=False))
    print(f"\nDrafts compared: {a['drafts']}")
    print(f"Both say it has a mistake: {a['both_flag']}")
    print(f"Only you say it has a mistake: {a['only_you']}   (the judge missed what you found)")
    print(f"Only the judge says it has a mistake: {a['only_judge']}   (read these: the judge may be wrong, or you may have missed one)")
    print(f"Both say it is clean: {a['both_clean']}")
    d = pd.DataFrame(details)
    if not d.empty:
        extra = d[d["sam"] == 0]
        if not extra.empty:
            print("\nThe judge flagged these in drafts where you found no mistake. Check each against the conversation:")
            print(extra[["encounter_id", "method", "kind", "worry", "draft_says", "conversation_says"]].to_string(index=False))
    print("\nYour labels are the reference. This is a small sample, so it shows whether the judge is usable, not how good it is.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--model", default=JUDGE_MODEL)
    args = ap.parse_args()
    if args.report:
        return report()

    ref = load_split(config.EVAL_SPLIT).set_index("encounter_id")
    todo = []
    for (eid, method) in sorted(sam_counts()):
        f = config.OUTPUT_DIR / method / f"{eid}.txt"
        if not f.exists():
            print(f"skip {method} {eid}: draft file missing")
            continue
        todo.append((eid, method, f))
    if args.limit:
        todo = todo[:args.limit]
    if args.dry_run:
        eid, method, f = todo[0]
        print(build_judge_prompt(ref.loc[eid, "dialogue"], f.read_text(), ref.loc[eid, "note"]))
        return

    from dotenv import load_dotenv
    load_dotenv()
    import anthropic
    from src.draft_note import estimate_cost, log_run
    client = anthropic.Anthropic()
    out_dir, total = judge_dir(), 0.0
    for eid, method, f in todo:
        out = out_dir / f"{method}_{eid}.json"
        if out.exists() and not args.force:
            print(f"skip {method} {eid} (already judged)")
            continue
        prompt = build_judge_prompt(ref.loc[eid, "dialogue"], f.read_text(), ref.loc[eid, "note"])
        t0 = time.perf_counter()
        resp = client.messages.create(model=args.model, max_tokens=2000, messages=[{"role": "user", "content": prompt}])
        secs = round(time.perf_counter() - t0, 2)
        text = "".join(b.text for b in resp.content if b.type == "text")
        try:
            items = parse_judge(text)
        except (ValueError, json.JSONDecodeError) as e:
            (out_dir / f"{method}_{eid}.raw.txt").write_text(text)
            print(f"{method} {eid}: could not use the reply ({e}); raw text saved")
            continue
        out.write_text(json.dumps({"encounter_id": eid, "method": method, "model": args.model, "mistakes": items}, indent=2))
        cost = estimate_cost(args.model, resp.usage.input_tokens, resp.usage.output_tokens)
        total += cost
        log_run({"time": dt.datetime.now().isoformat(timespec="seconds"), "method": "judge_" + method, "model": args.model,
                 "temperature": config.TEMPERATURE, "encounter_id": eid, "input_tokens": resp.usage.input_tokens,
                 "output_tokens": resp.usage.output_tokens, "est_cost_usd": round(cost, 5), "seconds": secs,
                 "stop_reason": getattr(resp, "stop_reason", ""), "output_file": str(out.relative_to(config.ROOT))})
        print(f"{method} {eid}: judge found {len(items)}, you found {sam_counts()[(eid, method)]}, about ${cost:.3f}")
    print(f"Run total about ${total:.2f}. Now run: python -m src.ai_judge --report")


if __name__ == "__main__":
    main()
