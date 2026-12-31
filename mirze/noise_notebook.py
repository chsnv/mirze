"""Makes examples from the approved pages of the notebook (lessons/defter.tsv): the mistake is put into right sentences."""
import re

from .noise import Item, change, free, places, remove
from .notebook import LESSONS, lines

NOTES = [tuple(r) for r in lines(LESSONS)]


def fits(s, i, words, step):
    """Do the words (before: step -1, after: 1) stand next to place i?"""
    words = words.split()
    for k, w in enumerate(words if step > 0 else words[::-1]):
        j = i + step * k
        if not 0 <= j < len(s) or not (s[j].tag == "VB" or s[j].tag == "VBP") if w == "<verb>" else not 0 <= j < len(s) or s[j].low != w:
            return False
    return True


def noted(s, r):
    for kind, a, b, before, after in r.sample(NOTES, len(NOTES)):
        if kind == "DEL":
            for i in places(s, r, lambda i: i and fits(s, i - 1, before, -1) and fits(s, i, after, 1)):
                s.insert(i, Item(a, a, "", "", -1, "DEL"))
                return True
        else:
            for i in places(s, r, lambda i: s[i].low == b and (not before or i and fits(s, i - 1, before, -1)) and (not after or fits(s, i + 1, after, 1))):
                if kind == "INS" and free(s, i, i + 1) and remove(s, i, f"INS:{b}") or kind == "REPL" and change(s, i, a, f"REPL:{b}"):
                    return True


def right(p):
    _, _, b, before, after = p
    return r"\b" + r"\s+".join(re.escape(x) for x in (before, b, after.replace("<verb>", "").strip()) if x)


MORE = re.compile("|".join(map(right, NOTES)) or r"(?!)", re.I)
WANTED = re.compile(r"(?!)")  # they are taken as they come: a frequent pattern must not push out the rest
MISTAKES = {noted: 1}
