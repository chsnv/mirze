"""Module 12: enjoy doing, want to do, want you to do, go to the shop to buy, without doing."""
import re

from .noise import add, change, free, inflect, places, remove, text, verb

OBJECT = {"me", "him", "her", "us", "them", "you", "it"}
ING = {"enjoy", "finish", "mind", "suggest", "avoid", "keep", "stop", "practice", "practise", "consider"}
TO = {"want", "hope", "decide", "promise", "refuse", "offer", "need", "forget", "learn", "plan", "expect", "agree", "manage", "try", "fail"}
TELL = {"want", "tell", "ask", "advise", "persuade", "expect", "teach", "allow", "help", "invite", "warn", "order", "encourage"}
GOING = {"go", "come", "stop", "call", "phone", "stay", "run", "return", "sit", "meet", "need", "learn", "study", "save", "leave", "get", "wait", "travel", "drive", "write", "work"}
SELF = [("i", "me"), ("he", "him"), ("she", "her"), ("we", "us"), ("they", "them"), ("you", "you"), ("it", "it")]


def who(s, i):
    """Is word i the person who is asked to do it?"""
    return s[i].low in OBJECT or s[i].tag == "NNP"


def enjoy_to(s, r):  # I enjoy to read; she finished eat
    for i in places(s, r, lambda i: i and s[i].tag == "VBG" and verb(s[i]) and s[i - 1].lemma in ING and s[i - 1].tag[0] == "V"):
        base, stop = inflect(s[i].lemma, "VB"), s[i - 1].lemma == "stop"
        if stop and r.random() < .5:  # "he stopped to talk" is right as well
            return False
        return change(s, i, base, "FORM:ing") and (True if stop or s[i - 1].lemma == "keep" or r.random() < .2 else add(s, i, "to"))


def want_going(s, r):  # she wants going home; I hope seeing you
    for i in places(s, r, lambda i: i and i + 1 < len(s) and s[i].low == "to" and s[i + 1].tag == "VB" and verb(s[i + 1]) and s[i - 1].lemma in TO - {"need", "try", "forget"} and s[i - 1].tag[0] == "V" and free(s, i + 1)):
        change(s, i + 1, inflect(s[i + 1].lemma, "VBG"), "TO:base")
        del s[i]
        return True


def want_go(s, r):  # he decided buy a car
    for i in places(s, r, lambda i: i and i + 1 < len(s) and s[i].low == "to" and s[i + 1].tag == "VB" and s[i - 1].lemma in TO and s[i - 1].tag[0] == "V"):
        return remove(s, i, "INS:to")


def want_that(s, r):  # I want that you help me; she wants I go with her
    for i in places(s, r, lambda i: i > 1 and i + 1 < len(s) and s[i].low == "to" and s[i + 1].tag == "VB" and s[i - 2].lemma in ("want", "like", "need", "expect") and s[i - 2].tag[0] == "V" and who(s, i - 1) and free(s, i - 1, i + 1)):
        k, p = s[i - 2].lemma, s[i - 1]
        if k == "like" and not re.search(r"\bwould\b|'d\b", text(s), re.I):
            continue
        me = dict((b, a) for a, b in SELF).get(p.low, p.low)
        third = me in ("he", "she", "it") or p.tag == "NNP"
        if third and verb(s[i + 1]) and r.random() < .8:
            change(s, i + 1, inflect(s[i + 1].lemma, "VBZ"), "TO:base")
        else:
            s[i + 1].label = "INS:to"
        del s[i]
        if me != p.low:
            change(s, i - 1, "I" if me == "i" else me, f"REPL:{p.low}")
            if r.random() < .2:
                return True
        return add(s, i - 1, "that") if me != p.low or r.random() < .7 else True


def told_wait(s, r):  # I told him wait; he asked me buying milk
    for i in places(s, r, lambda i: i > 1 and i + 1 < len(s) and s[i].low == "to" and s[i + 1].tag == "VB" and s[i - 2].lemma in TELL - {"help"} and who(s, i - 1) and free(s, i + 1)):
        if s[i - 1].low != "it" and s[i - 2].tag[0] == "V":
            return remove(s, i, "INS:to")


def told_dont(s, r):  # she told me don't go
    for i in places(s, r, lambda i: i > 1 and i + 2 < len(s) and s[i].low == "not" and s[i + 1].low == "to" and s[i + 2].tag == "VB" and (who(s, i - 1) or s[i - 1].lemma in ("decide", "try", "promise")) and free(s, i + 1)):
        del s[i + 1]
        return change(s, i, "don't" if who(s, i - 1) and r.random() < .8 else "not", "REPL:not to") if who(s, i - 1) and r.random() < .75 else put_to_not(s, i)


def put_to_not(s, i):  # he told me not go
    if s[i + 1].label != "KEEP":
        return False
    s[i + 1].label = "INS:to"
    return True


def let_to(s, r):  # she lets me to go; he made me to laugh; let him speaks
    for i in places(s, r, lambda i: i > 1 and s[i].tag == "VB" and verb(s[i]) and s[i - 2].lemma in ("make", "let") and who(s, i - 1)):
        if r.random() < .75:
            return add(s, i, "to")
        return change(s, i, inflect(s[i].lemma, r.choice(["VBZ", "VBG"])), "FORM:base")


def for_buy(s, r):  # I went to the shop for buy bread, for buying bread, for to buy
    def test(i):
        if not (i > 1 and i + 1 < len(s) and s[i].low == "to" and s[i + 1].tag == "VB" and verb(s[i + 1]) and free(s, i + 1)):
            return False
        go = s[i + 1].head
        return go in s[:i - 1] and go.lemma in GOING and s[i + 1].dep in ("advcl", "xcomp") and s[i - 1].tag in ("NN", "NNS", "NNP", "RB", "PRP") and s[i - 1].low not in ("have", "how", "where", "what", "right", "time", "chance", *OBJECT)
    for i in places(s, r, test):
        k = r.random()
        if k < .2:
            return add(s, i, "for")
        if k < .35:
            return remove(s, i, "INS:to")
        if k < .6:
            change(s, i + 1, inflect(s[i + 1].lemma, "VBG"), "FORM:base")
        return change(s, i, "for", "REPL:to")


def without_to(s, r):  # he left without to say goodbye; good at to cook; thank you for to help me
    for i in places(s, r, lambda i: i and s[i].tag == "VBG" and verb(s[i]) and s[i - 1].low in ("without", "at", "in", "of", "about", "before", "after", "for") and s[i - 1].tag == "IN"):
        return change(s, i, inflect(s[i].lemma, "VB"), "FORM:ing") and (add(s, i, "to") if r.random() < .6 else True)


MORE = re.compile(r"\b(enjoy|finish|mind|suggest|avoid|keep|stop|practice)(s|ed|ped|es|d)? \w+ing\b|\b(want|wants|wanted|tell|told|ask|asked|advised|expect|would like|'d like|persuaded|taught) (me|him|her|us|them|you|tom|mary) (not )?to\b|\b(went|goes|go|came|stopped|called|phoned|stayed) .+ to \w+|\bwithout \w+ing\b", re.I)
WANTED = re.compile(r"\b(enjoy|finish|mind|suggest|avoid|practice)(s|ed|es|d)? \w+ing\b|\b(want|wants|wanted|told|asked|advised|would like|'d like) (me|him|her|us|them|you) (not )?to\b|\bnot to \w+|\bwithout \w+ing\b|\b(used|use|uses) for \w+ing\b|\bstopped to\b|\bwent to (the )?\w+ to \w+", re.I)
MISTAKES = {enjoy_to: 25, want_going: 8, want_go: 4, want_that: 25, told_wait: 12, told_dont: 40, let_to: 14, for_buy: 20, without_to: 8}
