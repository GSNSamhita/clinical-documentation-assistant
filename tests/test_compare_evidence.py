import pandas as pd

from src.compare_evidence import compare


def test_compare_marks_unlabeled_as_na_and_none_as_zero():
    first = pd.DataFrame([
        {"encounter_id": "D2N068", "method": "basic", "kind": "missed", "worry_level": "high"},
        {"encounter_id": "D2N068", "method": "fewshot", "kind": "none", "worry_level": ""},
        {"encounter_id": "D2N083", "method": "fewshot", "kind": "made_up", "worry_level": "medium"}])
    evid = pd.DataFrame([
        {"encounter_id": "D2N068", "method": "evidence", "kind": "none", "worry_level": ""},
        {"encounter_id": "D2N083", "method": "evidence", "kind": "made_up", "worry_level": "low"}])
    t = compare(first, evid).set_index("encounter_id")
    assert t.loc["D2N068", "basic"] == 1 and t.loc["D2N068", "evidence"] == 0
    assert t.loc["D2N083", "basic"] == "n/a" and t.loc["D2N083", "evidence"] == 1
