"""Module 17: a nice day, quickly, older than, as old as, the oldest, enough, too."""
import re

from .fix import adjective, compare, is_long
from .noise import Item, add, change, free, places, remove, text

LOOK = {"look", "feel", "sound", "smell", "taste", "seem", "be", "become", "get"}
GROUP = {"world", "class", "city", "country", "family", "town", "school", "team", "village", "room"}


def girl_beautiful(s, r):  # a girl beautiful
    for i in places(s, r, lambda i: i and i + 2 < len(s) and s[i].tag == "JJ" and s[i + 1].tag in ("NN", "NNS") and s[i].head is s[i + 1] and s[i - 1].tag in ("DT", "PRP$", "VBP", "VBZ", "VBD", "VB", "IN") and s[i + 2].tag not in ("NN", "NNS", "POS")
                    and s[i].low not in ("other", "last", "next", "same", "many", "few", "own", "such", "much", "little", "enough", "first") and "-" not in text(s)):
        if free(s, i, i + 1):
            s[i], s[i + 1] = s[i + 1], s[i]
            s[i].label = "SWAP"
            return True


def looks_sadly(s, r):  # she looks sadly, he is carefully
    for i in places(s, r, lambda i: i and s[i].tag == "JJ" and s[i].dep == "acomp" and s[i].low.isalpha()):
        k = i - 2 if s[i - 1].low in ("very", "so", "really", "too") else i - 1
        w = s[i].low
        if s[k].lemma not in LOOK or s[k].lemma in ("be", "get", "become") and r.random() < .6:
            continue
        ly = "well" if w == "good" and s[k].lemma != "feel" else w[:-1] + "ily" if re.search(r"[^aeiou]y$", w) else w[:-1] + "y" if re.search(r"[^aeiou]le$", w) else w + "ly"
        if w in ("well", "ill", "like", "fine", "able", "late", "early", "ready", "afraid", "old", "young", "big", "small", "tall", "alone", "asleep", "sick", "hungry", "tired", "due", "sure") or w.endswith(("ly", "ed", "ing", "ic")) or adjective(ly) != w:
            continue
        return change(s, i, ly, "FORM:adj")


def hardly(s, r):  # he works hardly, runs fastly
    for i in places(s, r, lambda i: i and s[i].tag == "RB" and s[i].low in ("hard", "fast", "late") and s[i].dep in ("advmod", "acomp")):
        if s[i].low != "late" or s[i - 1].tag[:1] == "V" and s[i - 1].lemma != "be":
            return change(s, i, s[i].low + "ly", "FORM:adj")


def well_book(s, r):  # a really well book
    for i in places(s, r, lambda i: i and s[i].low == "good" and s[i].tag == "JJ" and i + 1 < len(s) and (s[i + 1].tag in ("NN", "NNS") or s[i - 1].lemma == "be" and s[i + 1].low != "enough")):
        return change(s, i, "well", "FORM:adj")


def gooder(s, r):  # gooder, expensiver, the beautifulest
    for i in places(s, r, lambda i: s[i].low in ("better", "worse", "best", "worst") and s[i].tag in ("JJR", "JJS")):
        best = s[i].tag == "JJS"
        return change(s, i, {"better": "gooder", "best": "goodest", "worse": "badder", "worst": "baddest"}[s[i].low], "FORM:est" if best else "FORM:er")
    for i in places(s, r, lambda i: i + 1 < len(s) and s[i].low in ("more", "most") and s[i + 1].tag == "JJ" and s[i + 1].low.isalpha()):
        w, best = s[i + 1].low, s[i].low == "most"
        bad = w + ("est" if best else "er")[w.endswith("e"):]
        label = "FORM:est" if best else "FORM:er"
        if not free(s, i, i + 1) or i == 0 or not is_long(w) or adjective(bad) != w or not best and "than" not in {x.low for x in s[i:]}:
            continue
        if r.random() < .5:
            bad = w  # this is expensive than that
        s[i + 1].w, s[i + 1].label = bad, label
        del s[i]
        return True


def tall_than(s, r):  # she is tall than me
    for i in places(s, r, lambda i: s[i].tag == "JJR" and s[i].low.endswith("er") and i + 1 < len(s) and s[i + 1].low == "than" and s[i].low not in ("better", "rather", "other")):
        w = adjective(s[i].low)
        if compare(w, False) == s[i].low:
            return change(s, i, w, "FORM:er")


def than_that(s, r):  # taller that me, older as me
    for i in places(s, r, lambda i: i and s[i].low == "than" and "rather" not in s[i - 1].low):
        return change(s, i, r.choice(["that", "as", "then", "from", "like"]), "REPL:than")


def as_than(s, r):  # as tall than me, as taller as me, tall as me
    for i in places(s, r, lambda i: i + 2 < len(s) and s[i].low == "as" and s[i + 1].tag in ("JJ", "RB") and s[i + 2].low == "as" and free(s, i, i + 1, i + 2) and s[i + 1].low not in ("well", "soon", "long", "far", "much", "many")):
        k = r.random()
        if k < .4:
            return change(s, i + 2, r.choice(["than", "like", "than"]), "REPL:as")
        if k < .75 and not is_long(s[i + 1].low) and s[i + 1].tag == "JJ":
            bad = compare(s[i + 1].low, False)
            if adjective(bad) == s[i + 1].low:
                return change(s, i + 1, bad, "FORM:adj")
        return remove(s, i, "INS:as")


def same_like(s, r):  # the same like me
    for i in places(s, r, lambda i: i and s[i].low == "as" and "same" in [x.low for x in s[max(0, i - 3):i]]):
        return change(s, i, r.choice(["like", "with", "than"]), "REPL:as")


def best_of(s, r):  # the tallest boy of the class
    for i in places(s, r, lambda i: i > 2 and s[i].low == "in" and any(x.tag in ("JJS", "RBS") for x in s[max(0, i - 4):i]) and GROUP & {x.low for x in s[i + 1:i + 4]}):
        return change(s, i, "of", "REPL:in")


def enough_old(s, r):  # he isn't enough old
    for i in places(s, r, lambda i: i + 1 < len(s) and s[i].tag in ("JJ", "RB") and s[i].low not in ("not", "never", "just", "quite", "almost", "also", "only") and s[i + 1].low == "enough" and free(s, i, i + 1) and i):
        s[i], s[i + 1] = s[i + 1], s[i]
        s[i].label = "SWAP"
        return True


def too_much_hot(s, r):  # it's too much hot, very much tired
    for i in places(s, r, lambda i: i and s[i].tag == "JJ" and s[i - 1].low in ("too", "very") and s[i].low not in ("much", "many", "few", "little")):
        return add(s, i, r.choice(["much", "much", "many"]) if s[i - 1].low == "too" else "much")


def too_for(s, r):  # too hot for drink, old enough for to drive
    for i in places(s, r, lambda i: i > 1 and s[i].low == "to" and i + 1 < len(s) and s[i + 1].tag == "VB" and (s[i - 1].low == "enough" or "too" in (s[i - 2].low, s[i - 3].low if i > 2 else "") and s[i - 1].tag in ("JJ", "RB"))):
        return change(s, i, "for", "REPL:to") if r.random() < .6 else add(s, i, "for")


def very_better(s, r):  # she is very better today
    for i in places(s, r, lambda i: i + 1 < len(s) and s[i].low == "much" and s[i + 1].tag in ("JJR", "RBR") and (not i or s[i - 1].low not in ("how", "so", "as", "very"))):
        return change(s, i, r.choice(["very", "very", "so"]), "REPL:much")


MORE = re.compile(r"\b(than|enough|(the )?same|as \w+ as)\b|\btoo \w+ (to|for)\b|\b(look|feel|sound|smell|taste|seem)(s|ed)? (very |so |really )?\w+\.|\b(hard|fast|late|better|best|worse|worst)\b|\bmost \w+|\bmuch \w+er\b|\w+est\b", re.I)
WANTED = re.compile(r"\b(enough to|the same as|as \w+ as|too \w+ to|much (better|older|bigger|worse|more))\b|\bmore \w+ than\b|\bthe most \w+|\w+er than\b|\b(sounds?|smells?|tastes?|feels?|looks?) \w+\.|\bin the (world|class|family)\b", re.I)
MISTAKES = {girl_beautiful: 7, looks_sadly: 14, hardly: 12, well_book: 6, gooder: 16, tall_than: 12, than_that: 10, as_than: 25, same_like: 40, best_of: 40, enough_old: 30, too_much_hot: 10, too_for: 30, very_better: 30}
