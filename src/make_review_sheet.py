"""Make a review sheet for doctors from a real draft: transcript, AI draft, clinician note, three questions.

Run:  python -m src.make_review_sheet --method fewshot --id D2N068
Writes results/review_sheet_<id>.md. Send that file to a doctor (it contains no real patient information).
"""
import argparse

import config
from src.load_data import load_split

HEADER = """# Clinician review sheet: one conversation, one draft note

Source: ACI-Bench (Yim et al., 2023, Scientific Data), conversation {eid}. Data licensed CC BY 4.0.
The conversation is role played and contains no real patient information.

The draft note below was written by an AI system from the transcript only.

Note on the transcript: speaker labels are unreliable in places. Some of the patient's statements may be tagged
[doctor] and some of the doctor's lines [patient]. This comes from the dataset, not from the draft note.
Please judge the draft on the clinical content.

## Questions for you
1. Would you sign this note after editing it? (yes or no)
2. What did you have to fix?
3. Did it miss or invent anything that worries you?

"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--method", default="fewshot")
    ap.add_argument("--id", default=None, help="encounter id, default is the first eval conversation")
    args = ap.parse_args()

    df = load_split(config.EVAL_SPLIT)
    row = df[df["encounter_id"] == args.id].iloc[0] if args.id else df.iloc[0]
    eid = row["encounter_id"]
    draft_path = config.OUTPUT_DIR / args.method / f"{eid}.txt"
    if not draft_path.exists():
        raise SystemExit(f"No draft at {draft_path}. Run the drafting script for '{args.method}' first.")
    text = (HEADER.format(eid=eid)
            + f"## 1. Transcript\n```\n{row['dialogue']}\n```\n\n"
            + f"## 2. Draft note (AI)\n```\n{draft_path.read_text()}\n```\n\n"
            + f"## 3. Reference note (written by a clinician)\n```\n{row['note']}\n```\n")
    config.RESULTS_DIR.mkdir(exist_ok=True)
    out = config.RESULTS_DIR / f"review_sheet_{eid}.md"
    out.write_text(text)
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
