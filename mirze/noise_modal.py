"""Module 7: can, could, must, should, might, have to, would like, do this / don't do that / let's, used to."""
import re

from .noise import PAST_TIME, SUBJECT, Item, add, cap, change, free, inflect, places, remove, text, verb

CAN = {"can", "could", "must", "should", "might"}
NOT = {"can't": "can", "couldn't": "could", "mustn't": "must", "shouldn't": "should"}
NOW = re.compile(r"\b(now|today|tonight|tomorrow|every \w+|at once|soon)\b", re.I)
ASK = {"can", "could", "must", "should", "would"}


def modals(s, r, words, test=lambda i, v: True):
    """(place of the modal, place of its verb), in a random order."""
    out = []
    for i in range(len(s)):
        if s[i].low in words and s[i].head in s[i + 1:i + 6] and s[i].head.tag == "VB" and free(s, i):
            v = s.index(s[i].head)
            if free(s, v) and test(i, v):
                out.append((i, v))
    r.shuffle(out)
    return out


def third(x):
    return x.low in ("he", "she", "it") or x.tag in ("NN", "NNP")


def dont_can(s, r):  # I don't can come, she doesn't should go
    for i, v in modals(s, r, set(NOT), lambda i, v: i and v == i + 1 and s[-1].w != "?"):
        s.insert(i + 1, Item(NOT[s[i].low], NOT[s[i].low], "MD", "", None, "DEL"))
        return change(s, i, "doesn't" if third(s[i - 1]) else "don't", f"REPL:{s[i].low}")


def do_can(s, r):  # do you can drive? do I must go?
    for i, v in modals(s, r, ASK, lambda i, v: s[-1].w == "?" and i + 2 <= v and s[i + 1].low in SUBJECT):
        w = s[i].low
        s[i].w, s[i].label = cap(s[i].w, "does" if third(s[i + 1]) else "do"), f"REPL:{w}"
        return add(s, i + 2, w)


def modal_s(s, r):  # she cans swim, he musts go
    for i, v in modals(s, r, {"can", "must", "should", "might", "could"}, lambda i, v: i and third(s[i - 1]) and v == i + 1):
        return change(s, i, s[i].low + "s", f"REPL:{s[i].low}")


def modal_order(s, r):  # when your brother can come?
    if s[-1].w != "?":
        return False
    for i, v in modals(s, r, ASK, lambda i, v: i and v > i + 2):
        j = v - 1
        if s[j].tag not in ("NN", "NNS", "NNP") or not free(s, *range(i, v)):
            continue
        w = s.pop(i)
        s[i].label = f"INS:{w.low}"
        s.insert(j, Item(w.low, w.low, "MD", "", None, "DEL"))
        return True


def must_past(s, r):  # I must go to the doctor yesterday
    for i in places(s, r, lambda i: i and i + 2 < len(s) and s[i].low == "had" and s[i + 1].low == "to" and s[i + 2].tag == "VB" and free(s, i + 1) and s[i - 1].low not in ("have", "has", "'ve") and PAST_TIME.search(text(s))):
        del s[i + 1]
        return change(s, i, "must", "REPL:had to")


def cant_past(s, r):  # I can't sleep last night; I can swim when I was five
    if not (PAST_TIME.search(text(s)) or re.search(r"\bwhen \w+( \w+)? (was|were)\b", text(s), re.I)):
        return False
    for i, v in modals(s, r, {"could", "couldn't"}, lambda i, v: s[-1].w != "?"):
        w = s[i].low
        return change(s, i, "can" if w == "could" else "can't", f"REPL:{w}")


def have_go(s, r):  # I have go now, she needs rest, he used live here
    for i in places(s, r, lambda i: i and i + 1 < len(s) and s[i].low == "to" and s[i + 1].tag == "VB" and (s[i - 1].low in ("need", "needs", "used") and s[i - 1].tag[0] == "V" or s[i - 1].low in ("have", "has", "had") and NOW.search(text(s)))):  # "I have go" alone may be "have gone"
        return remove(s, i, "INS:to")


def havent_to(s, r):  # I haven't to work today; have you to go?
    for i in places(s, r, lambda i: i + 2 < len(s) and s[i].low == "have" and s[i + 1].low == "to" and i and s[i - 1].low in ("don't", "doesn't", "didn't") and free(s, i - 1, i + 1)):
        w = s[i - 1].low
        change(s, i - 1, {"don't": "haven't", "doesn't": "hasn't", "didn't": "hadn't"}[w], f"REPL:{w}")
        return remove(s, i, "INS:have")


def like_go(s, r):  # I would like go, would you like eat?
    for i in places(s, r, lambda i: i > 1 and i + 1 < len(s) and s[i].low == "to" and s[i + 1].tag == "VB" and s[i - 1].low == "like" and re.search(r"\bwould\b|'d\b", text(s), re.I)):
        return remove(s, i, "INS:to")


def no_open(s, r):  # no open the door! doesn't touch it! not touch it!
    if s[0].low != "don't" or s[1].tag != "VB" or s[-1].w == "?" or not free(s, 0):
        return False
    return change(s, 0, r.choice(["no", "no", "not", "doesn't"]), "REPL:don't")


def lets(s, r):  # lets go, let's going, let's don't go
    for i in places(s, r, lambda i: s[i].low == "let's" and i + 1 < len(s)):
        if s[i + 1].low == "not" and free(s, i + 1):
            return change(s, i + 1, "don't", "REPL:not")
        if s[i + 1].tag in ("VB", "VBP") and verb(s[i + 1]) and free(s, i + 1) and r.random() < .5:
            return change(s, i + 1, inflect(s[i + 1].lemma, "VBG"), "FORM:base")
        return change(s, i, r.choice(["lets", "let"]), "REPL:let's")


def use_to(s, r):  # I use to live here, I used to lived, I was used to live, did you used to
    for i in places(s, r, lambda i: i + 2 < len(s) and s[i].low in ("used", "use") and s[i + 1].low == "to" and s[i + 2].tag == "VB" and free(s, i + 1, i + 2)):
        if s[i].low == "use":
            return bool(re.search(r"\bdid(n't)?\b", text(s), re.I)) and change(s, i, "used", "FORM:base")
        k = r.random()
        if k < .35:
            return change(s, i, "use", "FORM:ed")
        if k < .6 and verb(s[i + 2]):
            return change(s, i + 2, inflect(s[i + 2].lemma, r.choice(["VBD", "VBD", "VBG"])), "FORM:base")
        if i and (s[i - 1].low in SUBJECT or s[i - 1].tag in ("NN", "NNP", "NNS")):
            return add(s, i, "were" if s[i - 1].low in ("you", "we", "they") or s[i - 1].tag == "NNS" else "was")


MORE = re.compile(r"\b(could|couldn't|must|mustn't|should|shouldn't|might|used to|(have|has|had|need|needs) to|(would|'d) like to|let's|don't have to|doesn't have to)\b|\b(can|can't) \w+.*\?|^don't \w+|\b(i|we|they|he|she) can't\b", re.I)
WANTED = re.compile(r"\b(used to|(would|'d) like|(don't|doesn't|didn't) have to|couldn't|mustn't|shouldn't|let's not|had to .*(yesterday|last|ago)|^(should|must|could|would) \w+)\b", re.I)
MISTAKES = {dont_can: 16, do_can: 18, modal_s: 3, modal_order: 30, must_past: 60, cant_past: 30, have_go: 12, havent_to: 30, like_go: 20, no_open: 12, lets: 12, use_to: 20}
