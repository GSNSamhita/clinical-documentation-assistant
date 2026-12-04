import pytest

from src.sections import split_reference_note, split_generated_note, three_parts, has_separate_a_and_p
from src.rule_based import rule_based_note, parse_turns
from src.score import simple_rouge, lcs_length
from src.draft_note import estimate_cost

REF = """CHIEF COMPLAINT

Shortness of breath.

HISTORY OF PRESENT ILLNESS
Charles has trouble breathing.

PHYSICAL EXAM
CONSTITUTIONAL: No distress.

RESULTS
Chest x-ray is normal.

ASSESSMENT AND PLAN
Allergic asthma. Start Singulair.
"""


def test_reference_sections():
    p = split_reference_note(REF)
    assert "Shortness of breath" in p["S"] and "trouble breathing" in p["S"]
    assert "No distress" in p["O"] and "x-ray" in p["O"]
    assert "Singulair" in p["AP"]
    assert not has_separate_a_and_p(p)


def test_generated_sections_and_three_parts():
    gen = "SUBJECTIVE\nCough.\n\nOBJECTIVE\nClear lungs.\n\nASSESSMENT\nCold.\n\nPLAN\nRest."
    t = three_parts(split_generated_note(gen))
    assert t["subjective"] == "Cough." and t["objective"] == "Clear lungs."
    assert "Cold." in t["assessment_plan"] and "Rest." in t["assessment_plan"]


def test_rule_based_known_lines():
    d = ("[doctor] how are you feeling today\n"
         "[patient] i have had a bad cough for about two weeks now\n"
         "[doctor] your lungs sound clear on exam today and your pulse is normal\n"
         "[doctor] i am going to prescribe an antibiotic and i want you to follow up next week\n")
    note = rule_based_note(d)
    assert "bad cough" in note.split("OBJECTIVE")[0]
    assert "lungs sound clear" in note.split("OBJECTIVE")[1].split("ASSESSMENT")[0]
    assert "prescribe" in note.split("PLAN")[1]
    assert len(parse_turns(d)) == 4


def test_rouge_known_scores():
    assert simple_rouge("the cat sat", "the cat sat")["rouge1"] == pytest.approx(1.0)
    assert simple_rouge("a b c d", "e f g h")["rouge1"] == 0.0
    # 2 of 3 words match in order: precision 2/3, recall 2/3, F1 2/3
    assert simple_rouge("a b c", "a b d")["rouge1"] == pytest.approx(2 / 3)
    assert lcs_length(list("abcd"), list("acd")) == 3


def test_cost_estimate():
    # 1M input + 1M output tokens on Sonnet 5.5 = $2 + $10
    assert estimate_cost("claude-sonnet-5-5", 1_000_000, 1_000_000) == pytest.approx(12.0)


def test_unsupported_facts_flags_made_up_dose():
    from src.checks import unsupported
    d = "[doctor] i will prescribe singulair ten milligrams once daily\n[patient] okay"
    ok = "PLAN\nStart Singulair 10 mg once daily."
    bad = "PLAN\nStart Singulair 10 mg once daily and Zyrtec 25 mg twice daily."
    assert unsupported(d, ok) == ([], [])
    nums, drugs = unsupported(d, bad)
    assert "25" in nums and "zyrtec" in drugs
