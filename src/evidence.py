"""Version 2 helpers: read the model's JSON, build the note text, and check each quote against the conversation.

The "evidence" method asks the model for one JSON object: a list of sentences, each with the section
(S, O, A or P), the sentence text, and a quote copied from the conversation that supports it.
A sentence whose quote cannot be found in the conversation is flagged as a possible unsupported claim.
"""
import json
import re

import config

MAX_TOKENS_EVIDENCE = 6000     # the JSON with quotes is longer than a plain note
JSON_DIR = config.ROOT / "evidence_json"
MIN_QUOTE_CHARS = 6            # a quote shorter than this (letters and digits only) is not real evidence
HEADINGS = {"S": "SUBJECTIVE", "O": "OBJECTIVE", "A": "ASSESSMENT", "P": "PLAN"}


def extract_json(text):
    """Pull the JSON object out of the reply, even if it is wrapped in a code fence."""
    t = text.strip()
    m = re.search(r"```(?:json)?\s*(.*?)```", t, re.S)
    if m:
        t = m.group(1).strip()
    start, end = t.find("{"), t.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("no JSON object found in the reply")
    return json.loads(t[start:end + 1])


def parse_response(text):
    """Reply text -> {'sentences': [{'section','text','quote'}], 'not_stated': [str]}. Raises ValueError if unusable."""
    data = extract_json(text)
    sents = data.get("sentences")
    if not isinstance(sents, list) or not sents:
        raise ValueError("no sentences in the JSON")
    clean = []
    for s in sents:
        if not isinstance(s, dict) or not str(s.get("text", "")).strip():
            raise ValueError("a sentence has no text")
        sec = str(s.get("section", "")).strip().upper()[:1]
        if sec not in HEADINGS:
            raise ValueError(f"bad section: {s.get('section')!r}")
        clean.append({"section": sec, "text": str(s["text"]).strip(), "quote": str(s.get("quote", "")).strip()})
    ns = data.get("not_stated", [])
    ns = [str(x).strip() for x in ns if str(x).strip()] if isinstance(ns, list) else []
    return {"sentences": clean, "not_stated": ns}


def render_note(parsed):
    """Parsed JSON -> plain note with the four headings, the same shape the other methods produce."""
    blocks = []
    for sec, heading in HEADINGS.items():
        lines = [s["text"] for s in parsed["sentences"] if s["section"] == sec]
        blocks.append(heading + "\n" + "\n".join(lines))
    return "\n\n".join(blocks) + "\n"


def compact(text):
    """Lowercase letters and digits only, so spacing and punctuation differences do not matter
    (the dataset writes "do n't" and "gon na")."""
    return re.sub(r"[^a-z0-9]", "", text.lower())


def quote_parts(quote):
    """A quote may join several places with ' ... ' (or a vertical bar). Each part must be found."""
    parts = re.split(r"\s*(?:\.\.\.|…|\s\|\s)\s*", quote)
    return [p for p in parts if compact(p)]


def quote_found(quote, dialogue):
    parts = quote_parts(quote)
    if not parts:
        return False
    d = compact(dialogue)
    return all(len(compact(p)) >= MIN_QUOTE_CHARS and compact(p) in d for p in parts)


def check_sentences(parsed, dialogue):
    """Adds 'verified' (True or False) to a copy of each sentence."""
    out = []
    for s in parsed["sentences"]:
        out.append({**s, "verified": quote_found(s["quote"], dialogue)})
    return out
