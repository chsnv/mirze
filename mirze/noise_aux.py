"""Module 9: yes I am / no I don't, isn't it?, too / either, so am I / neither do I, isn't / haven't / don't."""
import re

from .noise import SUBJECT, Item, change, free, places, text

YES = ["am", "is", "are", "was", "were", "do", "does", "did", "have", "has", "can", "will", "would", "should", "could"]
NO = ["isn't", "aren't", "wasn't", "weren't", "don't", "doesn't", "didn't", "haven't", "hasn't", "can't", "won't", "wouldn't", "shouldn't", "couldn't"]
THIRD = {"he", "she", "it"}


def fits(aux, who):
    """Could this helping word stand with this person at all?"""
    a = aux.removesuffix("n't")
    if who == "i":
        return aux not in ("is", "are", "were", "does", "has", "isn't", "aren't", "weren't", "doesn't", "hasn't")
    if who in THIRD:
        return a not in ("am", "are", "were", "do", "have")
    return a not in ("am", "is", "was", "does", "has")


def other(aux, who, r):
    """A wrong helping word of the kind that learners take."""
    pool = [x for x in (NO if "n't" in aux else YES) if x != aux and fits(x, who)]
    usual = [x for x in pool if x in ("is", "are", "am", "do", "does", "isn't", "aren't", "don't", "doesn't", "didn't", "did")]
    return r.choice(usual or pool)


def tag_other(s, r):  # you like tea, aren't you?
    if len(s) < 6 or s[-1].w != "?" or s[-4].w != "," or s[-2].low not in SUBJECT or s[-3].low not in YES + NO or not free(s, len(s) - 3):
        return False
    w = s[-3].low
    if r.random() < .25 and ("n't" in w and w[:-3] in YES or w + "n't" in NO):  # the same sign twice: it is cold, is it?
        new = w[:-3] if "n't" in w else w + "n't"
        if re.search(r"n't|\b(not|never|nobody|nothing|no|let's|shall)\b", text(s[:-4]), re.I) is None or "n't" not in w:
            return change(s, len(s) - 3, new, f"REPL:{w}")
    return change(s, len(s) - 3, other(w, s[-2].low, r), f"REPL:{w}")


def too_either(s, r):  # I don't like it too; she is happy either
    for i in places(s, r, lambda i: s[i].low in ("too", "either") and i == len(s) - 2 and i > 2 and s[-1].w in ".!"):
        no = re.search(r"n't\b|\b(not|never)\b", text(s), re.I)
        if s[i].low == "either" and no:
            return change(s, i, r.choice(["too", "too", "also"]), "REPL:either")
        if s[i].low == "too" and not no:
            return change(s, i, "either", "REPL:too")


def so_places(s, r):
    return places(s, r, lambda i: i + 2 < len(s) and s[i].low in ("so", "neither", "nor") and s[i + 1].low in YES and s[i + 2].tag in ("PRP", "NNP", "NN", "DT", "PRP$") and free(s, i + 1, i + 2) and (i == 0 or s[i - 1].w in ".,!?;" or s[i - 1].low in ("and", "but")))


def so_i_am(s, r):  # so I do, neither I am
    for i in so_places(s, r):
        if s[i + 2].tag != "PRP" or i + 3 < len(s) and s[i + 3].w not in ".!,":
            continue
        s[i + 1], s[i + 2] = s[i + 2], s[i + 1]
        s[i + 1].label = "SWAP"
        return True


def so_other(s, r):  # I like dogs. So am I; I'm tired. So do I
    for i in so_places(s, r):
        if i and s[i + 2].tag == "PRP" and s[i + 2].low in SUBJECT and (i + 3 == len(s) or s[i + 3].w in ".!,"):
            return change(s, i + 1, other(s[i + 1].low, s[i + 2].low, r), f"REPL:{s[i + 1].low}")


def so_neither(s, r):  # I don't smoke. So do I; neither don't I
    for i in so_places(s, r):
        w = s[i].low
        before = text(s[:i])
        no = re.search(r"n't\b|\b(not|never)\b", before, re.I)
        if w == "neither" and r.random() < .4 and s[i + 1].low + "n't" in NO:
            return change(s, i + 1, s[i + 1].low + "n't", f"REPL:{s[i + 1].low}")
        if i and (w == "neither" and no or w == "so" and not no and len(before) > 5):
            return change(s, i, "so" if w == "neither" else "neither", f"REPL:{w}")


def short_other(s, r):  # are you tired? yes, I do
    for i in places(s, r, lambda i: 2 < i + 1 < len(s) and s[i].low in YES + NO and s[i - 1].low in SUBJECT and s[i + 1].w in ".!" and s[i - 2].w == "," and s[i - 3].low in ("yes", "no")):
        if "?" in {x.w for x in s[:i]}:
            return change(s, i, other(s[i].low, s[i - 1].low, r), f"REPL:{s[i].low}")


def not_for_dont(s, r):  # I not know, she not has come; he no can swim
    for i in places(s, r, lambda i: i and s[i].low in ("don't", "doesn't", "didn't", "can't", "won't", "haven't", "hasn't", "isn't", "aren't", "wasn't") and s[-1].w != "?" and (s[i - 1].low in SUBJECT or s[i - 1].tag in ("NN", "NNP", "NNS"))):
        w = s[i].low
        if r.random() < .6 or w not in ("can't", "won't", "haven't", "hasn't"):
            return change(s, i, r.choice(["not", "not", "no"]), f"REPL:{w}")
        help_ = {"can't": "can", "won't": "will", "haven't": "have", "hasn't": "has"}[w]
        s.insert(i + 1, Item(help_, help_, "", "", None, "DEL"))
        return change(s, i, "not", f"REPL:{w}")


MORE = re.compile(r", \w+(n't)? (i|you|he|she|it|we|they)\?$|\b(so|neither|nor) (do|does|did|am|is|are|was|were|have|has|can|will|would) \w+|n't\b.*\beither\.$|\btoo\.$|\b(yes|no), (i|he|she|it|we|they) \w+(n't)?[.!]", re.I)
WANTED = re.compile(r"(^|[.!?] )(so|neither) (do|does|did|am|is|are|was|were|have|has|can|will|would) \w+|n't\b.*\beither\.$|\b(yes|no), (i|he|she|it|we|they) \w+(n't)?[.!]", re.I)
MISTAKES = {tag_other: 30, too_either: 30, so_i_am: 20, so_other: 20, so_neither: 20, short_other: 30, not_for_dont: 3}
