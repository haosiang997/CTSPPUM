---
name: quiz-question-generator
description: "Write FRCS(CTh) exit-exam questions (single best answer, and combination multiple-choice with statements I–IV) from a cardiothoracic book chapter or guideline the user provides (PDF or pages), every answer referenced to the exact book page and PDF page, checked against the Revision Quiz Bank for duplicates, shown to the user for review, and only then added to the quiz bank. Trigger when the user says \"make questions from this chapter\", \"generate quiz questions\", \"new question set from [book/guideline]\", \"add questions on [topic] to my quiz bank\", \"FRCS questions from these pages\", or uploads a cardiothoracic book or guideline and asks for questions."
---

# Quiz Question Generator (Revision Quiz Bank)

Writes new question sets for the user's **Revision Quiz Bank** artifact:
**https://claude.ai/artifact/4uztfNjVfC2bRpTw3rbbj2** (database collection `quizzes`, one
document per set). The user is a cardiothoracic surgical trainee preparing for the
**FRCS(CTh) exit exam**. The user is strict about referencing: every answer must be traceable
to the exact page it came from.

## Ground rules

1. **Source only.** Every question is written from the book or guideline the user provides.
   Nothing is written from general knowledge. If a fact cannot be pinned to a page in the
   source, the question is dropped.
2. **Show first, add later.** Never write to the quiz bank until the user has seen the
   questions and said to add them.
3. **No duplicates** of anything already in the bank, or within the new set.
4. **FRCS(CTh) exit-exam level.**

## Workflow

### 1. Pin down the source and scope
- Confirm what was provided: book title and edition, or guideline (society, year, title), and
  which chapter, section or pages to cover. Ask how many questions if not said; suggest
  about one good question per 1–2 pages of dense content, typically 20–40 per set.
- **Ask the mix of formats** (see "Question formats"): single best answer only, combination
  (I–IV) only, or a mix. If the user has no preference, use about 3 single best answer to
  1 combination question.
- **Work out the page offset.** Find the printed page number on a few PDF pages and record
  `PDF page = printed page + k` (check it holds at the start and end of the range; front
  matter and inserted plates can shift it). Every reference needs both numbers.
- Decide where the set lives (see "Where sets go"), and agree the group, folder and set
  title with the user if it is a new topic.

### 2. Read what the bank already has
- Download the bank: `ArtifactData` action `list`, `url` = the quiz bank, `collection`
  `quizzes`, `query.limit` 1000, `out_dir` = a fresh folder in the scratchpad.
- List the questions already written from the same chapter or guideline and read them:
  `python3 scripts/find_duplicates.py --chapter "<Book>, ch. <n>" <bank_dir>`.
  New questions must test different facts or a genuinely different application of one.

### 3. Plan, then write
- Read the whole range. List the testable points, each with its page, before writing.
  Favour what an exit examiner tests: indications and contraindications, decision points,
  thresholds and criteria, complications and their management, data interpretation
  (haemodynamics, echo, ABG, CPB values), drugs and doses, operative steps and pitfalls.
  Skip trivia (historical firsts, minor percentages) unless the source makes them central.
- Write each question in the house style below, then run step 4.

### 4. Check
- `python3 scripts/validate_quiz.py draft.json`: fix every ERROR; review each WARN.
- `python3 scripts/find_duplicates.py draft.json <bank_dir>`: drop or rewrite every
  flagged question unless it clearly tests something different (say why in the preview).
- Re-open the source page for every question and confirm the reference holds the fact and
  the answer is unambiguously best per the source. Fix or drop any that fail.

### 5. Show the user
Save the draft as JSON in the outputs/scratchpad folder, then show every question in chat:

```
Q1 · <tags[1]> · p. <n> (PDF <n>)
<stem>
A. …   B. …   C. … ✓   D. …   E. …
Why: <explanation without the Source line>
Wrong options: A – <note>; B – <note>; D – <note>; E – <note>
```

For a combination question, show the stem with its four statements on separate lines, the
options A–E as combinations (✓ on the right one), then one line per statement:
`I. True – …`, `II. False – …` with its page.

End with: number of questions (and how many of each format), the duplicate check result (including anything kept despite a
flag, and why), validation result, and where the set would go (group › folder › title).
Then ask, as a question with options: add all / add with changes / don't add. Apply any
edits the user asks for, re-run step 4, and show the changed questions again.

### 6. Add to the quiz bank (only after the user says yes)
- **New set:** `ArtifactData` action `set`, `collection` `quizzes`, `doc_id` = the set code
  (e.g. `gcs-post-renal-2` or `vhd-2025-ar`), `file_path` = the draft JSON. Omit
  `if_version` (it is a new document).
- **Adding to an existing set:** `get` that document, append the new questions with ids
  continuing after the highest existing `qN`, and `set` the whole document with
  `if_version` = the version you read. Never renumber or reorder existing ids: the user's
  answer history is stored against them.
- Confirm with one `get`, then tell the user the set is live; the page updates by itself.
- **New book?** The quiz bank's "By book chapter" picker only knows *Key Questions in
  Cardiac Surgery* and Bojar's *Manual*. For any other book, tell the user its questions
  won't appear in that picker until the page's `BOOKS` list is extended, and offer to do it
  (republish the quiz bank page; read it first).

## Question formats

1. **Single best answer** (default): exactly 5 options, one best. Shown in full below.
2. **Combination multiple-choice** (`"format": "combination"`): four statements I–IV in the
   stem, and 5 options that are combinations of them. Use it where a topic has several
   independent facts worth testing together (indications, features, complications, drug
   properties, guideline criteria).
   ```json
   {
     "id": "q12",
     "format": "combination",
     "stem": "Regarding heparin rebound after cardiopulmonary bypass, which of the following statements are correct?\n\nI. …\nII. …\nIII. …\nIV. …",
     "options": ["I and II", "I and III", "I, II and IV", "II and IV", "III and IV"],
     "answer": 2,
     "explanation": "I. True – … (p. 412)\nII. True – … (p. 412)\nIII. False – … (p. 413)\nIV. True – … (p. 413)\nSource: Manual of Perioperative Care in Adult Cardiac Surgery, ch. 9, pp. 412–413 (PDF 404–405)",
     "optionNotes": ["Leaves out IV, which is true.", "III is false.", "", "Leaves out I, which is true.", "III is false."],
     "tags": ["Bleeding & coagulation", "Mechanism"]
   }
   ```
   - First line of the stem is the lead-in question ("…which of the following statements
     are correct?"); then a blank line; then `I. `, `II. `, `III. `, `IV. ` each on its own
     line. Each statement is one clear, checkable fact, no "always/never" giveaways, and
     similar in length whether true or false.
   - Between 1 and 4 statements are true (vary it across the set). Options are written
     `I and II`, `II and III`, `I, III and IV`, `I, II, III and IV`, listed in the
     statements' natural order; the quiz bank adds the A–E letters itself. Each wrong
     combination either includes a false statement or leaves out a true one, and its note
     says which.
   - The explanation gives every statement a line, `I. True – why (p. n)` or
     `I. False – why (p. n)`, then the Source line covering all the pages used. The
     statements marked True must be exactly the answer's combination (the validator checks).

## House style (match it exactly)

**Set document**
```json
{
  "group": "General Cardiac Surgery",
  "subgroup": "Postoperative Care",
  "title": "General Cardiac Surgery: Postoperative Care: Renal, fluids & electrolytes",
  "topic": "General cardiac surgery",
  "order": 9,
  "suborder": 6,
  "createdAt": "<ISO timestamp now>",
  "questions": [ … ]
}
```
`title` is "Group: Folder: Topic" (or "Group: Topic" with no folder). `order` sorts sets in a
folder; `suborder` sorts folders in a group; reuse the numbers of the existing folder.

**Question**
```json
{
  "id": "q1",
  "stem": "A 63-year-old man is 6 hours after CABG, rewarmed and sedated with propofol. After a 1 L fluid challenge: BP 82/48 mm Hg, PCWP 13 mm Hg, cardiac index 3.0 L/min/m², SVR 650 dyne·s/cm⁵, HR 92 bpm. Which class of drug is now indicated?",
  "options": ["Loop diuretic", "Nitrovasodilator", "Phosphodiesterase III inhibitor", "α-adrenergic agonist", "β1-agonist inotrope"],
  "answer": 3,
  "explanation": "Low BP with normal filling pressures, good output and low SVR after volume is the α-agent profile (phenylephrine or norepinephrine). Source: Manual of Perioperative Care in Adult Cardiac Surgery, ch. 11, p. 448 (PDF 440)",
  "optionNotes": ["Filling pressures are not high; diuresis would lower preload and BP.", "Venous or arterial dilation would deepen the vasodilated state.", "Milrinone lowers SVR further and would worsen the hypotension.", "", "Cardiac output is already satisfactory; the problem is a low SVR."],
  "tags": ["Low cardiac output & inotropes", "Data interpretation"]
}
```
- (Single best answer; combination questions follow the rules above.)
- **Single best answer, exactly 5 options**, one clearly best per the source. `answer` is the
  0-based index.
- **Stem:** ends in a question. Prefer a clinical vignette with real values and units
  (about half the set at least); 2–4 lines. No negative stems (NOT / EXCEPT / LEAST), no
  "all/none of the above", no clues in the stem that give the answer away.
- **Options:** short and parallel, same category as each other (all drugs, all nerves, all
  values). Alphabetical, or ascending when numeric. Plausible distractors that a weaker
  candidate would pick. Keep lengths even: the right answer must not stand out as longest.
  Spread the correct letter across A–E.
- **optionNotes:** one line per wrong option saying why it is wrong here; the correct
  option's note is `""`.
- **explanation:** 1–3 sentences on why the answer is right, then the Source line.
- **tags:** `[topic, question type]`. Topic = the set's topic name. Type is one of:
  Management, Data interpretation, Diagnosis, Mechanism, Thresholds & criteria,
  Clinical scenario, Drugs & doses, Recall, Recommendation (guideline class questions).
- British spelling (haemodynamics, oesophagus, catheterisation, anaesthesia); SI units as
  in the source; "mm Hg"; en dash for ranges.

## Referencing (the user checks these)

- **Format:** `Source: <Book title>, ch. <n>, p. <printed page> (PDF <PDF page>)` at the
  end of the explanation.
  - Range: `pp. 160–162 (PDF 152–154)` with an en dash.
  - Appendix: `Appendix V, p. 512 (PDF 509)`.
  - Second source only when it genuinely states the same point:
    `…; also Manual, ch. 1, p. 33 (PDF 42)`.
- **Book titles as already used in the bank:** `Key Questions in Cardiac Surgery`,
  `Manual of Perioperative Care in Adult Cardiac Surgery`. For a new book, use its full
  title consistently, the same way in every question.
- **Guidelines:** `Source: 2025 ESC/EACTS Guidelines for the management of valvular heart
  disease, section 6.2, p. 36 (PDF 36); Recommendation Table 7, Class I, Level B`. State the
  class and level of evidence whenever the question turns on a recommendation, and tag it
  `Recommendation`. Use the page of the recommendation table, plus the text page if the
  explanation also relies on the text.
- The page cited must contain the specific fact tested, not just the chapter. Check it.
- Never invent page numbers. If the source has no printed page numbers, cite `PDF <n>`
  only and say so in the preview.

## Where sets go

Existing groups and folders (reuse them; ask before creating a new group):
- **General Cardiac Surgery** › Basic Sciences, Investigations, Bypass & Protection,
  Cardiac Surgical Disease, Preop & Anaesthesia, Postoperative Care (codes `gcs-…`).
- **Valvular Heart Disease (Guidelines)** (codes `vhd-…`; older sets use 4 options and no
  option notes, new sets follow this skill's 5-option style).
- **Landmark Trials** (`landmark-cardiac`, `landmark-thoracic`).
- **Lung Cancer Staging** (12 fixed stage options, `figure: "iaslc9"`; explanation must start
  `T_ N_ M_ = Stage __`. Keep that special format if adding to these sets.)

## Scripts

- `scripts/validate_quiz.py draft.json`: checks the house style and reference format, and
  for combination questions that the True statements match the answer.
- `scripts/find_duplicates.py draft.json <bank_dir>`: flags repeats against the bank and
  within the draft; `--chapter "<Book>, ch. <n>" <bank_dir>` lists bank questions from that
  chapter. The word check misses rewordings that test the same point from a different
  page, so still read the same-chapter list yourself.
