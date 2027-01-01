"""Module 19: because and so, when I get home, if it rains, if I had, a person who, the film we saw."""
import re

from .noise import Item, add, change, free, inflect, places, remove, text, verb

TIMES = {"when", "if", "before", "after", "until", "till", "unless", "once"}


def when_will(s, r):  # when I will get home, I'll call you
    future = re.search(r"\b(will|won't|'ll|shall|going to|can|please)\b|\w'll\b", text(s), re.I)
    for i in places(s, r, lambda i: i and s[i].tag in ("VBP", "VBZ") and s[i].dep in ("advcl", "ROOT", "ccomp") and s[i].low.isalpha()):
        k = next((k for k in range(i - 1, max(-1, i - 6), -1) if s[k].low in TIMES), -1)
        if not future or k < 0 or i - k < 2 or any(x.low in ("will", "can") or x.w in "," for x in s[k:i]):
            continue
        w = s[i].low
        if w in ("am", "is", "are"):
            return change(s, i, "be", f"REPL:{w}") and add(s, i, "will")
        if not verb(s[i]) and w not in ("have", "has", "do", "does"):
            continue
        if s[i].tag == "VBZ":
            change(s, i, s[i].lemma, "FORM:s")
        return add(s, i, "will")


def if_would(s, r):  # if I would have money; if I have money, I would …
    t = text(s)
    if not (re.search(r"\bif\b", t, re.I) and re.search(r"\b(would|wouldn't|could|'d)\b|\w'd\b", t, re.I)):
        return False
    k = next(i for i, x in enumerate(s) if x.low == "if")
    for i in places(s, r, lambda i: k < i < k + 5 and s[i].tag == "VBD" and not any(x.w == "," or x.low in ("would", "could") for x in s[k:i])):
        w, l = s[i].low, s[i].lemma
        if l == "do":
            continue
        who, label = s[i - 1].low, "REPL:had" if l == "have" else "FORM:ed"
        if w in ("were", "was"):
            return change(s, i, "am" if who == "i" else "are" if who in ("you", "we", "they") else "is", f"REPL:{w}")
        if r.random() < .5:
            return change(s, i, l, label) and add(s, i, "would")
        return change(s, i, l if who in ("i", "you", "we", "they") else inflect(l, "VBZ"), label)
    for i in places(s, r, lambda i: s[i].low in ("would", "wouldn't") and i and any(x.tag == "VBD" for x in s[k:k + 5])):
        return change(s, i, "will" if s[i].low == "would" else "won't", f"REPL:{s[i].low}")


def because_so(s, r):  # because it was late, so we went home; although …, but …
    if s[0].low not in ("because", "although", "though", "if", "as"):
        return False
    k = next((i for i, x in enumerate(s) if x.w == ","), -1)
    if k < 3 or k + 3 > len(s) or s[k + 1].low in ("but", "so", "and", "then") or s[-1].w == "?":
        return False
    return add(s, k + 1, "but" if s[0].low in ("although", "though") else "so" if s[0].low != "if" else r.choice(["so", "and"]))


def because_of(s, r):  # because of I was ill
    for i in places(s, r, lambda i: s[i].low == "because" and i + 2 < len(s) and s[i + 1].low != "of" and s[i + 1].tag in ("PRP", "DT", "PRP$", "NNP")):
        return add(s, i + 1, "of")
    for i in places(s, r, lambda i: s[i].low == "because" and i + 2 < len(s) and s[i + 1].low == "of"):
        return remove(s, i + 1, "INS:of")


def who_he(s, r):  # a man who he lives there
    for i in places(s, r, lambda i: i and s[i].low in ("who", "that", "which") and s[i].dep in ("nsubj", "nsubjpass") and s[i].tag in ("WP", "WDT") and i + 1 < len(s) and s[i - 1].tag in ("NN", "NNS", "NNP") and s[i + 1].tag in ("VBZ", "VBP", "VBD", "MD")):
        many = s[i - 1].tag == "NNS"
        w = "they" if many else "it" if s[i].low == "which" else r.choice(["he", "she"]) if s[i].low == "who" else "it"
        return add(s, i + 1, w)


def met_them(s, r):  # the people we met them; the film which I saw it
    for i in places(s, r, lambda i: i > 2 and s[i].dep == "relcl" and s[i].tag in ("VBD", "VBP", "VBZ") and verb(s[i]) and i + 1 < len(s) and s[i + 1].tag in ("VBD", "VBZ", "VBP", "MD", ".") and s[i - 1].tag in ("PRP", "NNP", "NN")):
        noun = s[i].head
        if noun not in s[:i - 1] or noun.tag not in ("NN", "NNS") or s[s.index(noun) + 1].low in ("who", "where") and s[s.index(noun) + 1].dep == "nsubj":
            continue
        return add(s, i + 1, "them" if noun.tag == "NNS" else "it")


def no_who(s, r):  # the man lives next door is a doctor
    for i in places(s, r, lambda i: i and s[i].low == "who" and s[i].dep == "nsubj" and i + 1 < len(s) and s[i + 1].tag in ("VBZ", "VBP", "VBD") and s[i - 1].tag in ("NN", "NNS") and s[i + 1].low.isalpha()):
        return remove(s, i, "INS:who")


def what_for_that(s, r):  # the book what I bought; the man which
    for i in places(s, r, lambda i: i and s[i].low in ("that", "which", "who") and s[i].tag in ("WDT", "WP") and s[i - 1].tag in ("NN", "NNS")):
        w = s[i].low
        return change(s, i, r.choice(["what", "what", "which"] if w == "who" else ["what", "what", "who"] if w == "which" else ["what"]), f"REPL:{w}")


MORE = re.compile(r"\b(when|if|until|before|after|unless|because|although)\b|\b(man|woman|people|person|boy|girl|friend|thing|book|film|house|car|one|someone|somebody|movie|students?|men|women) (who|that|which|i|you|we|he|she|they)\b", re.I)
WANTED = re.compile(r"^(if|when|because|although|before|after)\b|\bif i were\b|\b(until|when|if|before|after) (i|you|he|she|it|we|they) \w+|\b(man|woman|people|person|boy|girl|friend|thing|book|film|house|car|movie|students?|men|women) (who|that|which|we|i|you) \w+", re.I)
MISTAKES = {when_will: 16, if_would: 16, because_so: 30, because_of: 8, who_he: 16, met_them: 30, no_who: 16, what_for_that: 10}
