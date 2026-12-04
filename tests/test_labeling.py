import pandas as pd

from src.count_mistakes import compare_recheck, per_draft_counts, summarize
from src.make_labeling_files import build_labeling_text, default_basic_ids
from src.sections import split_generated_note

COLS = ["encounter_id", "method", "where_in_note", "what_the_draft_says",
        "what_the_conversation_or_clinician_note_says", "kind", "worry_level"]


def test_markdown_headings_are_split_into_sections():
    note = "## SUBJECTIVE\nknee pain\n\n**Objective:**\nswelling\n\n1. **Assessment**\nsprain\n### PLAN:\nrest"
    p = split_generated_note(note)
    assert "knee pain" in p["S"] and "swelling" in p["O"] and "sprain" in p["A"] and "rest" in p["P"]


def test_plan_inside_a_sentence_is_not_a_heading():
    p = split_generated_note("SUBJECTIVE\nPlan to travel next week\nPLAN\nrest")
    assert "Plan to travel" in p["S"] and p["P"] == "rest"


def test_labeling_text_has_three_parts_and_flags_made_up_dose():
    text = build_labeling_text(1, 23, "D2N999", "fewshot", "[doctor] take lisinopril", "Lisinopril 40 mg daily", "NOTE")
    assert "Part 1" in text and "Part 2" in text and "Part 3" in text
    assert "40" in text.split("Part 1")[0]


def test_default_basic_ids_are_first_middle_last():
    ids = [f"D{i}" for i in range(20)]
    assert default_basic_ids(ids) == ["D0", "D10", "D19"]


def _log(rows):
    return pd.DataFrame(rows, columns=COLS)


def test_counts_by_method_include_clean_drafts():
    df = _log([
        ["A", "fewshot", "plan", "x", "y", "made_up", "high"],
        ["A", "fewshot", "plan", "x", "y", "missed", "low"],
        ["B", "fewshot", "", "", "", "none", ""],
    ])
    s = summarize(df)
    assert s.loc["fewshot", "drafts_labeled"] == 2 and s.loc["fewshot", "total"] == 2
    assert s.loc["fewshot", "high_worry"] == 1 and s.loc["fewshot", "mistakes_per_draft"] == 1.0


def test_recheck_compares_counts():
    first = _log([["A", "fewshot", "plan", "x", "y", "wrong", "low"]])
    second = _log([["A", "fewshot", "plan", "x", "y", "wrong", "low"], ["A", "fewshot", "plan", "x", "y", "missed", "low"]])
    c = compare_recheck(first, second)
    assert c.loc[0, "first_total"] == 1 and c.loc[0, "second_total"] == 2 and not c.loc[0, "same_counts_by_kind"]
    assert len(per_draft_counts(first)) == 1
