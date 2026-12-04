"""Count the mistakes you labeled.

Run:  python -m src.count_mistakes
Reads results/mistake_log.csv. Prints counts by method, kind, worry level and section, and which drafts
were fully labeled. If results/mistake_log_recheck.csv exists, it also compares your second pass to your first.
Writes results/mistake_counts.csv.
"""
import pandas as pd

import config

KINDS = ["made_up", "missed", "wrong"]


def load_log(path):
    df = pd.read_csv(path).fillna("")
    for c in ("kind", "worry_level", "where_in_note", "method"):
        df[c] = df[c].astype(str).str.strip().str.lower()
    return df


def per_draft_counts(df):
    """One row per (encounter_id, method) with the number of mistakes of each kind."""
    rows = []
    for (eid, method), g in df.groupby(["encounter_id", "method"]):
        row = {"encounter_id": eid, "method": method}
        for k in KINDS:
            row[k] = int((g["kind"] == k).sum())
        row["total"] = sum(row[k] for k in KINDS)
        row["high_worry"] = int(((g["kind"].isin(KINDS)) & (g["worry_level"] == "high")).sum())
        rows.append(row)
    return pd.DataFrame(rows)


def summarize(df):
    d = per_draft_counts(df)
    if d.empty:
        return d
    g = d.groupby("method")
    out = g[["made_up", "missed", "wrong", "total", "high_worry"]].sum()
    out.insert(0, "drafts_labeled", g.size())
    out["mistakes_per_draft"] = (out["total"] / out["drafts_labeled"]).round(2)
    return out


def compare_recheck(first, second):
    """For drafts labeled twice, compare the number of mistakes of each kind."""
    a = per_draft_counts(first).set_index(["encounter_id", "method"])
    b = per_draft_counts(second).set_index(["encounter_id", "method"])
    both = a.index.intersection(b.index)
    rows = []
    for key in both:
        rows.append({"encounter_id": key[0], "method": key[1],
                     "first_total": int(a.loc[key, "total"]), "second_total": int(b.loc[key, "total"]),
                     "same_counts_by_kind": all(a.loc[key, k] == b.loc[key, k] for k in KINDS)})
    return pd.DataFrame(rows)


def main():
    path = config.RESULTS_DIR / "mistake_log.csv"
    if not path.exists():
        raise SystemExit("No results/mistake_log.csv yet. Run: python -m src.make_labeling_files")
    df = load_log(path)
    if df.empty:
        raise SystemExit("mistake_log.csv has no rows yet.")
    bad = df[~df["kind"].isin(KINDS + ["none"])]
    if not bad.empty:
        print("These rows have a kind that is not made_up, missed, wrong or none. Fix them:")
        print(bad[["encounter_id", "method", "kind"]].to_string(index=False))
    df = df[df["kind"].isin(KINDS + ["none"])]

    print("\nMistakes by method (counts of rows you logged):")
    summary = summarize(df)
    print(summary.to_string())

    mistakes = df[df["kind"].isin(KINDS)]
    if not mistakes.empty:
        print("\nBy worry level:")
        print(pd.crosstab(mistakes["method"], mistakes["worry_level"]).to_string())
        print("\nBy section:")
        print(pd.crosstab(mistakes["method"], mistakes["where_in_note"]).to_string())
        print("\nMost common kind overall:", mistakes["kind"].value_counts().idxmax(),
              dict(mistakes["kind"].value_counts()))

    config.RESULTS_DIR.mkdir(exist_ok=True)
    per_draft_counts(df).to_csv(config.RESULTS_DIR / "mistake_counts.csv", index=False)
    print("\nWrote results/mistake_counts.csv")

    recheck = config.RESULTS_DIR / "mistake_log_recheck.csv"
    if recheck.exists():
        r = load_log(recheck)
        r = r[r["kind"].isin(KINDS + ["none"])]
        cmp = compare_recheck(df, r)
        print("\nRecheck, first pass against second pass:")
        print(cmp.to_string(index=False) if not cmp.empty else "No drafts appear in both files yet.")
    print("\nA small number of drafts shows the kinds of mistakes, not a reliable error rate.")


if __name__ == "__main__":
    main()
