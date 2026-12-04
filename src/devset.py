"""The practice set (dev set): 15 training conversations used to try ideas without touching the 20 test ones.

Add --dev to draft_note, score, checks, check_sources and make_charts. Everything then reads and writes
separate folders (outputs_dev/, evidence_json_dev/, results/dev/), so nothing mixes with the test results.
The two conversations used as worked examples in the prompts are left out of the practice set.
"""
import config
from src import evidence
from src.load_data import load_split
from src.prompts import pick_examples

N_DEV = 15


def activate():
    """Point the settings at the practice set folders."""
    config.EVAL_SPLIT = "train"
    config.OUTPUT_DIR = config.ROOT / "outputs_dev"
    config.RESULTS_DIR = config.ROOT / "results" / "dev"
    evidence.JSON_DIR = config.ROOT / "evidence_json_dev"


def dev_ids(n=N_DEV):
    """First n training conversations by id, leaving out the ones used as examples."""
    example_ids = {eid for eid, _, _ in pick_examples()}
    ids = sorted(load_split("train")["encounter_id"])
    return [i for i in ids if i not in example_ids][:n]
