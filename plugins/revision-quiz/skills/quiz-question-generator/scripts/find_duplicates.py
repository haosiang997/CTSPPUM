#!/usr/bin/env python3
"""Flag draft questions that repeat one already in the quiz bank, or each other.

Usage: python3 find_duplicates.py draft.json BANK_DIR [--threshold 0.45]
       python3 find_duplicates.py --chapter "Manual of Perioperative Care in Adult Cardiac Surgery, ch. 11" BANK_DIR
The --chapter form lists every bank question whose Source cites that book and chapter
(or guideline), so they can be read before writing new questions on the same material.
BANK_DIR holds the bank's quiz documents as JSON (ArtifactData list with out_dir).
A pair is flagged when the stems plus correct answers share many key words, or when
both test the same correct answer from the same source page.
"""
import json, re, sys, glob, os

STOP = set("""a an the of in on at to for with and or is are was were be been by as from that this which what
who whom whose when where why how most best next first following patient patients year old man woman after before
during his her their its it into than then there these those most likely appropriate management should would
could may can has have had not no yes per""".split())

def words(s):
    return {w for w in re.findall(r"[a-z0-9]+(?:[-'][a-z0-9]+)*", s.lower()) if w not in STOP and len(w) > 2}

def key(q):
    return words(q["stem"]) | words(q["options"][q["answer"]])

def page(q):
    m = re.search(r"Source: ([^\n]+)", q.get("explanation", ""))
    return m.group(1).split(";")[0].strip() if m else None

def jac(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0

def load_bank(d):
    out = []
    for f in glob.glob(os.path.join(d, "**", "*.json"), recursive=True):
        doc = json.load(open(f)); doc = doc.get("data", doc)
        for q in doc.get("questions", []):
            out.append((doc.get("title", os.path.basename(f)), q))
    return out

def main():
    args = sys.argv[1:]
    if args and args[0] == "--chapter":
        want = args[1].strip().rstrip(",")
        rx = re.compile(re.escape(want) + r"(?!\d)")
        hits = [(t, q) for t, q in load_bank(args[2]) if rx.search(q.get("explanation", ""))]
        for t, q in hits:
            print(f"- [{t} {q['id']}] {q['stem']}  -> {q['options'][q['answer']]}")
        print(f"{len(hits)} bank questions cite '{want}'")
        return
    th = 0.45
    if "--threshold" in args:
        i = args.index("--threshold"); th = float(args[i + 1]); del args[i:i + 2]
    draft = json.load(open(args[0]))
    bank = load_bank(args[1])
    bk = [(t, q, key(q), page(q), q["options"][q["answer"]].strip().lower()) for t, q in bank]
    dq = draft["questions"]
    hits = 0
    for i, q in enumerate(dq):
        k, p, a = key(q), page(q), q["options"][q["answer"]].strip().lower()
        best = None
        for t, bq, bkk, bp, ba in bk:
            s = jac(k, bkk)
            same = p and bp and p == bp and a == ba
            if s >= th or same:
                if not best or s > best[0]:
                    best = (s, t, bq, same)
        for j in range(i):
            s = jac(k, key(dq[j]))
            if s >= th:
                print(f"DUP-IN-DRAFT {q['id']} ~ {dq[j]['id']} ({s:.2f})\n   {q['stem'][:110]}\n   {dq[j]['stem'][:110]}")
                hits += 1
        if best:
            hits += 1
            why = "same answer, same source page" if best[3] else f"similarity {best[0]:.2f}"
            print(f"DUP-IN-BANK {q['id']} ({why}) vs '{best[1]}' {best[2].get('id')}\n   new : {q['stem'][:110]}\n   bank: {best[2]['stem'][:110]}")
    print(f"{len(dq)} draft questions vs {len(bank)} in the bank: {hits} possible duplicates")

if __name__ == "__main__":
    main()
