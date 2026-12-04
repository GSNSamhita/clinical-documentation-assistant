"""Draft SOAP notes with Claude and log every run.

Examples:
  python -m src.draft_note --method basic --limit 3 --debug-model     # cheap trial on 3 conversations
  python -m src.draft_note --method basic                             # all 20 eval conversations
  python -m src.draft_note --method fewshot
  python -m src.draft_note --method evidence                          # version 2: a quote for every sentence
  python -m src.draft_note --method basic --limit 1 --dry-run         # print the prompt, no API call
  python -m src.draft_note --method evidence --dev                    # the 15 practice conversations
Notes already written are skipped, so a rerun does not cost twice. Use --force to redo.
Every call is logged in runs/run_log.csv with tokens, estimated cost, seconds and why the model stopped.
A WARNING is printed if a note was cut off because it hit the token limit.
"""
import argparse
import csv
import datetime as dt
import json
import time

from dotenv import load_dotenv

import config
from src import devset, evidence
from src.load_data import load_split
from src.prompts import build_prompt

LOG_FIELDS = ["time", "method", "model", "temperature", "encounter_id", "input_tokens", "output_tokens",
              "est_cost_usd", "seconds", "stop_reason", "output_file"]


def estimate_cost(model, tokens_in, tokens_out):
    price_in, price_out = config.PRICES.get(model, (0, 0))
    return tokens_in / 1e6 * price_in + tokens_out / 1e6 * price_out


def ensure_log_schema(path=None):
    """If an older run log has fewer columns, rewrite it with the new columns (left blank) so rows line up."""
    path = path or config.RUN_LOG
    if not path.exists():
        return
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
        header = rows and list(rows[0].keys())
    if not rows:
        with open(path, newline="") as f:
            header = next(csv.reader(f), [])
    if header == LOG_FIELDS:
        return
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=LOG_FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in LOG_FIELDS})


def log_run(row, path=None):
    path = path or config.RUN_LOG
    path.parent.mkdir(exist_ok=True)
    ensure_log_schema(path)
    new = not path.exists()
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=LOG_FIELDS)
        if new:
            w.writeheader()
        w.writerow({k: row.get(k, "") for k in LOG_FIELDS})


def draft_one(client, model, method, dialogue):
    """Returns {'text', 'tokens_in', 'tokens_out', 'seconds', 'stop_reason'}."""
    prompt = build_prompt(method, dialogue)
    max_tokens = evidence.MAX_TOKENS_EVIDENCE if method == "evidence" else config.MAX_TOKENS
    kwargs = dict(model=model, max_tokens=max_tokens, messages=[{"role": "user", "content": prompt}])
    if config.TEMPERATURE is not None:      # set TEMPERATURE = None in config.py if the API rejects it
        kwargs["temperature"] = config.TEMPERATURE
    t0 = time.perf_counter()
    resp = client.messages.create(**kwargs)
    seconds = time.perf_counter() - t0
    text = "".join(b.text for b in resp.content if b.type == "text")
    return {"text": text, "tokens_in": resp.usage.input_tokens, "tokens_out": resp.usage.output_tokens,
            "seconds": round(seconds, 2), "stop_reason": getattr(resp, "stop_reason", "")}


def save_result(method, folder_name, eid, result, out_dir):
    """Write the note. For the evidence method also write the JSON with the quotes.
    Returns (path or None, warning or None)."""
    if result["stop_reason"] == "max_tokens":
        warn = "WARNING: cut off at the token limit"
    else:
        warn = None
    if method != "evidence":
        path = out_dir / f"{eid}.txt"
        path.write_text(result["text"])
        return path, warn
    json_dir = evidence.JSON_DIR / folder_name
    json_dir.mkdir(parents=True, exist_ok=True)
    try:
        if warn:
            raise ValueError("reply was cut off")
        parsed = evidence.parse_response(result["text"])
    except (ValueError, json.JSONDecodeError) as e:
        (json_dir / f"{eid}.raw.txt").write_text(result["text"])
        return None, f"WARNING: could not use the reply ({e}). Raw text saved in {json_dir / (eid + '.raw.txt')}"
    (json_dir / f"{eid}.json").write_text(json.dumps(parsed, indent=2))
    path = out_dir / f"{eid}.txt"
    path.write_text(evidence.render_note(parsed))
    return path, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--method", choices=["basic", "fewshot", "evidence"], required=True)
    ap.add_argument("--limit", type=int, default=None, help="only the first N conversations")
    ap.add_argument("--dev", action="store_true", help="use the 15 practice conversations (training data) instead of the 20 test ones")
    ap.add_argument("--debug-model", action="store_true", help="use the cheap model")
    ap.add_argument("--dry-run", action="store_true", help="print the prompt and stop")
    ap.add_argument("--force", action="store_true", help="redo notes that already exist")
    args = ap.parse_args()

    model = config.DEBUG_MODEL if args.debug_model else config.MODEL
    if args.dev:
        devset.activate()
        df = load_split("train")
        df = df[df["encounter_id"].isin(devset.dev_ids())].sort_values("encounter_id")
    else:
        df = load_split(config.EVAL_SPLIT)
    if args.limit:
        df = df.head(args.limit)

    folder_name = args.method + ("_debug" if args.debug_model else "")
    out_dir = config.OUTPUT_DIR / folder_name
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.dry_run:
        print(build_prompt(args.method, df.iloc[0]["dialogue"]))
        return

    load_dotenv()
    import anthropic
    client = anthropic.Anthropic()          # reads ANTHROPIC_API_KEY from the environment
    total = 0.0
    for _, row in df.iterrows():
        eid = row["encounter_id"]
        path = out_dir / f"{eid}.txt"
        if path.exists() and not args.force:
            print(f"skip {eid} (already written)")
            continue
        result = draft_one(client, model, args.method, row["dialogue"])
        saved, warn = save_result(args.method, folder_name, eid, result, out_dir)
        cost = estimate_cost(model, result["tokens_in"], result["tokens_out"])
        total += cost
        log_run({
            "time": dt.datetime.now().isoformat(timespec="seconds"), "method": args.method + ("_dev" if args.dev else ""),
            "model": model, "temperature": config.TEMPERATURE, "encounter_id": eid,
            "input_tokens": result["tokens_in"], "output_tokens": result["tokens_out"],
            "est_cost_usd": round(cost, 5), "seconds": result["seconds"], "stop_reason": result["stop_reason"],
            "output_file": str(saved.relative_to(config.ROOT)) if saved else "",
        })
        print(f"{eid}: {result['tokens_in']} in, {result['tokens_out']} out, {result['seconds']}s, about ${cost:.4f}")
        if warn:
            print(f"   {warn}")
    print(f"Run total about ${total:.3f}. Log: {config.RUN_LOG}")


if __name__ == "__main__":
    main()
