import pandas as pd

from src.slice_analysis import length_groups, slice_table


def test_groups_split_by_word_count_into_three():
    conv = pd.DataFrame({"encounter_id": list("abcdef"), "dialogue": ["w " * n for n in (10, 20, 30, 40, 50, 60)]})
    groups, words = length_groups(conv)
    assert list(groups) == ["short", "short", "medium", "medium", "long", "long"]


def test_slice_table_averages_per_method_and_group():
    per = pd.DataFrame({"method": ["m", "m", "m", "m"], "encounter_id": list("abcd"), "full_rouge1": [0.2, 0.4, 0.6, 0.8]})
    groups = pd.Series({"a": "short", "b": "short", "c": "long", "d": "long"})
    t, counts = slice_table(per, groups)
    assert abs(t.loc["m", "short"] - 0.3) < 1e-9 and abs(t.loc["m", "long"] - 0.7) < 1e-9
    assert counts["short"] == 2
