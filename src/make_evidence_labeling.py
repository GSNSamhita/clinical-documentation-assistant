"""Labeling page for the evidence (version 2) drafts of the conversations where earlier methods made mistakes.

Run:  python -m src.make_evidence_labeling --from-log
      python -m src.make_evidence_labeling --ids D2N068 D2N078
Then open labeling/labeling_evidence.html in your browser.

--from-log reads results/mistake_log.csv and picks every conversation where the basic or fewshot draft
had at least one mistake (made_up, missed or wrong). These are the hard cases, so the result says whether
version 2 fixed them. It is NOT an error rate for version 2 on all conversations.
The page saves under its own key, so it never mixes with the first labeling page.
Download the file from the page and save it as results/mistake_log_evidence.csv.
"""
import argparse

import pandas as pd

import config
from src import make_labeling_app as app
from src.load_data import load_split
from src.make_labeling_files import hints_text

OUT = config.ROOT / "labeling" / "labeling_evidence.html"
RANDOM_SEED = 601
KINDS = ["made_up", "missed", "wrong"]


def ids_from_log(path=None):
    path = path or config.RESULTS_DIR / "mistake_log.csv"
    df = pd.read_csv(path).fillna("")
    for c in ("encounter_id", "method", "kind"):
        df[c] = df[c].astype(str).str.strip()
    df["kind"] = df["kind"].str.lower()
    hit = df[df["kind"].isin(KINDS) & df["method"].isin(["basic", "fewshot"])]
    return sorted(hit["encounter_id"].unique())


def random_ids(n, exclude, seed=RANDOM_SEED):
    """n test conversations picked at random (fixed seed, so it can be repeated), not in exclude."""
    import random
    pool = sorted(set(load_split(config.EVAL_SPLIT)["encounter_id"]) - set(exclude))
    return sorted(random.Random(seed).sample(pool, min(n, len(pool))))


def build_items(ids, method="evidence"):
    df = load_split(config.EVAL_SPLIT).set_index("encounter_id")
    items = []
    for n, eid in enumerate(ids, start=1):
        f = config.OUTPUT_DIR / method / f"{eid}.txt"
        if not f.exists():
            raise SystemExit(f"Missing draft {f}. Run: python -m src.draft_note --method {method}")
        if eid not in df.index:
            raise SystemExit(f"{eid} is not one of the test conversations.")
        draft = f.read_text()
        row = df.loc[eid]
        items.append({"n": n, "eid": eid, "method": method, "hints": hints_text(row["dialogue"], draft),
                      "dialogue": row["dialogue"], "draft": draft, "note": row["note"]})
    return items


def render_page(items, tag=""):
    """tag "" gives the hard cases page; tag "random" gives the random page (own storage key and file name)."""
    suffix = f"_{tag}" if tag else ""
    page = app.render_page(items)
    page = page.replace('"labeling_state_v1"', f'"labeling_state_evidence{suffix}_v1"')
    page = page.replace('a.download = "mistake_log.csv"', f'a.download = "mistake_log_evidence{suffix}.csv"')
    page = page.replace("Download mistake_log.csv", f"Download mistake_log_evidence{suffix}.csv")
    return page


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", nargs="*", default=None)
    ap.add_argument("--from-log", action="store_true")
    ap.add_argument("--tag", default="", help="name for a separate page and file, e.g. --ids D2N069 --tag tenth")
    ap.add_argument("--random", type=int, default=0,
                    help="N conversations picked at random (fixed seed) from those NOT already in the hard cases page")
    args = ap.parse_args()
    tag = args.tag
    if args.random:
        ids = random_ids(args.random, ids_from_log())
        tag = args.tag or "random"
    else:
        ids = args.ids if args.ids else (ids_from_log() if args.from_log else [])
    if not ids:
        raise SystemExit("Give --from-log, --random 5 or --ids D2N068 ...")
    items = build_items(ids)
    out = OUT if not tag else OUT.with_name(f"labeling_evidence_{tag}.html")
    out.parent.mkdir(exist_ok=True)
    out.write_text(render_page(items, tag))
    print("Conversations:", ", ".join(ids))
    print(f"Wrote {out} with {len(items)} evidence drafts.")
    print(f"Open it with:  open labeling/{out.name}")
    print(f"Save the download as results/mistake_log_evidence{'_' + tag if tag else ''}.csv")


if __name__ == "__main__":
    main()
