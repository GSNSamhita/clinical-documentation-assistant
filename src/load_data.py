"""Load ACI-Bench and print a short summary of it.

The data is already in data/aci-bench/. If you ever need it again:
  git clone https://github.com/wyim/aci-bench data/aci-bench
Run:   python -m src.load_data
"""
import re
from collections import Counter

import pandas as pd

import config
from src.sections import split_reference_note, has_separate_a_and_p


def load_split(name):
    """name is 'train', 'valid' or one of the test files. Returns a DataFrame."""
    path = config.ACI_DIR / f"{name}.csv"
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found. The path must be data/aci-bench/data/challenge_data/{name}.csv "
            "inside the project folder."
        )
    df = pd.read_csv(path)
    df["dialogue"] = df["dialogue"].fillna("").astype(str)
    df["note"] = df["note"].fillna("").astype(str)
    return df


def words(text):
    return len(text.split())


def check_split(df):
    """Cleaning checks. Returns a list of problems (empty list = fine)."""
    problems = []
    for _, row in df.iterrows():
        if not row["dialogue"].strip():
            problems.append(f"{row['encounter_id']}: empty dialogue")
        if not row["note"].strip():
            problems.append(f"{row['encounter_id']}: empty note")
        if "[doctor]" not in row["dialogue"] and "[patient]" not in row["dialogue"]:
            problems.append(f"{row['encounter_id']}: no speaker labels found")
    return problems


def summarize(names=("train", "valid")):
    rows = []
    heading_counts = Counter()
    for name in names:
        df = load_split(name)
        for note in df["note"]:
            for line in note.splitlines():
                s = line.strip()
                if s and s == s.upper() and re.search("[A-Z]", s) and len(s) < 60 and not s.endswith("."):
                    heading_counts[s] += 1
        parts = [split_reference_note(n) for n in df["note"]]
        rows.append({
            "split": name,
            "conversations": len(df),
            "avg_dialogue_words": round(df["dialogue"].map(words).mean()),
            "avg_note_words": round(df["note"].map(words).mean()),
            "max_dialogue_words": int(df["dialogue"].map(words).max()),
            "notes_with_separate_A_and_P": sum(has_separate_a_and_p(p) for p in parts),
            "problems_found": len(check_split(df)),
        })
    return pd.DataFrame(rows), heading_counts


if __name__ == "__main__":
    table, headings = summarize()
    print(table.to_string(index=False))
    print("\nMost common note headings:")
    for h, n in headings.most_common(12):
        print(f"  {n:3d}  {h}")
    config.RESULTS_DIR.mkdir(exist_ok=True)
    table.to_csv(config.RESULTS_DIR / "data_summary.csv", index=False)
    print(f"\nSaved {config.RESULTS_DIR / 'data_summary.csv'}")
