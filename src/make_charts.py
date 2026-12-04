"""Bar charts of the scores. Run after src.score.
  python -m src.make_charts                       # means by method
  python -m src.make_charts --per-conversation    # also one chart with a point per conversation
"""
import argparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

import config

LABELS = {"rule_based": "Rule based", "basic": "Basic prompt", "fewshot": "Two example prompt",
          "evidence": "Evidence quotes (v2)"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-conversation", action="store_true")
    ap.add_argument("--dev", action="store_true", help="charts for the practice set")
    args = ap.parse_args()
    if args.dev:
        from src import devset
        devset.activate()

    summary = pd.read_csv(config.RESULTS_DIR / "scores_summary.csv", index_col="method")
    cols = [c for c in ("full_rouge1", "full_rouge2", "full_rougeL", "full_bertscore_f1") if c in summary.columns]
    names = {"full_rouge1": "ROUGE-1", "full_rouge2": "ROUGE-2", "full_rougeL": "ROUGE-L", "full_bertscore_f1": "BERTScore F1"}
    ax = summary[cols].rename(columns=names).rename(index=LABELS).plot(kind="bar", figsize=(8, 4.5), rot=0)
    ax.set_ylabel("Score (0 to 1, higher is more similar)")
    ax.set_title("Draft notes vs clinician notes, 20 conversations")
    ax.set_ylim(0, 1)
    plt.tight_layout()
    plt.savefig(config.RESULTS_DIR / "scores_by_method.png", dpi=200)
    print("Saved results/scores_by_method.png")

    if args.per_conversation:
        per = pd.read_csv(config.RESULTS_DIR / "scores_per_conversation.csv")
        fig, ax = plt.subplots(figsize=(8, 4.5))
        methods = sorted(per["method"].unique())
        for i, method in enumerate(methods):
            g = per[per["method"] == method]
            ax.scatter([i] * len(g), g["full_rouge1"], alpha=0.7)
        ax.set_xticks(range(len(methods)))
        ax.set_xticklabels([LABELS.get(m, m) for m in methods])
        ax.set_ylabel("ROUGE-1 per conversation")
        ax.set_title("Spread across conversations")
        plt.tight_layout()
        plt.savefig(config.RESULTS_DIR / "scores_per_conversation.png", dpi=200)
        print("Saved results/scores_per_conversation.png")


if __name__ == "__main__":
    main()
