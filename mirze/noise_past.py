"""Module 2, the past: was / were, went, didn't go, was going, was going or went.

Kept apart from the other modules, so that they can be written and changed side by side;
build_data.py puts all of them into one set of sentences.
"""
import re

from .noise import BE_NOT, OTHER_TIME, PAST_TIME, STATIVE, Item, add, change, free, inflect, places, remove, text, verb

WHEN = re.compile(r"\b(when|while)\b", re.I)
CLOCK = re.compile(r"\b(when|while|at (\w+ o'clock|that (time|moment)|midnight|noon|\d+))\b", re.I)
EVERY = re.compile(r"\bevery (day|week|month|year|morning|evening|night)\b", re.I)
# Over in a moment: these are not "was doing" when a day is named
MOMENT = set("arrive break buy find lose win meet see hear fall forget choose decide leave marry die steal begin start finish stop catch drop pay sell give get come throw hit cut".split())
SAID = ["yesterday", "yesterday", "last night", "last week", "last month", "last summer", "last year", "two days ago", "a week ago", "three years ago", "yesterday morning", "last Saturday", "last Sunday"]


def with_past(s, r):
    """Adds when it was to a sentence about the past. → True or False"""
    if s[-1].w not in ".?" or len(s) > 11 or any(x.w in ",;:" for x in s) or OTHER_TIME.search(text(s)):
        return False
    root = next((x for x in s if x.dep == "ROOT"), None)
    if not root or not (root.tag == "VBD" or any(x.low in ("did", "didn't", "was", "were", "wasn't", "weren't") and x.head is root for x in s)):
        return False
    if any(x.low in ("had", "would", "could", "have") and x.head is root for x in s):
        return False
    said = "at " + r.choice(["six", "eight", "nine", "ten"]) + " o'clock yesterday" if root.tag == "VBG" and r.random() < .5 else r.choice(SAID)
    new = [Item(x, x, "RB") for x in said.split()]
    if s[-1].w == "." and r.random() < .3:
        if not (s[0].low in ("i", "the", "a", "my", "his", "her", "our", "their", "it", "he", "she", "we", "they")):
            return False
        s[0].w = "I" if s[0].low == "i" else s[0].low
        new[0].w = new[0].w.capitalize()
        s[:0] = new
    else:
        s[-1:-1] = new
    return True


def time_said(s):
    return PAST_TIME.search(text(s))


def is_for_was(s, r):  # yesterday it is cold
    if not time_said(s):
        return False
    swap = {"was": "is", "were": "are", "wasn't": "isn't", "weren't": "aren't"}
    for i in places(s, r, lambda i: s[i].low in swap):
        who = {s[i - 1].low if i else "", s[i + 1].low if i + 1 < len(s) else ""}
        return change(s, i, "am" if s[i].low == "was" and "i" in who else swap[s[i].low], f"REPL:{s[i].low}")


def was_went(s, r):  # he was go, they were arrived
    if r.random() < .75:  # nearly every sentence allows it: it would crowd the others out
        return False
    for i in places(s, r, lambda i: i and s[i].tag == "VBD" and verb(s[i]) and s[i - 1].tag in ("PRP", "NN", "NNS", "NNP") and free(s, i - 1)):
        be = "was" if s[i - 1].low in ("i", "he", "she", "it") or s[i - 1].tag in ("NN", "NNP") else r.choice(["were", "were", "was"])
        x = r.random()
        if x < .5:
            change(s, i, s[i].lemma, "FORM:ed")
        elif x < .7:
            change(s, i, inflect(s[i].lemma, "VBN"), "FORM:ed")
        return add(s, i, be)


def seen_for_saw(s, r):  # I seen him
    for i in places(s, r, lambda i: i and s[i].tag == "VBD" and verb(s[i]) and s[i].lemma != "get" and s[i - 1].tag in ("PRP", "NN", "NNS", "NNP")):
        if change(s, i, inflect(s[i].lemma, "VBN"), "FORM:ed"):
            return True


def not_didnt(s, r):  # she not called, he don't came, we wasn't go
    for i in places(s, r, lambda i: s[i].low == "didn't" and i and s[i].head in s[i + 1:] and s[i].head.tag == "VB" and free(s, s.index(s[i].head))):
        v, x = s[i].head, r.random()
        k = s.index(v)
        if x < .3:
            verb(v) and r.random() < .6 and change(s, k, inflect(v.lemma, "VBD"), "FORM:base")
            return change(s, i, r.choice(["not", "no"]), "REPL:didn't")
        if x < .6:
            if not time_said(s) and not (verb(v) and change(s, k, inflect(v.lemma, "VBD"), "FORM:base")):
                return False
            return change(s, i, r.choice(["don't", "don't", "doesn't"]), "REPL:didn't")
        if not verb(v):
            return False
        return change(s, i, r.choice(["wasn't", "weren't"]), "REPL:didn't")


def were_you_see(s, r):  # were you see him? do you sleep well last night?
    if s[-1].w != "?":
        return False
    for i in places(s, r, lambda i: s[i].low == "did" and s[i].head in s[i + 2:] and s[i].head.tag == "VB" and verb(s[i].head)):
        wrong = r.choice(["do", "do", "does", "were", "was"]) if time_said(s) else r.choice(["were", "was"])
        return change(s, i, wrong, "REPL:did")


def did_you_were(s, r):  # did you were at home? he didn't was at work
    for i in places(s, r, lambda i: s[i].low in ("was", "were") and i + 2 < len(s) and s[i].tag == "VBD"):
        be = s[i].low
        if s[-1].w == "?" and s[i + 1].low in ("you", "he", "she", "it", "they", "we") and s[i + 2].tag != "VBG" and free(s, i + 1, i + 2):
            return change(s, i, "did", f"REPL:{be}") and add(s, i + 2, be if r.random() < .7 else "be")
        if s[i + 1].low == "not" and s[i + 2].tag != "VBG" and i:
            return change(s, i, "did", f"REPL:{be}") and add(s, i + 2, be)
    for i in places(s, r, lambda i: s[i].low in ("wasn't", "weren't") and i and i + 1 < len(s) and s[i + 1].tag not in ("VBG", "VBN")):
        be = s[i].low
        return change(s, i, "didn't", f"REPL:{be}") and add(s, i + 1, be[:-3] if r.random() < .6 else "be")


def did_reading(s, r):  # he did reading when I came, did you sleeping?
    if not (CLOCK.search(text(s)) or time_said(s)):
        return False
    for i in places(s, r, lambda i: s[i].low in ("was", "were") and i + 2 < len(s) and s[i].head in s[i + 1:] and s[i].head.tag == "VBG"):
        return change(s, i, "did", f"REPL:{s[i].low}")


def no_was(s, r):  # it raining when I left
    if not (WHEN.search(text(s)) or time_said(s)):
        return False
    for i in places(s, r, lambda i: s[i].low in ("was", "were") and i and i + 1 < len(s) and s[i + 1].tag == "VBG" and s[i - 1].tag in ("PRP", "NN", "NNS", "NNP")):
        return remove(s, i, f"INS:{s[i].low}")


def while_did(s, r):  # while I walked home; when I woke up it rained
    if not WHEN.search(text(s)):
        return False
    low = [x.low for x in s]
    # "Tom waited while Mary shopped" is right too; something short has to happen in the middle
    short = any(x.tag == "VBD" and x.lemma in MOMENT | {"ring", "hurt", "knock", "burn", "wake"} for x in s)
    for i in places(s, r, lambda i: short and i > 1 and s[i].tag == "VBG" and verb(s[i]) and s[i - 1].low in ("was", "were") and free(s, i - 1)
                    and ("while" in low[max(0, i - 5):i] or s[i].lemma in ("rain", "snow"))):
        if change(s, i, inflect(s[i].lemma, "VBD"), "FORM:ing"):
            del s[i - 1]
            return True


def was_doing_for_did(s, r):  # I was losing my keys yesterday, he was wanting a car
    t = text(s)

    def test(i):
        if not i or s[i].tag != "VBD" or not verb(s[i]) or s[i - 1].tag not in ("PRP", "NN", "NNS", "NNP") or not free(s, i - 1):
            return False
        l = s[i].lemma
        if l == "have":
            return i + 2 < len(s) and s[i + 1].tag in ("DT", "CD", "JJ") and not {"lunch", "dinner", "breakfast", "party", "fun", "time", "shower", "bath"} & {x.low for x in s[i:i + 5]}
        return l in STATIVE or l in MOMENT - {"buy", "sell", "leave", "give", "pay", "meet", "come", "get", "see", "cut"} and (PAST_TIME.search(t) or re.search(r"\bwhile\b|\bsuddenly\b", t, re.I)) or EVERY.search(t)
    for i in places(s, r, test):
        be = "was" if s[i - 1].low in ("i", "he", "she", "it") or s[i - 1].tag in ("NN", "NNP") else "were"
        return change(s, i, inflect(s[i].lemma, "VBG"), "FORM:ed") and add(s, i, be)


def when_ringing(s, r):  # when the phone was ringing, I answered it
    low = [x.low for x in s]
    for i in places(s, r, lambda i: i > 1 and s[i].tag == "VBD" and s[i].lemma in MOMENT | {"ring", "knock", "open", "wake", "enter"} and "when" in low[max(0, i - 4):i]
                    and s[i - 1].tag in ("PRP", "NN", "NNS", "NNP") and "," in low[i:]):
        be = "was" if s[i - 1].low in ("i", "he", "she", "it") or s[i - 1].tag in ("NN", "NNP") else "were"
        return change(s, i, inflect(s[i].lemma, "VBG"), "FORM:ed") and add(s, i, be)


def was_slept(s, r):  # he was slept when I called
    if not CLOCK.search(text(s)):
        return False
    for i in places(s, r, lambda i: i and s[i].tag == "VBG" and verb(s[i]) and s[i - 1].low in ("was", "were") and s[i].lemma in
                    set("sleep read write sing drink eat work play talk walk run swim wait cook study watch rain cry laugh".split())):
        return change(s, i, inflect(s[i].lemma, "VBD") if r.random() < .5 else s[i].lemma, "FORM:ing")


# Sentences that few have: each is used several times
MORE = re.compile(r"\b(was|were) \w+ing\b.*\b(when|while)\b|\b(when|while)\b.*\b(was|were) \w+ing\b|\bwhen \w+( \w+)? \w+\b.*,", re.I)
def is_when(s, r):  # my brother is playing when I came home
    if not WHEN.search(text(s)) or s[-1].w == "?":
        return False
    for i in places(s, r, lambda i: s[i].low in ("was", "were") and i and i + 1 < len(s) and s[i + 1].tag == "VBG" and any(x.tag == "VBD" and x.lemma not in ("be", "have") for x in s)):
        return change(s, i, "am" if s[i - 1].low == "i" else "is" if s[i].low == "was" else "are", f"REPL:{s[i].low}")


MISTAKES = {is_when: 20, is_for_was: 12, was_went: 5, seen_for_saw: 5, not_didnt: 14, were_you_see: 12, did_you_were: 14, did_reading: 25, no_was: 12,
            while_did: 60, was_doing_for_did: 14, when_ringing: 60, was_slept: 14}
WANTED = re.compile(r"\b(was|were) \w+ing\b.*\b(when|while)\b|\b(when|while)\b.*\b(was|were) \w+ing\b|\bwhen \w+( \w+)? \w+ed\b.*,|\b(wasn't|weren't|didn't|did|was|were)\b.*\b(yesterday|last|ago)\b", re.I)
