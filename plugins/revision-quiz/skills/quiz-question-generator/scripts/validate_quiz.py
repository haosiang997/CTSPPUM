#!/usr/bin/env python3
"""Check a draft quiz set against the Revision Quiz Bank house style.

Usage: python3 validate_quiz.py draft.json
Exit code 1 if any ERROR is found; WARN lines are for the author to review.
"""
import json, re, sys, collections

BANNED = re.compile(r"\b(NOT|EXCEPT|LEAST|FALSE)\b")
SOURCE = re.compile(r"Source: [^\n]+?, (?:p\. \d+|pp\. \d+–\d+) \(PDF \d+(?:–\d+)?\)")
TYPES = {"Management", "Data interpretation", "Diagnosis", "Mechanism", "Thresholds & criteria",
         "Clinical scenario", "Drugs & doses", "Recall", "Recommendation"}

def num_key(s):
    m = re.match(r"\s*[<>≤≥~]?\s*(-?\d+(?:\.\d+)?)", s)
    return float(m.group(1)) if m else None

ROMAN = ["I", "II", "III", "IV"]

def combo(text):
    """'I, III and IV' -> {'I','III','IV'}; None if not a pure combination of I–IV."""
    parts = [p for p in re.split(r"\s*(?:,|and|&)\s*", text.strip()) if p]
    return set(parts) if parts and all(p in ROMAN for p in parts) else None

def check_combination(tag, q, errs):
    """Combination (multiple-true) question: statements I–IV in the stem, options are sets of them."""
    stem, opts, ans, expl = q["stem"], q["options"], q["answer"], q.get("explanation", "")
    lead, _, body = stem.partition("\n")
    if not lead.rstrip().endswith("?"):
        errs.append(f"{tag}: combination lead-in (first line) must end with a question mark")
    found = re.findall(r"^(I|II|III|IV)\.\s+\S", body, re.M)
    if found != ROMAN:
        errs.append(f"{tag}: stem must list statements on their own lines as 'I. …', 'II. …', 'III. …', 'IV. …'")
    sets = [combo(o) for o in opts]
    if any(x is None for x in sets):
        errs.append(f"{tag}: every option must be a combination such as 'I and II' or 'I, III and IV'")
        return
    if len({frozenset(x) for x in sets}) != len(sets):
        errs.append(f"{tag}: two options are the same combination")
    truth = {}
    for r in ROMAN:
        m = re.search(rf"^{r}\.\s*(True|False)\b", expl, re.M)
        if not m:
            errs.append(f"{tag}: explanation needs a line '{r}. True – …' or '{r}. False – …'")
        else:
            truth[r] = m.group(1) == "True"
    if len(truth) == 4:
        true_set = {r for r, t in truth.items() if t}
        if not true_set:
            errs.append(f"{tag}: at least one statement must be true")
        elif true_set != sets[ans]:
            errs.append(f"{tag}: answer is {sorted(sets[ans])} but the explanation marks {sorted(true_set)} true")

def ordered(opts):
    nums = [num_key(o) for o in opts]
    if all(n is not None for n in nums):
        return nums == sorted(nums)
    low = [o.lower() for o in opts]
    return low == sorted(low)

def main(path):
    d = json.load(open(path))
    errs, warns = [], []
    for k in ("title", "group", "topic", "questions"):
        if not d.get(k):
            errs.append(f"set: missing '{k}'")
    if d.get("title") and d.get("group") and not d["title"].startswith(d["group"] + ":"):
        warns.append("set: title should start with 'Group:' (e.g. 'General Cardiac Surgery: Postoperative Care: Renal')")
    qs = d.get("questions", [])
    ids = [q.get("id") for q in qs]
    if len(set(ids)) != len(ids):
        errs.append("set: duplicate question ids")
    pos, longest = collections.Counter(), 0
    for i, q in enumerate(qs, 1):
        tag = f"Q{i} ({q.get('id')})"
        stem, opts, ans = q.get("stem", ""), q.get("options", []), q.get("answer")
        notes, expl, tags = q.get("optionNotes", []), q.get("explanation", ""), q.get("tags", [])
        if not re.fullmatch(r"q\d+", str(q.get("id", ""))):
            errs.append(f"{tag}: id must look like q1, q2 …")
        is_combo = q.get("format") == "combination"
        if not is_combo and not stem.rstrip().endswith("?"):
            errs.append(f"{tag}: stem must end with a question mark")
        if BANNED.search(stem.partition("\n")[0] if is_combo else stem):
            errs.append(f"{tag}: negative stem (NOT/EXCEPT/LEAST/FALSE) is not allowed")
        if len(opts) != 5:
            errs.append(f"{tag}: needs exactly 5 options (has {len(opts)})")
        if len(set(o.strip().lower() for o in opts)) != len(opts):
            errs.append(f"{tag}: repeated option")
        if any(re.search(r"all of the above|none of the above", o, re.I) for o in opts):
            errs.append(f"{tag}: 'all/none of the above' is not allowed")
        if not isinstance(ans, int) or not 0 <= ans < len(opts):
            errs.append(f"{tag}: answer must be a 0-based index into options")
            continue
        if is_combo:
            check_combination(tag, q, errs)
        elif not ordered(opts):
            warns.append(f"{tag}: options are not alphabetical / ascending; keep only if the order is deliberate")
        if len(notes) != len(opts):
            errs.append(f"{tag}: optionNotes must have one entry per option")
        else:
            if notes[ans] != "":
                errs.append(f"{tag}: the correct option's note must be empty")
            if any(not n.strip() for j, n in enumerate(notes) if j != ans):
                errs.append(f"{tag}: every wrong option needs a note")
        if not SOURCE.search(expl):
            errs.append(f"{tag}: explanation must end with 'Source: <Book or guideline>, …, p. N (PDF N)'")
        elif not expl.rstrip().split("\n")[-1].lstrip().startswith("Source:") and "Source:" not in expl[-250:]:
            warns.append(f"{tag}: put the Source line at the end of the explanation")
        if len(tags) != 2:
            errs.append(f"{tag}: tags must be [topic, question type]")
        elif tags[1] not in TYPES:
            warns.append(f"{tag}: question type '{tags[1]}' is not one of {sorted(TYPES)}")
        if "Recommendation" in tags and not re.search(r"Class (I|IIa|IIb|III)\b", expl):
            errs.append(f"{tag}: recommendation question must state the class (and level) in the explanation")
        pos[ans] += 1
        if not is_combo and max(range(len(opts)), key=lambda j: len(opts[j])) == ans:
            longest += 1
    n = len(qs)
    if n >= 10:
        top = pos.most_common(1)[0]
        if top[1] / n > 0.35:
            warns.append(f"set: answer position {chr(65+top[0])} is used {top[1]}/{n} times; spread answers out")
        if longest / n > 0.30:
            warns.append(f"set: the correct option is the longest in {longest}/{n} questions; even out option lengths")
    for e in errs: print("ERROR", e)
    for w in warns: print("WARN ", w)
    print(f"{n} questions checked: {len(errs)} errors, {len(warns)} warnings")
    sys.exit(1 if errs else 0)

if __name__ == "__main__":
    main(sys.argv[1])
