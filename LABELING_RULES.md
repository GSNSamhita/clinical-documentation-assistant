# Labeling rules

Read this once before you label, and keep it open while you work. The point of the rules is that draft 1 and draft 23 get judged the same way.

## What you do for each draft

1. Read the conversation first (Part 1 in the file).
2. Read the AI draft (Part 2) one sentence at a time. For each fact, ask: did someone say this in the conversation?
3. Read the clinician's note (Part 3). Use it to see what a doctor thought was important. Look for important facts the draft left out.
4. Add one row to `results/mistake_log.csv` for every mistake. If the draft has no mistakes, add one row with kind = `none`.

Aim for about 10 minutes per draft. Take a break every 5 drafts.

## The three kinds of mistake

**made_up**: the draft states something the conversation does not support.
Example: the draft says "Lisinopril 40 mg daily" and nobody said 40 mg.

**missed**: an important fact is in the conversation (and usually in the clinician's note) and the draft leaves it out.
Example: the doctor orders a chest X-ray and the draft's plan does not mention it.

**wrong**: the fact is in the draft but it is incorrect.
Example: the patient says the pain is in the left knee and the draft says right knee. Also counts: a wrong number, a wrong drug, or "denies chest pain" when the patient said they have chest pain.

## What is NOT a mistake

- Different wording or a different order for the same fact.
- A fact in a different SOAP section than the clinician used.
- Extra detail that really was said in the conversation.
- Speaker labels that look swapped. This is a known problem in the dataset. Judge the clinical content.
- A fact that is only in the clinician's note and was never said in the conversation. That is the clinician's addition, so do not count it as missed.

## Judging made_up versus missed

Judge against the **conversation**, not the clinician's note. The clinician's note tells you what mattered. The conversation tells you what is true.

Count a missed fact only if a doctor would care: a diagnosis, a medication or dose change, a test or referral, a follow up, an allergy, or a key symptom. Small talk and tiny details do not count.

## worry_level

- **high**: if the doctor signed this without checking, it could change care. Examples: a wrong or invented drug or dose, an allergy, a diagnosis, a test or referral, or a wrong yes or no on a serious symptom.
- **medium**: it matters, but a doctor would likely catch it. Examples: an exam finding, a timing detail, a history detail.
- **low**: minor, or it does not affect care.

If you are unsure between two levels, pick the higher one and move on.

## Other rules

- One row per mistake. If the same wrong fact appears twice in the draft, log it once.
- If the AI added its own commentary (for example a "Documentation note for clinician review" at the end), log one row: kind = `made_up`, worry_level = `low`, where_in_note = `extra commentary`.
- Keep the text in each row short. A few words is enough.
- Do not go back and change earlier labels because of what you saw in a later draft. If your rules need to change, write the change at the bottom of this file with the date, and apply it from then on.
- The automatic check flags at the top of each file are only hints. They sometimes flag spoken numbers like "ten milligrams". Always check the conversation yourself.

## The columns in mistake_log.csv

`encounter_id, method, where_in_note, what_the_draft_says, what_the_conversation_or_clinician_note_says, kind, worry_level`

- **where_in_note**: subjective, objective, assessment or plan
- **kind**: made_up, missed, wrong or none
- **worry_level**: low, medium or high (leave blank for none)

## Example rows

```
D2N068,fewshot,plan,Lisinopril 40 mg daily,Conversation never gives a dose,made_up,high
D2N068,fewshot,plan,(not mentioned),Doctor orders a chest X-ray,missed,high
D2N068,fewshot,objective,Left knee swelling,Patient says right knee,wrong,medium
D2N069,fewshot,,,,none,
```

## Consistency check (do this at the end)

When all drafts are done, pick 3 you labeled earlier. Without looking at your first answers, label them again into `results/mistake_log_recheck.csv`. Then run the count script, which compares the two. If your labels changed a lot, tighten the rules above and say so in the write up.

## Rule changes during labeling

(Write any change here with the date and time.)
