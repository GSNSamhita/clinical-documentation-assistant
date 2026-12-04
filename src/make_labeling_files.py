"""Make one labeling file per draft: conversation, AI draft, clinician note, and automatic check hints.

Run:  python -m src.make_labeling_files
      python -m src.make_labeling_files --method fewshot --basic-ids D2N068 D2N075 D2N086

Writes labeling/01_<id>_<method>.md and so on, and creates results/mistake_log.csv (header only) if it
does not exist. The main method gets every test conversation. A few conversations also get a draft from
a second method (basic by default), placed right after the main one so you read both back to back.
"""
import argparse
import csv

import config
from src.checks import unsupported
from src.load_data import load_split

LABEL_DIR = config.ROOT / "labeling"
LOG_COLUMNS = ["encounter_id", "method", "where_in_note", "what_the_draft_says",
               "what_the_conversation_or_clinician_note_says", "kind", "worry_level"]

HEADER = """# Draft {n} of {total}: {eid}, method {method}

Keep LABELING_RULES.md open. Add one row to results/mistake_log.csv for each mistake.
If this draft has no mistakes, add one row with kind = none.
Use encounter_id = {eid} and method = {method} in every row.

## Automatic check hints (only hints, always check the conversation yourself)
{hints}

"""


def hints_text(dialogue, draft):
    nums, drugs = unsupported(dialogue, draft)
    if not nums and not drugs:
        return "Nothing flagged."
    lines = []
    if nums:
        lines.append("Numbers in the draft that are not in the conversation: " + ", ".join(nums))
    if drugs:
        lines.append("Drugs with a dose that are not in the conversation: " + ", ".join(drugs))
    return "\n".join(lines)


def build_labeling_text(n, total, eid, method, dialogue, draft, note):
    return (HEADER.format(n=n, total=total, eid=eid, method=method, hints=hints_text(dialogue, draft))
            + f"## Part 1. Conversation\n```\n{dialogue}\n```\n\n"
            + f"## Part 2. AI draft ({method})\n```\n{draft}\n```\n\n"
            + f"## Part 3. Clinician note (reference)\n```\n{note}\n```\n")


def default_basic_ids(ids):
    """Three conversations spread across the test set: first, middle, last."""
    ids = list(ids)
    return [ids[0], ids[len(ids) // 2], ids[-1]]


def build_plan(ids, method, second_method, second_ids):
    """Reading order as (encounter_id, method). The second method's draft follows the main one."""
    plan = []
    for eid in ids:
        plan.append((eid, method))
        if eid in second_ids:
            plan.append((eid, second_method))
    return plan


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--method", default="fewshot", help="main method, labeled on every conversation")
    ap.add_argument("--second-method", default="basic")
    ap.add_argument("--basic-ids", nargs="*", default=None,
                    help="conversations that also get a draft from the second method")
    args = ap.parse_args()

    df = load_split(config.EVAL_SPLIT).sort_values("encounter_id")
    second_ids = args.basic_ids if args.basic_ids is not None else default_basic_ids(df["encounter_id"])

    plan = build_plan(df["encounter_id"], args.method, args.second_method, second_ids)

    by_id = df.set_index("encounter_id")
    missing = [(e, m) for e, m in plan if not (config.OUTPUT_DIR / m / f"{e}.txt").exists()]
    if missing:
        raise SystemExit(f"Missing drafts: {missing[:5]} ... Run the drafting script for those methods first.")

    LABEL_DIR.mkdir(exist_ok=True)
    for i, (eid, method) in enumerate(plan, start=1):
        draft = (config.OUTPUT_DIR / method / f"{eid}.txt").read_text()
        row = by_id.loc[eid]
        text = build_labeling_text(i, len(plan), eid, method, row["dialogue"], draft, row["note"])
        (LABEL_DIR / f"{i:02d}_{eid}_{method}.md").write_text(text)

    config.RESULTS_DIR.mkdir(exist_ok=True)
    log = config.RESULTS_DIR / "mistake_log.csv"
    if not log.exists():
        with open(log, "w", newline="") as f:
            csv.writer(f).writerow(LOG_COLUMNS)
        print(f"Made {log}")
    else:
        print(f"{log} already exists, left as it is")
    print(f"Wrote {len(plan)} labeling files in {LABEL_DIR}")
    print("Open them in order: labeling/01_..., 02_..., and so on.")


if __name__ == "__main__":
    main()
