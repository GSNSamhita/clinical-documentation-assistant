"""Split a note into Subjective, Objective, Assessment and Plan.

The clinician notes in ACI-Bench use headings such as CHIEF COMPLAINT or PHYSICAL EXAM.
This file decides which SOAP part each heading belongs to. In about half of the notes the
clinician wrote ASSESSMENT AND PLAN as one block, so scoring treats Assessment and Plan together.
"""
import re

S_HEADINGS = {
    "CHIEF COMPLAINT", "CC", "HISTORY OF PRESENT ILLNESS", "HPI", "REVIEW OF SYSTEMS",
    "SOCIAL HISTORY", "MEDICATIONS", "CURRENT MEDICATIONS", "MEDICAL HISTORY",
    "PAST MEDICAL HISTORY", "PAST HISTORY", "FAMILY HISTORY", "ALLERGIES",
    "SURGICAL HISTORY", "PAST SURGICAL HISTORY", "BIRTH HISTORY",
}
O_HEADINGS = {"VITALS", "VITALS REVIEWED", "PHYSICAL EXAM", "PHYSICAL EXAMINATION", "EXAM", "RESULTS"}
A_HEADINGS = {"ASSESSMENT", "IMPRESSION"}
P_HEADINGS = {"PLAN", "INSTRUCTIONS"}
AP_HEADINGS = {"ASSESSMENT AND PLAN"}

HEADING_RE = re.compile(r"^([A-Z][A-Z &/]*?):?$")


def heading_group(line):
    """Return 'S', 'O', 'A', 'P' or 'AP' if the line is a known heading, else None."""
    m = HEADING_RE.match(line.strip())
    if not m:
        return None
    name = m.group(1).strip()
    for group, names in (("S", S_HEADINGS), ("O", O_HEADINGS), ("A", A_HEADINGS),
                         ("P", P_HEADINGS), ("AP", AP_HEADINGS)):
        if name in names:
            return group
    return None


def split_reference_note(note):
    """Clinician note -> {'S':..., 'O':..., 'A':..., 'P':..., 'AP':...} (empty string if absent).

    A line that is not a known heading stays in the section above it, so unknown headings
    such as PROCEDURE do not get lost.
    """
    parts = {k: [] for k in ("S", "O", "A", "P", "AP")}
    current = "S"
    for line in note.splitlines():
        group = heading_group(line)
        if group:
            current = group
            continue
        if line.strip():
            parts[current].append(line.strip())
    return {k: "\n".join(v) for k, v in parts.items()}


GEN_HEADING_RE = re.compile(r"^\s*[#*_\s]*(?:\d+[.)]\s*)?[#*_\s]*(SUBJECTIVE|OBJECTIVE|ASSESSMENT|PLAN)\b[^A-Za-z]*$", re.IGNORECASE)
GEN_MAP = {"SUBJECTIVE": "S", "OBJECTIVE": "O", "ASSESSMENT": "A", "PLAN": "P"}


def split_generated_note(note):
    """Draft note with SUBJECTIVE / OBJECTIVE / ASSESSMENT / PLAN headings -> same dict shape."""
    parts = {k: [] for k in ("S", "O", "A", "P", "AP")}
    current = "S"
    for line in note.splitlines():
        m = GEN_HEADING_RE.match(line)
        if m:
            current = GEN_MAP[m.group(1).upper()]
            continue
        if line.strip():
            parts[current].append(line.strip())
    return {k: "\n".join(v) for k, v in parts.items()}


def three_parts(parts):
    """Scoring view: Subjective, Objective, and Assessment+Plan together."""
    ap = "\n".join(x for x in (parts["A"], parts["P"], parts["AP"]) if x)
    return {"subjective": parts["S"], "objective": parts["O"], "assessment_plan": ap}


def has_separate_a_and_p(parts):
    return bool(parts["A"]) and bool(parts["P"]) and not parts["AP"]
