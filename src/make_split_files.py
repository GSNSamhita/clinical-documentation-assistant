"""Split each draft into separate files so you can open them side by side in VS Code.

Run:  python -m src.make_split_files
Writes labeling_split/<NN>_<id>_<method>/ with four files:
  1_conversation.txt   2_ai_draft.md   3_clinician_note.txt   0_hints.txt
The numbering matches labeling/<NN>_... so draft 1 here is draft 1 there.
"""
import argparse
import shutil

import config
from src.make_labeling_app import build_items

SPLIT_DIR = config.ROOT / "labeling_split"


def write_split(items, out_dir=SPLIT_DIR):
    out_dir.mkdir(exist_ok=True)
    for it in items:
        d = out_dir / f"{it['n']:02d}_{it['eid']}_{it['method']}"
        d.mkdir(exist_ok=True)
        (d / "1_conversation.txt").write_text(it["dialogue"].strip() + "\n")
        (d / "2_ai_draft.md").write_text(it["draft"].strip() + "\n")
        (d / "3_clinician_note.txt").write_text(it["note"].strip() + "\n")
        (d / "0_hints.txt").write_text(
            f"Draft {it['n']}: {it['eid']}, method {it['method']}\n\n"
            "Automatic hints (only hints, always check the conversation yourself):\n"
            f"{it['hints']}\n")
    return len(items)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--method", default="fewshot")
    ap.add_argument("--second-method", default="basic")
    ap.add_argument("--basic-ids", nargs="*", default=None)
    args = ap.parse_args()
    n = write_split(build_items(args.method, args.second_method, args.basic_ids))
    print(f"Wrote {n} folders in {SPLIT_DIR}")
    print("Open labeling_split/01_... in VS Code and click the files inside.")


if __name__ == "__main__":
    main()
