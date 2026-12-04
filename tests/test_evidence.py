import csv
import json
import types

import pytest

import config
from src import draft_note, evidence
from src.prompts import build_prompt

GOOD = {"sentences": [
    {"section": "S", "text": "Patient has knee pain.", "quote": "it hurts like in , in , in the inside of my knee"},
    {"section": "P", "text": "Start ibuprofen 800 mg twice a day.",
     "quote": "prescribe you some ibuprofen eight hundred milligrams ... you can take that twice a day"}],
    "not_stated": ["Allergies"]}
DIALOGUE = ("[patient] it hurts like in , in , in the inside of my knee . [doctor] i'm gon na prescribe you some "
            "ibuprofen eight hundred milligrams and you can take that twice a day")


def test_parse_handles_code_fence_and_section_words():
    text = "Here you go:\n```json\n" + json.dumps({"sentences": [{"section": "Subjective", "text": "x", "quote": "y"}]}) + "\n```"
    assert evidence.parse_response(text)["sentences"][0]["section"] == "S"


def test_parse_rejects_bad_section_and_missing_json():
    with pytest.raises(ValueError):
        evidence.parse_response(json.dumps({"sentences": [{"section": "Z", "text": "x", "quote": "y"}]}))
    with pytest.raises(ValueError):
        evidence.parse_response("no json here")


def test_render_note_has_four_headings_in_order():
    note = evidence.render_note(evidence.parse_response(json.dumps(GOOD)))
    assert note.index("SUBJECTIVE") < note.index("OBJECTIVE") < note.index("ASSESSMENT") < note.index("PLAN")
    assert "Patient has knee pain." in note and "Allergies" not in note


def test_quote_check_ignores_spacing_and_punctuation():
    assert evidence.quote_found("I don't really feel", "i do n't really feel a lot of pain")
    assert evidence.quote_found("gon na prescribe ... twice a day", DIALOGUE)


def test_quote_check_rejects_missing_short_and_empty():
    assert not evidence.quote_found("the patient has diabetes", DIALOGUE)
    assert not evidence.quote_found("yes", "[patient] yes")
    assert not evidence.quote_found("", DIALOGUE)
    assert not evidence.quote_found("knee pain ... diabetes mellitus", DIALOGUE)


def test_check_sentences_flags_unsupported():
    parsed = evidence.parse_response(json.dumps(GOOD))
    parsed["sentences"].append({"section": "S", "text": "Pain began 4 days ago.", "quote": "four days ago"})
    flags = [s["verified"] for s in evidence.check_sentences(parsed, DIALOGUE)]
    assert flags == [True, True, False]


@pytest.mark.skipif(not config.ACI_DIR.exists(), reason="ACI-Bench not downloaded")
def test_evidence_prompt_has_rules_examples_and_conversation():
    p = build_prompt("evidence", "[doctor] hello there")
    assert "[doctor] hello there" in p and '"quote"' in p and "Example 2 note" in p


class FakeClient:
    def __init__(self, text, stop="end_turn"):
        usage = types.SimpleNamespace(input_tokens=100, output_tokens=50)
        block = types.SimpleNamespace(type="text", text=text)
        self.resp = types.SimpleNamespace(content=[block], usage=usage, stop_reason=stop)
        self.messages = types.SimpleNamespace(create=lambda **kw: self.resp)


def test_draft_one_records_seconds_and_stop_reason(monkeypatch):
    monkeypatch.setattr(draft_note, "build_prompt", lambda m, d: "prompt")
    r = draft_note.draft_one(FakeClient("hi", "max_tokens"), "m", "basic", "dialogue")
    assert r["stop_reason"] == "max_tokens" and r["seconds"] >= 0 and r["tokens_in"] == 100


def test_save_result_cut_off_evidence_is_not_saved(tmp_path, monkeypatch):
    monkeypatch.setattr(evidence, "JSON_DIR", tmp_path / "json")
    res = {"text": json.dumps(GOOD)[:40], "stop_reason": "max_tokens"}
    path, warn = draft_note.save_result("evidence", "evidence", "D1", res, tmp_path)
    assert path is None and "WARNING" in warn and (tmp_path / "json" / "evidence" / "D1.raw.txt").exists()


def test_save_result_evidence_writes_note_and_json(tmp_path, monkeypatch):
    monkeypatch.setattr(evidence, "JSON_DIR", tmp_path / "json")
    res = {"text": json.dumps(GOOD), "stop_reason": "end_turn"}
    path, warn = draft_note.save_result("evidence", "evidence", "D1", res, tmp_path)
    assert warn is None and "SUBJECTIVE" in path.read_text() and (tmp_path / "json" / "evidence" / "D1.json").exists()


def test_old_run_log_gets_new_columns(tmp_path):
    log = tmp_path / "run_log.csv"
    log.write_text("time,method,model,temperature,encounter_id,input_tokens,output_tokens,est_cost_usd,output_file\n"
                   "t,basic,m,,D1,10,5,0.1,outputs/basic/D1.txt\n")
    draft_note.log_run({"time": "t2", "method": "evidence", "encounter_id": "D2", "seconds": 3.2, "stop_reason": "end_turn"}, log)
    rows = list(csv.DictReader(open(log)))
    assert len(rows) == 2 and list(rows[0].keys()) == draft_note.LOG_FIELDS
    assert rows[0]["encounter_id"] == "D1" and rows[0]["seconds"] == "" and rows[1]["seconds"] == "3.2"


@pytest.mark.skipif(not config.ACI_DIR.exists(), reason="ACI-Bench not downloaded")
def test_dev_set_is_from_train_and_excludes_examples():
    from src import devset
    from src.load_data import load_split
    from src.prompts import pick_examples
    ids = devset.dev_ids()
    train = set(load_split("train")["encounter_id"])
    valid = set(load_split("valid")["encounter_id"])
    example_ids = {eid for eid, _, _ in pick_examples()}
    assert len(ids) == 15 and set(ids) <= train and not (set(ids) & valid) and not (set(ids) & example_ids)
