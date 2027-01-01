"""Module 10: who lives here? who are you waiting for? what is it like? how long does it take? do you know where it is?"""
import re

from .noise import MODAL, SUBJECT, Item, add, cap, change, free, inflect, places, remove, text, verb
from .words import BE

WH = {"where", "what", "why", "who", "when", "how", "which", "if", "whether"}
KNOW = set("know tell remember wonder ask understand sure see idea explain say show forget guess".split())
OBJECT = {"me", "him", "her", "us", "them", "you", "tom", "mary"}
# "What are you thinking?" and "Where are you?" are right too, so only these
NEEDS = {("wait", "for"), ("look", "for"), ("look", "at"), ("talk", "to"), ("listen", "to"), ("belong", "to"), ("afraid", "of"), ("interested", "in"), ("good", "at"),
         ("play", "with"), ("go", "with"), ("come", "from"), ("worried", "about"), ("worry", "about"), ("depend", "on"), ("live", "with"), ("speak", "to"), ("ask", "for"),
         ("talk", "about"), ("work", "for"), ("angry", "with"), ("dream", "about"), ("laugh", "at"), ("stare", "at"), ("smile", "at"), ("search", "for"), ("proud", "of"),
         ("care", "about"), ("complain", "about"), ("write", "to"), ("give", "to"), ("made", "of"), ("mad", "at"), ("responsible", "for"), ("famous", "for"), ("deal", "with"), ("agree", "with"), ("stay", "with")}


def who_did(s, r):  # who did break the window? what does make you happy?
    if s[-1].w != "?" or s[0].low not in ("who", "what") or s[1].tag not in ("VBD", "VBZ") or not verb(s[1]) or not free(s, 0, 1):
        return False
    did, base = s[1].tag == "VBD", inflect(s[1].lemma, "VB")
    if base == s[1].low:
        return add(s, 1, "did")
    return change(s, 1, base, "FORM:ed" if did else "FORM:s") and (add(s, 1, "did" if did else "does") if did or r.random() < .7 else True)


def no_end_prep(s, r):  # who are you waiting?
    if len(s) < 5 or s[-1].w != "?" or s[0].low not in WH or not free(s, len(s) - 2, len(s) - 1):
        return False
    w = s[-2].low
    if not any((x.lemma, w) in NEEDS or (x.low, w) in NEEDS for x in s[-5:-2]):
        return False
    del s[-2]
    s[-1].label = f"INS:{w}"
    return True


def how_like(s, r):  # how is the weather like? how do you call this? how do you think?
    if s[-1].w != "?" or s[0].low not in ("what", "what's"):
        return False
    if s[-2].low == "like" and (s[1].low in BE or s[-3].lemma in ("look", "sound", "taste", "smell", "feel")) or re.match(r"what (do|does|did|would) \w+ (call|think (of|about))\b", text(s), re.I):
        return s[0].low == "what" and change(s, 0, "how", "REPL:what")


def what_old(s, r):  # what old are you?
    for i in places(s, r, lambda i: s[i].low == "how" and i + 1 < len(s) and s[i + 1].low in ("old", "tall", "long", "far", "big", "often", "deep", "high", "heavy") and s[-1].w == "?"):
        return change(s, i, "what", "REPL:how")


def who_bag(s, r):  # who bag is this?
    for i in places(s, r, lambda i: s[i].low == "whose" and s[-1].w == "?"):
        return change(s, i, r.choice(["who", "who's"]), "REPL:whose")


def old_has(s, r):  # how old has your brother?
    if s[-1].w == "?" and s[0].low == "how" and s[1].low in ("old", "tall") and s[2].low in ("is", "are"):
        return change(s, 2, "has" if s[2].low == "is" else "have", f"REPL:{s[2].low}")


def how_long(s, r):  # how long does take to get there? how long time does it take?
    if s[-1].w != "?":
        return False
    for i in places(s, r, lambda i: s[i].low == "long" and i and s[i - 1].low == "how" and i + 2 < len(s)):
        j = next((j for j in range(i + 1, min(i + 4, len(s) - 1)) if s[j].low == "it" and s[j + 1].low in ("take", "takes")), 0)
        if j and r.random() < .5:
            return remove(s, j, "INS:it")
        if s[i + 1].low in ("does", "did", "will", "have", "has", "is", "are", "do"):
            return add(s, i + 1, "time")


def it_takes(s, r):  # takes ten minutes; it took to me an hour; it takes an hour for get there
    for i in places(s, r, lambda i: i and s[i].lemma == "take" and s[i - 1].low in ("it", "will", "it'll") and s[-1].w != "?"):
        k = r.random()
        if k < .25 and s[i - 1].low == "it" and i == 1:
            return remove(s, 0, "INS:it")
        if k < .5 and i + 1 < len(s) and s[i + 1].low in OBJECT:
            return add(s, i + 1, "to")
        for j in range(i + 2, len(s) - 1):
            if s[j].low == "to" and s[j + 1].tag == "VB" and free(s, j, j + 1):
                if verb(s[j + 1]) and r.random() < .3:
                    change(s, j + 1, inflect(s[j + 1].lemma, "VBG"), "FORM:base")
                return change(s, j, "for", "REPL:to")


def indirect(s, r):
    """(place of the question word, first word of its subject) in "I don't know where he lives"."""
    out = []
    for i in range(1, len(s) - 3):
        if s[i].low not in WH or not free(s, i):
            continue
        b = s[i - 1]
        if not (b.lemma in KNOW or b.low in OBJECT | {"to"} and i > 1 and s[i - 2].lemma in ("tell", "ask", "show", "explain", "teach", "remind")):
            continue
        j = i + 1
        if s[i].low in ("what", "which", "how") and s[j].tag in ("NN", "NNS", "JJ", "RB") and s[j + 1].tag in ("PRP", "DT", "PRP$", "NNP"):
            j += 1
        out.append((i, j))
    r.shuffle(out)
    return out


def where_is_he(s, r):  # do you know where is he? I don't know where is the bank
    for i, j in indirect(s, r):
        aux = set(BE) | MODAL - {"may", "might", "shall"} | {"has", "have", "had"}
        if s[j].low in SUBJECT and s[j + 1].low in aux and free(s, j, j + 1) and s[i].low != "whether":
            if s[j + 1].low in ("have", "has", "had") and s[j + 2].tag != "VBN":
                continue
            s[j], s[j + 1] = s[j + 1], s[j]
            s[j].label = "SWAP"
            return True
        k = next((k for k in range(j + 1, min(j + 5, len(s) - 1)) if s[k].low in aux and s[k].low + "" in LABELLED), 0)
        if k and s[j].tag in ("DT", "PRP$", "NNP", "NNS", "NN") and all(x.tag in ("DT", "PRP$", "NNP", "NN", "NNS", "JJ") for x in s[j:k]) and free(s, *range(j, k + 2)):
            w = s.pop(k)
            s[k].label = f"INS:{w.low}"
            s.insert(j, Item(w.low, w.low, "", "", None, "DEL"))
            return True


LABELLED = {"is", "are", "was", "were", "has", "have", "can", "should", "would", "could", "will", "must"}


def where_does_he(s, r):  # I don't know where does he live; do you know does he live here?
    for i, j in indirect(s, r):
        k = next((k for k in range(j + 1, min(j + 5, len(s))) if s[k].tag in ("VBD", "VBZ", "VBP") and verb(s[k])), 0)
        if not k or not (s[j].low in SUBJECT and k == j + 1 or s[j].tag in ("DT", "PRP$", "NNP", "NNS") and all(x.tag in ("DT", "PRP$", "NNP", "NN", "NNS", "JJ") for x in s[j:k])) or not free(s, *range(i, k + 1)):
            continue
        do = {"VBD": "did", "VBZ": "does", "VBP": "do"}[s[k].tag]
        base = inflect(s[k].lemma, "VB")
        if s[k].tag != "VBP" and base != s[k].low:
            change(s, k, base, {"VBD": "FORM:ed", "VBZ": "FORM:s"}[s[k].tag])
        if s[i].low == "if" and r.random() < .6:
            return change(s, i, do, "REPL:if")
        return add(s, j, do)


MORE = re.compile(r"^(who|what) (?!is|are|was|were|do|does|did|has|have|had|can|could|will|would|should)\w+ .*\?|^(who|what|where|which).* (to|for|at|about|with|from|of|in|on|like)\?|^whose .*\?|\b(takes|took|will take|'ll take|it take)\b.* to\b|\bhow long (does|did|will)\b|^how (old|tall|far|often)\b|^what (do|does|would) \w+ (call|think)\b|\b(do you know|can you tell me|could you tell me|asked me) (where|why|who|when|how|if|whether|what time) ", re.I)
WANTED = re.compile(r"^(who|what|which).* (to|for|at|about|with|of|like)\?|^whose .*\?|\bit (takes|took|'ll take|will take)\b.* to\b|\bhow long (does|did|will) it\b|\b(do you know|can you tell me|could you tell me|don't know|asked me) (where|why|who|when|how|if|whether|what time) ", re.I)
MISTAKES = {who_did: 14, no_end_prep: 30, how_like: 30, what_old: 10, who_bag: 25, old_has: 12, how_long: 25, it_takes: 20, where_is_he: 10, where_does_he: 10}
