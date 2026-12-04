"""Settings in one place. Change the model name here, not in the code."""
from pathlib import Path

ROOT = Path(__file__).parent
ACI_DIR = ROOT / "data" / "aci-bench" / "data" / "challenge_data"
EVAL_SPLIT = "valid"        # the 20 fixed test conversations
EXAMPLE_SPLIT = "train"     # few-shot examples come from here, never from the eval split
N_EXAMPLES = 2

MODEL = "claude-sonnet-5-5"            # main model
DEBUG_MODEL = "claude-haiku-5-5"       # cheap model for debugging
MAX_TOKENS = 3000
TEMPERATURE = None                     # set to None if the API rejects it

# USD per million tokens (input, output). Check claude.com/pricing and update if it changes.
PRICES = {
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-opus-5-5": (4.00, 20.00),
}

OUTPUT_DIR = ROOT / "outputs"
RESULTS_DIR = ROOT / "results"
RUN_LOG = ROOT / "runs" / "run_log.csv"
