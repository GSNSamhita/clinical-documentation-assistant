"""Before and after: mistakes the earlier methods made versus the evidence method, per conversation.

Run:  python -m src.compare_evidence
Reads results/mistake_log.csv (first labeling) and results/mistake_log_evidence.csv (your labels of the
evidence drafts). Writes results/evidence_vs_earlier.csv.
"n/a" means that method's draft for that conversation was never labeled, so no number is claimed.
A draft with kind "none" counts as labeled with 0 mistakes.
"""
import pandas as pd

import config
from src.count_mistakes import KINDS, load_log, per_draft_counts


def compare(first, evid):
    a = per_draft_counts(first).set_index(["encounter_id", "method"])["total"]
    b = per_draft_counts(evid).set_index(["encounter_id", "method"])["total"]
    rows = []
    for eid in sorted(evid["encounter_id"].unique()):
        row = {"encounter_id": eid}
        for m in ("basic", "fewshot"):
            row[m] = int(a[(eid, m)]) if (eid, m) in a.index else "n/a"
        row["evidence"] = int(b[(eid, "evidence")]) if (eid, "evidence") in b.index else "n/a"
        rows.append(row)
    return pd.DataFrame(rows)


def main():
    first_path = config.RESULTS_DIR / "mistake_log.csv"
    evid_path = config.RESULTS_DIR / "mistake_log_evidence.csv"
    if not evid_path.exists():
        raise SystemExit("No results/mistake_log_evidence.csv yet. Label the evidence drafts and save the download there.")
    first, evid = load_log(first_path), load_log(evid_path)
    for extra in sorted(config.RESULTS_DIR.glob("mistake_log_evidence_*.csv")):
        more = load_log(extra)
        print(f"Also found {extra.name}: {more['encounter_id'].str.strip().nunique()} conversations.")
        evid = pd.concat([evid, more], ignore_index=True)
    bad = evid[~evid["kind"].isin(KINDS + ["none"])]
    if not bad.empty:
        print("These evidence rows have a kind that is not made_up, missed, wrong or none. Fix them:")
        print(bad[["encounter_id", "method", "kind"]].to_string(index=False))
    evid = evid[evid["kind"].isin(KINDS + ["none"])]
    evid = evid.assign(method="evidence")
    table = compare(first, evid)
    print("\nMistakes per conversation (labeled drafts only, n/a = not labeled):")
    print(table.to_string(index=False))
    m = evid[evid["kind"].isin(KINDS)]
    print(f"\nEvidence drafts labeled: {evid['encounter_id'].nunique()}, mistakes: {len(m)}")
    if not m.empty:
        print(m[["encounter_id", "where_in_note", "kind", "worry_level"]].to_string(index=False))
    table.to_csv(config.RESULTS_DIR / "evidence_vs_earlier.csv", index=False)
    print("\nWrote results/evidence_vs_earlier.csv")
    print("These are the conversations where earlier methods made mistakes, so this shows whether version 2 fixed them. It is not an error rate.")


if __name__ == "__main__":
    main()
