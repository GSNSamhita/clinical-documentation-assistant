from src.make_split_files import write_split


def test_split_files_written_with_matching_numbers(tmp_path):
    items = [{"n": 1, "eid": "D1", "method": "fewshot", "hints": "Nothing flagged.",
              "dialogue": "[doctor] hi", "draft": "## SUBJECTIVE\nx", "note": "CC:\nknee"},
             {"n": 2, "eid": "D1", "method": "basic", "hints": "Numbers: 40",
              "dialogue": "[doctor] hi", "draft": "y", "note": "CC:\nknee"}]
    assert write_split(items, tmp_path) == 2
    d = tmp_path / "02_D1_basic"
    assert (d / "1_conversation.txt").read_text().startswith("[doctor] hi")
    assert (d / "2_ai_draft.md").read_text() == "y\n"
    assert "Numbers: 40" in (d / "0_hints.txt").read_text()
    assert (tmp_path / "01_D1_fewshot" / "3_clinician_note.txt").exists()
