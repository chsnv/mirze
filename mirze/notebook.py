"""Mirzə's notebook: what it suspects but was never taught.

Every bold guess is written to out/defter.tsv. When the same kind of mistake is seen in several sentences, it is shown
to the owner; what they approve goes to lessons/defter.tsv, and the next training makes examples from it.
A line there has only the kind of mistake and the words next to it, never the sentence of a learner.
"""
import collections
import pathlib

from .fix import forms
from .words import LABELS

SEEN = pathlib.Path("out/defter.tsv")
NO = pathlib.Path("out/defter-yox.tsv")
LESSONS = pathlib.Path("lessons/defter.tsv")
ENOUGH = 3  # so many different sentences


def is_verb(w):
    return w in forms()["verbs"] or w in ("be", "do", "have")


def pattern(sense, words, change):
    """→ (kind, wrong, right, words before, words after): what the mistake is outside this one sentence; None if it says too little.
    <verb> stands for any verb in its plain form."""
    kind, i, a, b = change
    t = [w.lower() for w in words]
    before = t[i - 1] if i else ""
    rest = t[i + len(a.split()):]
    after = rest[0] if rest and rest[0][0].isalnum() else ""
    if kind in ("SWAP", "FORM") or " " in b or kind != "DEL" and f"{kind}:{b}" not in LABELS:
        return None  # order and forms belong to one sentence only
    if kind == "DEL":
        return (kind, a, "", before, "<verb>" if is_verb(after) else after) if before and after else None
    if kind == "INS":
        return (kind, "", b, before, after) if before and after else None
    # one word for another: which neighbour shows it best?
    options = [((before, ""), (before, b), (before, a))] if before else []
    if after:
        options.append((("", after), (b, after), (a, after)))
        if len(rest) > 1 and rest[1].isalpha():
            options.append((("", f"{after} {rest[1]}"), (b, after, rest[1]), (a, after, rest[1])))
    best = max(options, key=lambda o: sense.often(*o[1]) / (sense.often(*o[2]) + 1), default=None)
    return (kind, a, b, *best[0]) if best else None


def shown(p):
    """The pattern as a person reads it: "don't to … → don't …"."""
    _, a, b, before, after = p
    after = after.replace("<verb>", "(fel)")
    return " → ".join(" ".join(x for x in ("…", before, w, after, "…") if x) for w in (a, b))


def lines(file):
    return [l.split("\t") for l in file.read_text().split("\n") if l] if file.exists() else []


def write(sentence, better, p):
    rows = lines(SEEN)
    if p and [sentence, *p] not in [[r[0], *r[2:]] for r in rows]:
        with SEEN.open("a") as f:
            f.write("\t".join([sentence, better, *p]) + "\n")


def answered():
    return {tuple(r) for file in (NO, LESSONS) for r in lines(file)}


def pages():
    """→ [(pattern, [(sentence, better)])] that nobody has answered yet, the most frequent first."""
    out, done = collections.defaultdict(list), answered()
    for sentence, better, *p in lines(SEEN):
        if tuple(p) not in done:
            out[tuple(p)].append((sentence, better))
    return sorted(out.items(), key=lambda x: -len(x[1]))


def answer(p, yes):
    file = LESSONS if yes else NO
    file.parent.mkdir(exist_ok=True)
    with file.open("a") as f:
        f.write("\t".join(p) + "\n")
