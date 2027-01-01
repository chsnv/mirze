"""Module 18: he speaks English very well, always, still, yet, already, give me that book, give it to me."""
import re

from .noise import Item, add, change, free, places, text

WHEN = re.compile(r"(yesterday|today|tomorrow|now|tonight|(every|last|next|this) (day|week|month|year|morning|evening|night|summer|winter|weekend|\w+day)|on \w+day)$", re.I)
GIVE = {"give", "show", "send", "tell", "bring", "lend", "teach", "offer", "buy", "make", "get", "pass", "sell", "write", "read", "pay", "ask"}
EXPLAIN = {"explain", "say", "describe", "suggest", "introduce", "repeat", "belong", "listen", "speak", "talk", "write", "happen"}
BE = {"am", "is", "are", "was", "were"}


def last(s):
    return len(s) - 1 if s[-1].w in ".!?" else len(s)


def put_in(s, a, b, k, label="END"):
    """Words a…b go to place k and are told to go back to the end."""
    if not free(s, *range(a, b)) or not free(s, k):
        return False
    part = s[a:b]
    del s[a:b]
    for x in part:
        x.label = label
    s[k:k] = part
    return True


def every_day_go(s, r):  # I every day go to work; I read yesterday a book
    e = last(s)
    if any(x.w in ",;:.!?" for x in s[:-1]):
        return False
    for n in (2, 1):
        if e - n < 3 or not WHEN.fullmatch(" ".join(x.w for x in s[e - n:e])):
            continue
        root = next((i for i, x in enumerate(s) if x.dep == "ROOT"), -1)
        subject = next((i for i, x in enumerate(s) if x.dep in ("nsubj", "nsubjpass") and 0 <= root and x.head is s[root]), -1)
        if root < 1 or subject < 0 or subject > root or s[-1].w == "?":
            return False
        ways = []
        if root + 1 < e - n and s[root + 1].tag != "RP":
            ways += [root + 1] * 2
        ways += [subject + 1] * 2
        k = r.choice(ways)
        return k < e - n and put_in(s, e - n, e, k)


def in_baku_car(s, r):  # I bought in Baku a car
    e = last(s)
    for i in places(s, r, lambda i: i > 1 and s[i].low in ("in", "at", "from", "on") and e - i in (2, 3) and s[i - 1].tag in ("NN", "NNS", "NNP", "PRP")):
        v = next((k for k in range(i - 1, 0, -1) if s[k].tag in ("VB", "VBD", "VBP", "VBZ", "VBN", "VBG")), -1)
        if v < 0 or s[i].head is not s[v] or i - v > 4 or s[i - 1].dep != "dobj" or s[v + 1].tag == "RP":
            continue
        return put_in(s, i, e, v + 1)


def well_english(s, r):  # she plays very well the piano, he opened quickly the door
    e = last(s)
    for i in places(s, r, lambda i: i > 2 and i == e - 1 and s[i].tag == "RB" and (s[i].low in ("well", "carefully", "quickly", "slowly", "again", "together", "badly", "fast", "hard", "early") or s[i].low.endswith("ly"))):
        a = i - 1 if s[i - 1].low in ("very", "so", "really", "too") else i
        v = next((k for k in range(a - 1, 0, -1) if s[k].tag in ("VB", "VBD", "VBP", "VBZ")), -1)
        if v > 0 and v + 1 < a and s[a - 1].dep == "dobj" and s[v + 1].tag not in ("RP", "IN", "TO"):
            return put_in(s, a, e, v + 1)


def still_is(s, r):  # he still is working; she already is here
    for i in places(s, r, lambda i: i > 1 and s[i].low in ("still", "already", "also", "always", "never", "often", "usually", "just") and s[i - 1].low in BE and s[-1].w != "?" and free(s, i - 1) and i + 1 < len(s) and s[i + 1].w not in ".,"):
        s[i - 1], s[i] = s[i], s[i - 1]
        s[i - 1].label = "SWAP"
        return True
    for i in places(s, r, lambda i: i > 1 and s[i - 1].low == "still" and s[i].low in ("don't", "doesn't", "can't", "haven't", "isn't", "hasn't", "didn't") and free(s, i - 1)):
        s[i - 1], s[i] = s[i], s[i - 1]
        s[i - 1].label = "SWAP"  # I don't still know
        return True


def yet_here(s, r):  # she is yet here; he hasn't come still
    for i in places(s, r, lambda i: s[i].low == "still" and s[i].tag == "RB" and i and i + 1 < len(s) and s[i + 1].w not in ".,"):
        return change(s, i, "yet", "REPL:still")
    for i in places(s, r, lambda i: i > 2 and s[i].low == "yet" and i + 1 < len(s) and s[i + 1].w in ".?" and re.search(r"n't|not", text(s))):
        return change(s, i, "still", "REPL:yet")


def give_to_me(s, r):  # give to me the book; she bought for me a present
    for i in places(s, r, lambda i: i and s[i - 1].lemma in GIVE and s[i].tag in ("PRP", "NNP") and s[i].dep == "dative" and i + 1 < len(s) and s[i + 1].tag in ("DT", "PRP$", "CD", "NN", "NNS", "JJ", "DT")):
        return add(s, i, "for" if s[i - 1].lemma in ("buy", "make", "get") else "to")


def give_it_me(s, r):  # give it me; give me it; give him it
    for i in places(s, r, lambda i: i > 1 and s[i].low in ("to", "for") and s[i - 1].low in ("it", "them") and s[i - 2].lemma in GIVE and i + 1 < len(s) and s[i + 1].tag == "PRP" and i + 2 < len(s) and s[i + 2].tag in (".", ",", "RB", "NN")):
        label = f"INS:{s[i].low}"
        if free(s, i, i + 1):
            s[i + 1].label = label
            del s[i]
            return True


def explain_me(s, r):  # he explained me the rule; she said me hello
    e = last(s)
    for i in places(s, r, lambda i: i > 2 and s[i].low == "to" and e - i in (2, 3) and s[i + 1].tag in ("PRP", "NNP", "PRP$", "DT") and free(s, *range(i, e))):
        v = next((k for k in range(i - 1, -1, -1) if s[k].lemma in EXPLAIN), -1)
        if v < 0 or i - v > 5 or i - v < 2 or s[i].head is not s[v] or s[v + 1].tag in ("RB", "RP", "IN", "TO"):
            continue
        part = s[i + 1:e]
        del s[i:e]
        for x in part:
            x.label = "END:to"
        s[v + 1:v + 1] = part
        return True


MORE = re.compile(r"\b(still|yet|already)\b|\b(give|gave|show|showed|send|sent|tell|told|bring|brought|buy|bought|lent|lend)\b|\b(explain|explained|say|said|describe|introduce)\b.* to \w+|\b(yesterday|every (day|week|year|morning|evening)|last (week|night|year|month)|tomorrow|today|next (week|month|year))\.|\b(well|carefully|quickly|slowly|together|again)\.", re.I)
WANTED = re.compile(r"\b(still|yet)\b|\b(give|gave|show|showed|send|sent|lend|bring|bought|told) (me|him|her|us|them|it)\b|\b(explain|explained|described|introduced|said) .* to (me|him|her|us|them)\b|\b(yesterday|every (day|week|year|morning|evening)|last (week|night|year|month)|next (week|month|year))\.", re.I)
MISTAKES = {every_day_go: 22, in_baku_car: 12, well_english: 14, still_is: 14, yet_here: 12, give_to_me: 12, give_it_me: 40, explain_me: 40}
