import pytest

import config
from src.prompts import build_prompt, pick_examples

pytestmark = pytest.mark.skipif(not config.ACI_DIR.exists(), reason="ACI-Bench not downloaded")


def test_basic_prompt_has_conversation_and_headings():
    p = build_prompt("basic", "[doctor] hello")
    assert "[doctor] hello" in p and "SUBJECTIVE" in p


def test_examples_never_come_from_eval_split():
    from src.load_data import load_split
    eval_ids = set(load_split(config.EVAL_SPLIT)["encounter_id"])
    train_ids = set(load_split(config.EXAMPLE_SPLIT)["encounter_id"])
    chosen = {eid for eid, _, _ in pick_examples()}
    assert chosen and chosen <= train_ids and not (chosen & eval_ids)
