"""Show each automatic fact check flag next to the sentence in the draft, so you can judge it fast.

Run:  python -m src.show_flags --method evidence
For every flagged number or drug, it prints the draft sentence that contains it and up to 3 conversation lines
that mention the same number (as a digit or as a word). Then you decide: real mistake, or a false alarm
(spoken number, unit, list number, clinical wording).
Nothing is written. A real mistake should go in your mistake log like the others.
"""
import argparse
import re

import config
from src.checks import WORD_NUMBERS, unsupported
from src.load_data import load_split

NUM_WORDS = {v: k for k, v in WORD_NUMBERS.items()}


def sentences_with(draft, token):
    parts = re.split(r"(?<=[.!?])\s+|\n+", draft)
    pat = re.compile(rf"(?<![\w.]){re.escape(token)}(?![\w])", re.IGNORECASE)
    return [p.strip() for p in parts if pat.search(p)]


def spoken_forms(token):
    """Other ways a number can be said: 'ten' for 10, 'eight hundred' for 800, 'fifty' for 50."""
    forms = [token]
    if token in NUM_WORDS:
        forms.append(NUM_WORDS[token])
    if token.isdigit():
        n = int(token)
        if 100 <= n < 1000 and n % 100 == 0 and str(n // 100) in NUM_WORDS:
            forms.append(NUM_WORDS[str(n // 100)] + " hundred")
        if 1000 <= n < 10000 and n % 1000 == 0 and str(n // 1000) in NUM_WORDS:
            forms.append(NUM_WORDS[str(n // 1000)] + " thousand")
    return forms


def convo_lines(dialogue, token, limit=3):
    words = spoken_forms(token)
    pat = re.compile(r"\b(" + "|".join(re.escape(w) for w in words) + r")\b", re.IGNORECASE)
    lines = [l.strip() for l in re.split(r"(?=\[(?:doctor|patient|patient_guest)\])", dialogue) if pat.search(l)]
    return [l[:170] for l in lines[:limit]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--method", default="evidence")
    args = ap.parse_args()
    ref = load_split(config.EVAL_SPLIT).set_index("encounter_id")
    folder = config.OUTPUT_DIR / args.method
    total = 0
    for f in sorted(folder.glob("*.txt")):
        eid = f.stem
        draft = f.read_text()
        nums, drugs = unsupported(ref.loc[eid, "dialogue"], draft)
        if not (nums or drugs):
            continue
        print(f"\n=== {eid} ===")
        for tok in nums + drugs:
            total += 1
            print(f"  FLAG {tok}")
            for s in sentences_with(draft, tok)[:2]:
                print(f"     draft: {s}")
            for l in convo_lines(ref.loc[eid, "dialogue"], tok):
                print(f"     said:  {l}")
    print(f"\nFlags shown: {total}")


if __name__ == "__main__":
    main()
