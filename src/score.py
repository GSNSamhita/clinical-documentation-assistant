"""Score every method against the clinician notes.

Run:  python -m src.score                 # ROUGE only (fast)
      python -m src.score --bertscore     # adds BERTScore (slow the first time: downloads a model, needs PyTorch)
Looks for notes in outputs/<method>/<encounter_id>.txt for every method folder.
Writes results/scores_per_conversation.csv and results/scores_summary.csv.
Scores are word overlap (ROUGE) and meaning similarity (BERTScore). Neither catches a wrong fact.
"""
import argparse
import re

import pandas as pd

import config
from src.load_data import load_split
from src.sections import split_reference_note, split_generated_note, three_parts


def find_methods():
    """Every folder in outputs/ is a method (so a new prompt version shows up without code changes).
    Debug runs are left out."""
    if not config.OUTPUT_DIR.exists():
        return []
    return sorted(p.name for p in config.OUTPUT_DIR.iterdir() if p.is_dir() and not p.name.endswith("_debug"))


def make_rouge():
    """Return f(reference, candidate) -> {'rouge1','rouge2','rougeL'} F1 scores.
    Uses Google's rouge-score if installed, otherwise a built in version (numbers differ a little)."""
    try:
        from rouge_score import rouge_scorer
        sc = rouge_scorer.RougeScorer(["rouge1", "rouge2", "rougeL"], use_stemmer=True)

        def f(ref, cand):
            s = sc.score(ref, cand)
            return {k: s[k].fmeasure for k in ("rouge1", "rouge2", "rougeL")}
        return f, "rouge-score"
    except ImportError:
        return simple_rouge, "built in simple ROUGE (no stemming; numbers differ slightly from rouge-score)"


def tokens(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def ngram_f1(ref, cand, n):
    from collections import Counter
    r = Counter(zip(*[ref[i:] for i in range(n)]))
    c = Counter(zip(*[cand[i:] for i in range(n)]))
    overlap = sum((r & c).values())
    return f1(overlap, sum(c.values()), sum(r.values()))


def f1(overlap, n_cand, n_ref):
    if not overlap:
        return 0.0
    p, r = overlap / n_cand, overlap / n_ref
    return 2 * p * r / (p + r)


def lcs_length(a, b):
    prev = [0] * (len(b) + 1)
    for x in a:
        cur = [0]
        for j, y in enumerate(b, 1):
            cur.append(prev[j - 1] + 1 if x == y else max(prev[j], cur[j - 1]))
        prev = cur
    return prev[-1]


def simple_rouge(ref, cand):
    r, c = tokens(ref), tokens(cand)
    if not r or not c:
        return {"rouge1": 0.0, "rouge2": 0.0, "rougeL": 0.0}
    return {"rouge1": ngram_f1(r, c, 1), "rouge2": ngram_f1(r, c, 2),
            "rougeL": f1(lcs_length(r, c), len(c), len(r))}


def bootstrap_ci(per, col, n=2000, seed=0):
    """95% interval for the mean of a score, from resampling the conversations. With 20 conversations
    the interval is wide, so a small gap between methods may be noise."""
    import random
    rng = random.Random(seed)
    out = {}
    for method, g in per.groupby("method"):
        vals = g[col].tolist()
        means = sorted(sum(rng.choices(vals, k=len(vals))) / len(vals) for _ in range(n))
        out[method] = (means[int(0.025 * n)], means[int(0.975 * n)])
    return out


def bertscore_f1(refs, cands):
    from bert_score import score
    _, _, f1_ = score(cands, refs, lang="en", verbose=False)
    return [float(x) for x in f1_]


def collect_rows(rouge):
    ref_df = load_split(config.EVAL_SPLIT)
    rows = []
    for method in find_methods():
        folder = config.OUTPUT_DIR / method
        for _, r in ref_df.iterrows():
            path = folder / f"{r['encounter_id']}.txt"
            if not path.exists():
                continue
            cand = path.read_text()
            ref_parts = three_parts(split_reference_note(r["note"]))
            cand_parts = three_parts(split_generated_note(cand))
            row = {"method": method, "encounter_id": r["encounter_id"], "ref": r["note"], "cand": cand}
            for k, v in rouge(r["note"], cand).items():
                row[f"full_{k}"] = v
            for part in ("subjective", "objective", "assessment_plan"):
                row[f"{part}_rouge1"] = rouge(ref_parts[part], cand_parts[part])["rouge1"]
            rows.append(row)
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bertscore", action="store_true")
    ap.add_argument("--dev", action="store_true", help="score the practice set in outputs_dev/")
    args = ap.parse_args()
    if args.dev:
        from src import devset
        devset.activate()

    rouge, rouge_name = make_rouge()
    df = collect_rows(rouge)
    if df.empty:
        raise SystemExit("No notes found in outputs/. Run the drafting scripts first.")
    if args.bertscore:
        df["full_bertscore_f1"] = bertscore_f1(df["ref"].tolist(), df["cand"].tolist())

    config.RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    per = df.drop(columns=["ref", "cand"])
    per.to_csv(config.RESULTS_DIR / "scores_per_conversation.csv", index=False)
    summary = per.drop(columns=["encounter_id"]).groupby("method").mean().round(3)
    ci = bootstrap_ci(per, "full_rouge1")
    summary["full_rouge1_ci_low"] = pd.Series({m: v[0] for m, v in ci.items()}).round(3)
    summary["full_rouge1_ci_high"] = pd.Series({m: v[1] for m, v in ci.items()}).round(3)
    summary.insert(0, "n_conversations", per.groupby("method").size())
    summary.to_csv(config.RESULTS_DIR / "scores_summary.csv")
    print(f"ROUGE implementation: {rouge_name}")
    print(summary.T.to_string())


if __name__ == "__main__":
    main()
