"""Cheap automatic check for made up facts. No AI.

ROUGE and BERTScore cannot see a wrong dose. This flags numbers and dose amounts in a draft that never
appear in the conversation, plus drug-like words that are followed by a dose and never appear either.
It misses a lot (a wrong word with no number is invisible) and over flags spoken numbers
("ten milligrams" vs "10 mg"), so treat each flag as something to look at, not as proof.
Run:  python -m src.checks            # all methods
"""
import re

import pandas as pd

import config
from src.load_data import load_split

WORD_NUMBERS = {
    "one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7",
    "eight": "8", "nine": "9", "ten": "10", "eleven": "11", "twelve": "12", "fifteen": "15",
    "twenty": "20", "thirty": "30", "forty": "40", "fifty": "50", "hundred": "100",
}
NUM_RE = re.compile(r"\b\d+(?:\.\d+)?\b")
DRUG_DOSE_RE = re.compile(r"\b([A-Za-z]{4,})\s+\d+(?:\.\d+)?\s*(?:mg|mcg|g|units|ml)\b", re.IGNORECASE)


def numbers_in(text):
    t = text.lower()
    found = set(NUM_RE.findall(t))
    for w, n in WORD_NUMBERS.items():
        if re.search(rf"\b{w}\b", t):
            found.add(n)
    return found


def unsupported(dialogue, draft):
    """Returns (numbers in draft not in conversation, drugs with doses not in conversation)."""
    nums = numbers_in(draft) - numbers_in(dialogue)
    d = dialogue.lower()
    drugs = {m.group(1).lower() for m in DRUG_DOSE_RE.finditer(draft)}
    drugs = {x for x in drugs if x not in d}
    return sorted(nums, key=lambda x: float(x)), sorted(drugs)


def main():
    import sys
    if "--dev" in sys.argv:
        from src import devset
        devset.activate()
    ref = load_split(config.EVAL_SPLIT).set_index("encounter_id")
    rows = []
    for folder in sorted(config.OUTPUT_DIR.glob("*")):
        if not folder.is_dir() or folder.name.endswith("_debug"):
            continue
        for f in sorted(folder.glob("*.txt")):
            eid = f.stem
            if eid not in ref.index:
                continue
            nums, drugs = unsupported(ref.loc[eid, "dialogue"], f.read_text())
            rows.append({"method": folder.name, "encounter_id": eid,
                         "unsupported_numbers": " ".join(nums), "unsupported_drugs": " ".join(drugs),
                         "n_flags": len(nums) + len(drugs)})
    df = pd.DataFrame(rows)
    if df.empty:
        raise SystemExit("No notes found in outputs/. Run the drafting scripts first.")
    config.RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(config.RESULTS_DIR / "fact_check_flags.csv", index=False)
    print(df.groupby("method")["n_flags"].agg(["count", "sum", "mean"]).round(2).to_string())
    print("Details: results/fact_check_flags.csv  (open each flag and check the conversation)")


if __name__ == "__main__":
    main()
