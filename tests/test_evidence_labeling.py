import pandas as pd

from src import make_evidence_labeling as mel


def test_ids_from_log_picks_basic_and_fewshot_mistakes_only(tmp_path):
    p = tmp_path / "log.csv"
    pd.DataFrame([
        {"encounter_id": "D2N068", "method": "basic", "kind": "missed"},
        {"encounter_id": "D2N069\n", "method": "fewshot", "kind": "none"},
        {"encounter_id": "D2N076", "method": "fewshot", "kind": "Made_Up"},
        {"encounter_id": "D2N076", "method": "basic", "kind": "wrong"},
        {"encounter_id": "D2N080", "method": "evidence", "kind": "made_up"},
    ]).to_csv(p, index=False)
    assert mel.ids_from_log(p) == ["D2N068", "D2N076"]


def test_page_uses_its_own_storage_key_and_file_name():
    page = mel.render_page([{"n": 1, "eid": "D1", "method": "evidence", "hints": "", "dialogue": "d", "draft": "x", "note": "n"}])
    assert "labeling_state_evidence_v1" in page and "labeling_state_v1" not in page
    assert "mistake_log_evidence.csv" in page


def test_random_ids_are_repeatable_and_skip_excluded(monkeypatch):
    import pandas as pd
    monkeypatch.setattr(mel, "load_split", lambda s: pd.DataFrame({"encounter_id": [f"D{i}" for i in range(20)]}))
    a = mel.random_ids(5, ["D0", "D1"])
    assert a == mel.random_ids(5, ["D0", "D1"]) and len(a) == 5 and not ({"D0", "D1"} & set(a))


def test_random_page_has_its_own_key_and_file_name():
    page = mel.render_page([{"n": 1, "eid": "D1", "method": "evidence", "hints": "", "dialogue": "d", "draft": "x", "note": "n"}], "random")
    assert "labeling_state_evidence_random_v1" in page and "mistake_log_evidence_random.csv" in page
