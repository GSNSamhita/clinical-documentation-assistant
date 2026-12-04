"""Slice analysis: do the methods behave differently on short, medium and long conversations?

Run:  python -m src.slice_analysis          (add --dev for the practice set)
Reads results/scores_per_conversation.csv (made by python -m src.score). Splits the conversations into three
groups by length (number of words in the conversation) and averages ROUGE-1 per method in each group.
Writes results/slice_analysis.csv and results/slice_analysis.png.
With 20 conversations each group has only 6 or 7, so this shows a trend to look at, not a finding.
"""
import argparse

import pandas as pd

import config
from src.load_data import load_split


def length_groups(df_conv):
    """df_conv has encounter_id and dialogue. Returns a Series: short, medium or long by word count terciles."""
    words = df_conv.set_index("encounter_id")["dialogue"].str.split().str.len()
    ranks = words.rank(method="first")
    n = len(words)
    labels = pd.cut(ranks, bins=[0, n / 3, 2 * n / 3, n], labels=["short", "medium", "long"])
    return labels.astype(str), words


def slice_table(per, groups, metric="full_rouge1"):
    d = per.assign(group=per["encounter_id"].map(groups))
    t = d.pivot_table(index="method", columns="group", values=metric, aggfunc="mean")
    t = t[[c for c in ["short", "medium", "long"] if c in t.columns]]
    counts = d.drop_duplicates("encounter_id").groupby("group").size()
    return t, counts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev", action="store_true")
    args = ap.parse_args()
    if args.dev:
        from src import devset
        devset.activate()
    per = pd.read_csv(config.RESULTS_DIR / "scores_per_conversation.csv")
    conv = load_split(config.EVAL_SPLIT)
    conv = conv[conv["encounter_id"].isin(per["encounter_id"])]
    groups, words = length_groups(conv)
    table, counts = slice_table(per, groups)
    print("Conversations per length group:", dict(counts))
    print(f"Word counts: shortest {int(words.min())}, longest {int(words.max())}, middle {int(words.median())}")
    print("\nMean ROUGE-1 by conversation length:")
    print(table.round(3).to_string())
    out = table.reset_index()
    out.to_csv(config.RESULTS_DIR / "slice_analysis.csv", index=False)
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        ax = table.T.plot(marker="o", figsize=(6, 4))
        ax.set_ylabel("Mean ROUGE-1")
        ax.set_xlabel("Conversation length group")
        ax.set_title("ROUGE-1 by conversation length")
        plt.tight_layout()
        plt.savefig(config.RESULTS_DIR / "slice_analysis.png", dpi=200)
        print("\nSaved results/slice_analysis.csv and results/slice_analysis.png")
    except Exception as e:                                  # chart is optional
        print("\nSaved results/slice_analysis.csv (chart skipped:", e, ")")
    print("Each group has only a few conversations. Treat this as a trend to look at, not a finding.")


if __name__ == "__main__":
    main()
