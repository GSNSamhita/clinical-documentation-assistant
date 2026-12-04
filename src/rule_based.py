"""A deliberately simple baseline with no AI: copy conversation lines into S, O, A or P using keywords.

If an AI method cannot beat this, the AI is not adding much. Rules are checked in the order
Plan, Objective, Assessment, then Subjective.
"""
import re

import config
from src.load_data import load_split

PLAN_WORDS = ["prescribe", "start you on", "i want you to", "follow up", "follow-up", "refill",
              "schedule", "we will", "we'll", "let's", "i'm going to order", "recommend", "referral",
              "continue", "take it", "mg", "come back", "see you"]
OBJECTIVE_WORDS = ["vital", "blood pressure", "pulse", "temperature", "oxygen", "exam", "lungs",
                   "heart", "x-ray", "xray", "mri", "lab", "result", "normal", "appreciate",
                   "tender", "swelling", "rash", "no distress", "bilaterally", "on exam"]
ASSESSMENT_WORDS = ["diagnos", "assessment", "looks like", "i think", "consistent with",
                    "sounds like", "most likely", "problem is", "your first problem", "impression"]
SUBJECTIVE_WORDS = ["pain", "feel", "hurt", "cough", "tired", "dizzy", "nausea", "started",
                    "ago", "worse", "better", "history", "allerg", "take", "no ", "yes", "week", "month"]

TURN_RE = re.compile(r"^\[(doctor|patient)\]\s*(.*)$", re.IGNORECASE)


def parse_turns(dialogue):
    turns = []
    for line in dialogue.splitlines():
        m = TURN_RE.match(line.strip())
        if m:
            turns.append((m.group(1).lower(), m.group(2).strip()))
    return turns


def has_any(text, words):
    t = text.lower()
    return any(w in t for w in words)


def rule_based_note(dialogue):
    parts = {"SUBJECTIVE": [], "OBJECTIVE": [], "ASSESSMENT": [], "PLAN": []}
    for speaker, text in parse_turns(dialogue):
        if len(text.split()) < 5:          # skip "okay", "mm-hmm", short filler
            continue
        if speaker == "doctor" and has_any(text, PLAN_WORDS):
            parts["PLAN"].append(text)
        elif speaker == "doctor" and has_any(text, OBJECTIVE_WORDS):
            parts["OBJECTIVE"].append(text)
        elif speaker == "doctor" and has_any(text, ASSESSMENT_WORDS):
            parts["ASSESSMENT"].append(text)
        elif speaker == "patient" and has_any(text, SUBJECTIVE_WORDS):
            parts["SUBJECTIVE"].append(text)
    return "\n\n".join(f"{name}\n" + "\n".join(lines) for name, lines in parts.items())


def main():
    df = load_split(config.EVAL_SPLIT)
    out_dir = config.OUTPUT_DIR / "rule_based"
    out_dir.mkdir(parents=True, exist_ok=True)
    for _, row in df.iterrows():
        (out_dir / f"{row['encounter_id']}.txt").write_text(rule_based_note(row["dialogue"]))
    print(f"Wrote {len(df)} notes to {out_dir}")


if __name__ == "__main__":
    main()
