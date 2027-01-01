"""Module 4, the passive: is made / was made, is being made / has been made."""
import re

from .noise import PAST_TIME, Item, cap, change, free, inflect, places, remove, text, verb

BE = {"am", "is", "are", "was", "were", "been", "being", "isn't", "aren't", "wasn't", "weren't", "be"}
ADJECTIVE = {"open", "close", "clean", "clear", "empty", "warm", "dry", "free", "please", "interest", "tire", "marry", "finish"}
NOW = re.compile(r"\b(now|at the moment|today)\b", re.I)


def pairs(s, r, test=lambda b, v: True):
    """(place of be, place of the third form), in a random order."""
    out = []
    for v in range(1, len(s)):
        if s[v].tag == "VBN" and verb(s[v]):
            b = next((k for k in range(v - 1, -1, -1) if s[k].low in BE and s[k].head is s[v] and s[k].dep == "auxpass"), -1)
            if b >= 0 and free(s, b, v) and test(b, v):
                out.append((b, v))
    r.shuffle(out)
    return out


def by(s, v):
    return next((i for i in range(v + 1, min(v + 6, len(s))) if s[i].low == "by"), -1)


def thing(s, b):
    """The subject is not a person's pronoun: "he killed" could be right."""
    return b and s[b - 1].low in ("it", "this", "that") or b and s[b - 1].tag in ("NN", "NNS")


def no_be_passive(s, r):  # the office cleaned every day, the house built in 1900
    for b, v in pairs(s, r, lambda b, v: thing(s, b) and s[b].low in ("is", "are", "was", "were") and s[-1].w != "?"):
        return remove(s, b, f"INS:{s[b].low}")


def base_passive(s, r):  # it is make in Japan, the window was break
    for b, v in pairs(s, r, lambda b, v: s[v].low != "born" and (s[v].lemma not in ADJECTIVE or by(s, v) > 0)):
        return change(s, v, s[v].lemma, "FORM:en")


def past_passive(s, r):  # my bag was stole
    for b, v in pairs(s, r):
        if s[v].low != "born" and inflect(s[v].lemma, "VBD") != s[v].low:
            return change(s, v, inflect(s[v].lemma, "VBD"), "FORM:en")


def ing_passive(s, r):  # this cheese is making by my uncle
    for b, v in pairs(s, r, lambda b, v: s[b].low != "being" and (by(s, v) > 0 or s[b].low == "been" and thing(s, b - 1))):
        return change(s, v, inflect(s[v].lemma, "VBG"), "FORM:en")


def did_passive(s, r):  # when did this house built? it didn't built here
    for b, v in pairs(s, r, lambda b, v: s[b].low in ("is", "are", "was", "were", "isn't", "aren't", "wasn't", "weren't")):
        w, asks = s[b].low, s[-1].w == "?" and b < v - 1
        if not asks and "n't" not in w:
            continue
        do = ("did" if w[:2] == "wa" or w[:2] == "we" else "does" if w[:2] == "is" else "do") + ("n't" if "n't" in w else "")
        if r.random() < .4 and s[v].low != "born":
            change(s, v, s[v].lemma, "FORM:en")
        return change(s, b, do, f"REPL:{w}")


def has_passive(s, r):  # the telephone has invented in 1876
    if not (PAST_TIME.search(text(s)) or re.search(r"\bin \d{4}\b|\bby\b", text(s))):
        return False
    for b, v in pairs(s, r, lambda b, v: s[b].low in ("was", "were") and v == b + 1 and thing(s, b)):
        return change(s, b, "has" if s[b].low == "was" else "have", f"REPL:{s[b].low}")


def is_for_was_passive(s, r):  # this bridge is built in 1850
    if not (PAST_TIME.search(text(s)) or re.search(r"\bin \d{4}\b", text(s))):
        return False
    for b, v in pairs(s, r, lambda b, v: s[b].low in ("was", "were", "wasn't", "weren't")):
        w = s[b].low
        return change(s, b, ("am" if b and s[b - 1].low == "i" and w == "was" else "is" if w[:3] == "was" else "are") + ("n't" if "n't" in w else ""), f"REPL:{w}")


def from_by(s, r):  # it was written from my father
    for b, v in pairs(s, r, lambda b, v: by(s, v) > 0 and s[by(s, v)].dep == "agent"):
        return change(s, by(s, v), r.choice(["from", "from", "with", "of"]), "REPL:by")


def no_by(s, r):  # it was written my father
    for b, v in pairs(s, r, lambda b, v: by(s, v) == v + 1 and s[v + 1].dep == "agent"):
        return remove(s, v + 1, "INS:by")


def no_being(s, r):  # the road is repaired now; it is been repaired; it is be repaired
    for b, v in pairs(s, r, lambda b, v: s[b].low == "being"):
        if NOW.search(text(s)) and v == b + 1 and s[b - 1].low in ("is", "are") and r.random() < .5:
            return remove(s, b, "INS:being")
        return change(s, b, r.choice(["been", "be"]), "REPL:being")


def no_been_passive(s, r):  # the walls have painted; it has being sold; it has be sold
    for b, v in pairs(s, r, lambda b, v: s[b].low == "been" and s[b - 1].low in ("have", "has", "haven't", "hasn't", "already", "just", "not", "never")):
        if v == b + 1 and b > 1 and (s[b - 2].tag in ("NN", "NNS") or s[b - 2].low == "it") and r.random() < .6:
            return remove(s, b, "INS:been")
        return change(s, b, r.choice(["being", "be"]), "REPL:been")


def order_passive(s, r):  # when this bridge was built?
    if s[-1].w != "?":
        return False
    for b, v in pairs(s, r, lambda b, v: s[b].low in ("is", "are", "was", "were") and v > b + 1):
        j = v - 1
        be = s[b]
        if s[j].tag not in ("NN", "NNS", "NNP", "PRP") or not free(s, *range(b, v + 1)):
            continue
        del s[b]
        if b == 0:
            s[0].w = cap("X", s[0].w)
        if j == b + 1:  # they are neighbours: one move
            s.insert(j, be)
            be.w = be.low
            s[b].label = "SWAP"
            return True
        s[b].label = f"INS:{be.low}"
        s.insert(j, Item(be.low, "be", be.tag, "", None, "DEL"))
        return True


MORE = re.compile(r"\b(is|are|was|were|be|been|being|isn't|aren't|wasn't|weren't) (\w+ )?(\w+ed|built|made|written|stolen|found|broken|taken|given|sold|sent|told|done|cut|caught|kept|held|spoken|seen|shown|known|grown|eaten|hidden|chosen|driven|bitten|thrown|worn|torn|born|bought|brought|taught|left|lost|paid|put|hit|hurt)\b|\b(is|are|was|were|been|being) (\w+ )?\w+(ed|en|t|de|ne|ld) by\b|\b(is|are|was|were) being\b|\b(has|have) been \w+ed\b", re.I)
WANTED = re.compile(r"\b(is|are|was|were) being \w+(ed|en|t|de|ne|ld)\b|\b(was|were) (built|made|written|stolen|found|broken|painted|invented|taken|given|cleaned|invited|sold|sent)\b", re.I)
MISTAKES = {no_be_passive: 10, base_passive: 11, past_passive: 12, ing_passive: 8, did_passive: 25, has_passive: 10, is_for_was_passive: 10,
            from_by: 28, no_by: 6, no_being: 40, no_been_passive: 25, order_passive: 25}
