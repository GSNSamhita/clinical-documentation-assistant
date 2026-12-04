# Clinical Documentation Assistant

An AI tool that reads a doctor and patient conversation and writes a draft SOAP note (Subjective, Objective, Assessment, Plan). I compared three ways of asking an AI model to write the note, checked the drafts for mistakes by reading them, and tested a method where every sentence in the note comes with a quote from the conversation.

This is a draft for a doctor to review, never a replacement for one.

## What I did

- I used an existing AI model through the Anthropic API and tested different prompts.
- I tested on 20 conversations that were kept aside and never used for examples or tuning.
- I compared a rule based baseline (no AI) with three prompts: a plain prompt (basic), a prompt with two worked examples (fewshot), and an evidence prompt that asks for a quote behind every sentence (evidence).
- I scored the drafts against the clinician notes, then read drafts line by line to count mistakes, because a score does not show whether a note is true.
- I added a second AI model as a judge to check my mistake labels.

## Results

Test set: 20 conversations from ACI-Bench.

| Method | ROUGE-1 (95% interval) | BERTScore F1 |
| --- | --- | --- |
| Rule based baseline (no AI) | 0.406 (0.382 to 0.433) | 0.810 |
| Basic prompt | 0.583 (0.564 to 0.603) | 0.867 |
| Fewshot (two worked examples) | 0.639 (0.617 to 0.662) | 0.887 |
| Evidence (quote for every sentence) | 0.599 (0.576 to 0.622) | 0.875 |

Full numbers, including ROUGE-2, ROUGE-L and scores by SOAP section, are in `results/scores_summary.csv`.

### Mistakes found by reading drafts

| Method | Drafts read | Mistakes |
| --- | --- | --- |
| Basic | 3 | 4 (2 made up, 2 missed) |
| Fewshot | 20 | 4 (all made up) |
| Evidence | 10 | 1 (wrong) |

"Made up" means the draft says something that was never said. "Missed" means an important fact was left out. "Wrong" means the fact is there but incorrect. Made up was the most common kind. Counts are in `results/mistake_counts.csv`, and the rules I used are in `LABELING_RULES.md`.

### Does the evidence method help?

- 469 of 474 sentences (98.9%) had a quote that the code found in the conversation automatically. I read the other 5 by hand and they were supported.
- The one mistake in the evidence drafts: the conversation says "four . four centimeter" and the draft says "4 cm". The quote check did not catch it, because the quote matched. A matching quote shows the words are in the conversation, not that the sentence reads them correctly.
- The evidence scores a little lower than fewshot, but each sentence can be checked quickly.

## Limitations

- Public role played conversations. No real patients and no real clinical data.
- Only 20 test conversations, so the scores are rough. The intervals above show how rough.
- I read different numbers of drafts for each method, and the 10 evidence drafts were mostly conversations where earlier methods had made mistakes. So these counts show the kinds of mistakes, not a fair error rate or a ranking of the methods.
- ROUGE and BERTScore do not catch a wrong fact. The automatic checks catch only numbers, doses and quotes that are missing. Reading drafts and asking doctors to review is how other mistakes get found.
- The AI judge did not always agree with my labels. See `results/ai_judge_vs_labels.csv`.
- Some speaker labels in ACI-Bench are swapped. Drafts are judged on clinical content.
- Not tested on real clinics, other specialties or other languages.

## Data

ACI-Bench (Yim et al., 2023), released under CC BY 4.0. 67 training conversations and 20 test conversations (`valid.csv`). Worked examples in the prompts come from the training set only.

Yim, W., Fu, Y., Ben Abacha, A. et al. ACI-BENCH: a novel ambient clinical intelligence dataset for benchmarking automatic visit note generation. Scientific Data (2023).

A copy of the data is included in `data/aci-bench/` (train.csv and valid.csv) under the CC BY 4.0 license. The original is at https://github.com/wyim/aci-bench.

## Repository

| Path | What it is |
| --- | --- |
| `src/` | All the code: prompts, drafting, evidence checks, scoring, mistake counting |
| `data/aci-bench/` | The ACI-Bench data (train.csv and valid.csv) |
| `config.py` | Settings: model names, number of examples |
| `results/` | Scores, mistake counts, AI judge comparison, charts |
| `evidence_json/` | Evidence drafts with a quote behind every sentence |
| `tests/` | Automatic tests for the code |
| `LABELING_RULES.md` | The rules I used to count mistakes |
| `final_run_output.txt`, `bertscore_output.txt` | Logs of the final scores |

## Setup

1. Clone this repository and open a terminal inside the folder.
2. `python -m venv .venv`, then `source .venv/bin/activate` (Windows: `.venv\Scripts\activate`)
3. `pip install -r requirements.txt`
4. Make an API key in the Anthropic Console, then copy `.env.example` to `.env` and paste the key. Never upload `.env`.
5. `python -m pytest -q` should pass.

## Run it

| Step | Command | What it does |
| --- | --- | --- |
| 1 | `python -m src.load_data` | Checks the data |
| 2 | `python -m src.draft_note --method basic --limit 3 --debug-model` | Cheap trial on 3 conversations |
| 3 | `python -m src.draft_note --method basic` | Plain prompt on the 20 test conversations |
| 4 | `python -m src.draft_note --method fewshot` | Prompt with two worked examples |
| 5 | `python -m src.draft_note --method evidence` | Prompt with a quote for every sentence |
| 6 | `python -m src.rule_based` | Rule based baseline, no AI |
| 7 | `python -m src.score --bertscore` | ROUGE and BERTScore with intervals |
| 8 | `python -m src.check_sources` | Checks that each quote appears in the conversation |
| 9 | `python -m src.checks` | Flags numbers and doses that were never said |
| 10 | `python -m src.count_mistakes` | Counts the mistakes I labeled by hand |
| 11 | `python -m src.ai_judge --report` | Compares the AI judge with my labels |

Notes that already exist are skipped, so a rerun does not repeat work.
