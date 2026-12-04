"""Source pointer check: does the quote behind each sentence really appear in the conversation?

Run:  python -m src.check_sources                 # the evidence method
      python -m src.check_sources --dev
A sentence whose quote is not found is a possible unsupported claim. It is a hint to read that sentence,
not proof of a mistake (the model may have shortened or reworded the quote).
Writes results/source_check.csv (one row per draft) and results/source_check_unverified.csv (the sentences to read).
"""
import argparse
import json

import pandas as pd

import config
from src import evidence
from src.load_data import load_split


def check_folder(folder, split):
    ref = load_split(split).set_index("encounter_id")
    json_dir = evidence.JSON_DIR / folder
    per_draft, unverified = [], []
    for f in sorted(json_dir.glob("*.json")):
        eid = f.stem
        if eid not in ref.index:
            continue
        parsed = json.loads(f.read_text())
        checked = evidence.check_sentences(parsed, ref.loc[eid, "dialogue"])
        n = len(checked)
        ok = sum(1 for s in checked if s["verified"])
        per_draft.append({"folder": folder, "encounter_id": eid, "sentences": n, "verified": ok,
                          "unverified": n - ok, "pct_verified": round(100 * ok / n, 1) if n else 0.0,
                          "not_stated_items": len(parsed.get("not_stated", []))})
        for s in checked:
            if not s["verified"]:
                unverified.append({"folder": folder, "encounter_id": eid, "section": s["section"],
                                   "sentence": s["text"], "quote": s["quote"]})
    return pd.DataFrame(per_draft), pd.DataFrame(unverified)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--folder", default="evidence")
    ap.add_argument("--dev", action="store_true", help="check the practice set (evidence_json_dev/)")
    args = ap.parse_args()
    if args.dev:
        from src import devset
        devset.activate()
    args.split = config.EVAL_SPLIT      # after activate(), this is the training split for the practice set
    per, unv = check_folder(args.folder, args.split)
    if per.empty:
        raise SystemExit(f"No JSON files in {evidence.JSON_DIR / args.folder}. Run: python -m src.draft_note --method evidence")
    config.RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    per.to_csv(config.RESULTS_DIR / "source_check.csv", index=False)
    unv.to_csv(config.RESULTS_DIR / "source_check_unverified.csv", index=False)
    total, ok = int(per["sentences"].sum()), int(per["verified"].sum())
    print(f"Drafts checked: {len(per)}")
    print(f"Sentences: {total}, with a quote found in the conversation: {ok} ({100 * ok / total:.1f}%)")
    print(f"Sentences to read yourself: {total - ok}  (see results/source_check_unverified.csv)")
    print(per[["encounter_id", "sentences", "verified", "unverified", "pct_verified"]].to_string(index=False))


if __name__ == "__main__":
    main()
