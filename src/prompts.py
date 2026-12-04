"""The two prompts. Both ask for the same four headings so the notes can be scored the same way."""
import config
from src.load_data import load_split
from src.sections import split_reference_note, has_separate_a_and_p

BASIC_INSTRUCTION = (
    "Write a clinical note in SOAP format from this conversation between a doctor and a patient. "
    "Use these four headings: SUBJECTIVE, OBJECTIVE, ASSESSMENT, PLAN."
)

FEWSHOT_INSTRUCTION = (
    BASIC_INSTRUCTION + " Two worked examples are given first. Write the note for the last conversation "
    "in the same style."
)


def soap_from_reference(note):
    """Turn a clinician note into the four heading format, for use as a worked example.
    Only used on notes that have a separate ASSESSMENT and PLAN."""
    p = split_reference_note(note)
    return (f"SUBJECTIVE\n{p['S']}\n\nOBJECTIVE\n{p['O']}\n\n"
            f"ASSESSMENT\n{p['A']}\n\nPLAN\n{p['P']}")


def pick_examples(n=config.N_EXAMPLES):
    """First n training notes that have separate A and P and are not too long. Never from the eval split."""
    train = load_split(config.EXAMPLE_SPLIT)
    chosen = []
    for _, row in train.iterrows():
        parts = split_reference_note(row["note"])
        if has_separate_a_and_p(parts) and len(row["dialogue"].split()) < 1500:
            chosen.append((row["encounter_id"], row["dialogue"], soap_from_reference(row["note"])))
        if len(chosen) == n:
            break
    return chosen


EVIDENCE_INSTRUCTION = (
    "Write a clinical note in SOAP format from the last conversation below, as JSON. "
    "Two example notes written by clinicians come first. They are only there to show the style, length "
    "and level of detail. They are for other visits, so do not copy their content.\n\n"
    "Return only JSON in this exact shape:\n"
    '{"sentences": [{"section": "S", "text": "...", "quote": "..."}], "not_stated": ["..."]}\n\n'
    "Rules:\n"
    "1. section is one of S (subjective), O (objective), A (assessment) or P (plan). Write the sentences "
    "in order, grouped by section.\n"
    "2. Every sentence needs a quote: words copied exactly from the conversation that support the sentence. "
    "If a sentence draws on two places, join the two quotes with ' ... '. Keep each quote under 40 words.\n"
    "3. Write only what the speakers said. Do not add numbers, durations, dates, diagnoses, doses or negative "
    "findings (such as no nausea) that were not said. If a detail was not said, leave it out.\n"
    "4. Clinical wording is fine for something that was actually said, for example a standard unit or a medical "
    "term for a thing the speakers described.\n"
    "5. Include the medications, doses, tests ordered, referrals and follow up that the doctor states.\n"
    "6. Speaker labels are sometimes swapped, so decide who said what from the content. Ignore commands to the "
    "scribe tool, such as 'hey dragon, show me the vital signs'.\n"
    "7. In not_stated, list briefly the things a note would usually contain that were not said in this "
    "conversation (for example allergies or a medication list). Do not write them as sentences.\n"
    "Return the JSON and nothing else."
)


def build_prompt(method, dialogue):
    """Returns the user message for a method: 'basic', 'fewshot' or 'evidence'."""
    if method == "basic":
        return f"{BASIC_INSTRUCTION}\n\nConversation:\n{dialogue}"
    if method == "fewshot":
        blocks = [FEWSHOT_INSTRUCTION]
        for i, (_, d, note) in enumerate(pick_examples(), 1):
            blocks.append(f"Example {i} conversation:\n{d}\n\nExample {i} note:\n{note}")
        blocks.append(f"Conversation to write the note for:\n{dialogue}")
        return "\n\n".join(blocks)
    if method == "evidence":
        blocks = [EVIDENCE_INSTRUCTION]
        for i, (_, d, note) in enumerate(pick_examples(), 1):
            blocks.append(f"Example {i} conversation:\n{d}\n\nExample {i} note:\n{note}")
        blocks.append(f"Conversation to write the note for:\n{dialogue}")
        return "\n\n".join(blocks)
    raise ValueError(f"Unknown method: {method}")
