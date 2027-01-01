"""Module 6, the future: I'm going to do, I'm doing tomorrow, will and shall."""
import re

from .noise import SUBJECT, Item, add, cap, change, free, inflect, places, remove, text, verb

SOON = re.compile(r"\b(tomorrow|tonight|next (week|month|year|summer|winter|spring|time|\w+day)|this (evening|weekend)|in a (minute|moment|week|month)|soon|on (mon|tues|wednes|thurs|fri|satur|sun)day)\b", re.I)
ARE = {"am", "is", "are"}


def going(s):
    """The places of "going" in am / is / are going to do."""
    return [i for i in range(1, len(s) - 2) if s[i].low == "going" and s[i + 1].low == "to" and s[i + 2].tag == "VB" and free(s, i, i + 1, i + 2)]


def be_of(s, i):
    return next((k for k in range(i - 1, max(-1, i - 5), -1) if s[k].low in ARE | {"isn't", "aren't"}), -1)


def no_be_going(s, r):  # I going to buy a car
    for i in going(s):
        if s[i - 1].low in ARE and i > 1:
            return remove(s, i - 1, f"INS:{s[i - 1].low}")


def go_to_do(s, r):  # I am go to buy a car
    for i in going(s):
        return change(s, i, r.choice(["go", "go", "goes"]), "FORM:ing")


def going_do(s, r):  # she is going buy a car
    for i in going(s):
        return remove(s, i + 1, "INS:to")


def going_to_doing(s, r):  # they are going to buying / buys / bought
    for i in going(s):
        if verb(s[i + 2]):
            return change(s, i + 2, inflect(s[i + 2].lemma, r.choice(["VBG", "VBG", "VBZ", "VBD"])), "FORM:base")


def do_going(s, r):  # do you going to come? he doesn't going to help
    for i in going(s):
        k = be_of(s, i)
        if k >= 0 and (s[-1].w == "?" or "n't" in s[k].low):
            w = s[k].low
            return change(s, k, ("does" if w[:2] == "is" else "do") + ("n't" if "n't" in w else ""), f"REPL:{w}")


def order_going(s, r):  # what you are going to do?
    if s[-1].w != "?":
        return False
    for i in going(s):
        k = i - 2
        if k >= 0 and s[k].low in ARE and s[k + 1].low in SUBJECT and free(s, k, k + 1):
            a, b = s[k], s[k + 1]
            if k == 0:
                a.w, b.w = a.low, cap("X", b.w)
            s[k], s[k + 1] = b, a
            b.label = "SWAP"
            return True


def wills(s, r, test=lambda i, v: True):
    out = []
    for i in range(len(s)):
        if s[i].low in ("will", "won't") and s[i].head in s[i + 1:i + 6] and s[i].head.tag == "VB" and free(s, i):
            v = s.index(s[i].head)
            if free(s, v) and test(i, v):
                out.append((i, v))
    r.shuffle(out)
    return out


def will_goes(s, r):  # she will comes, he won't came
    for i, v in wills(s, r, lambda i, v: verb(s[v])):
        return change(s, v, inflect(s[v].lemma, r.choice(["VBZ", "VBG", "VBD"])), "FORM:base")


def will_be_go(s, r):  # I will be go; I am will go; he is will go
    for i, v in wills(s, r, lambda i, v: verb(s[v]) and i and s[-1].w != "?"):
        if r.random() < .5:
            return add(s, i + 1, "be")
        who = s[i - 1].low
        return add(s, i, "am" if who == "i" else "are" if who in ("we", "you", "they") or s[i - 1].tag == "NNS" else "is")


def will_is(s, r):  # your sister will is angry
    for i, v in wills(s, r, lambda i, v: s[v].low == "be" and v <= i + 2 and i and s[-1].w != "?"):
        return change(s, v, r.choice(["is", "is", "was", "been"]) if s[i - 1].tag != "NNS" else "are", "REPL:be")


def dont_late(s, r):  # don't worry, I don't be late; I promise I don't tell anybody
    sure = re.search(r"\b(promise|worry|sure|think)\b", text(s), re.I) or SOON.search(text(s))
    for i, v in wills(s, r, lambda i, v: s[i].low == "won't" and i and v == i + 1 and (sure or s[v].low == "be")):
        third = s[i - 1].low in ("he", "she", "it") or s[i - 1].tag in ("NN", "NNP")
        return change(s, i, r.choice(["doesn't", "isn't"]) if third else "don't", "REPL:won't")


def do_will(s, r):  # do you will come? I don't will come
    for i, v in wills(s, r):
        if s[i].low == "will" and i + 2 <= v and s[-1].w == "?" and s[i + 1].low in SUBJECT:
            who = s[i + 1].low
            do = "does" if who in ("he", "she", "it") else "do"
            s[i].w, s[i].label = cap(s[i].w, do), "REPL:will"
            return add(s, i + 2, "will")
        if s[i].low == "won't" and i and v == i + 1:
            third = s[i - 1].low in ("he", "she", "it") or s[i - 1].tag in ("NN", "NNP")
            s.insert(i + 1, Item("will", "will", "MD", "", None, "DEL"))
            return change(s, i, "doesn't" if third else "don't", "REPL:won't")


def order_will(s, r):  # what you will do? when your brother will come?
    if s[-1].w != "?":
        return False
    for i, v in wills(s, r, lambda i, v: s[i].low == "will" and v > i + 1):
        j = v - 1
        if s[j].tag not in ("PRP", "NN", "NNS", "NNP") or not free(s, *range(i, v)):
            continue
        w = s.pop(i)
        if i == 0:
            s[0].w = cap("X", s[0].w)
        if j == i + 1:
            w.w = "will"
            s.insert(j, w)
            s[i].label = "SWAP"
            return True
        s[i].label = "INS:will"
        s.insert(j, Item("will", "will", "MD", "", None, "DEL"))
        return True


def no_will(s, r):  # I think it be cold tomorrow; perhaps he come later
    unsure = re.search(r"\b(think|sure|hope|maybe|perhaps|probably|promise|know)\b", text(s), re.I)
    for i, v in wills(s, r, lambda i, v: s[i].low == "will" and v == i + 1 and i and s[-1].w != "?" and (s[v].low == "be" or unsure)):
        if s[v].low == "be" and v + 1 < len(s) and s[v + 1].tag == "JJ" and r.random() < .5:  # tomorrow it is cold
            who = s[i - 1].low
            del s[i]
            return change(s, i, "am" if who == "i" else "are" if who in ("we", "you", "they") or s[i - 1].tag == "NNS" else "is", "REPL:will be") if SOON.search(text(s)) else False
        if s[i - 1].low in ("he", "she", "it") and verb(s[v]) and SOON.search(text(s)) and r.random() < .6:  # I'm sure she likes it tomorrow
            del s[i]
            return change(s, i, inflect(s[i].lemma, "VBZ"), "INS:will")
        return remove(s, i, "INS:will")


TIMED = {"train", "trains", "bus", "buses", "plane", "flight", "ship", "ferry", "boat", "film", "movie", "match", "game", "concert", "show", "play", "lesson", "class", "school", "course", "exam", "meeting", "party", "shop", "shops", "store", "bank", "library", "museum", "conference", "holidays"}


def timetable(s):  # the train leaves at ten tomorrow: right as it is
    return any(x.low in TIMED and x.dep[:5] == "nsubj" for x in s)


def go_tomorrow(s, r):  # I go to Baku tomorrow; what do you do tonight?
    if not SOON.search(text(s)) or timetable(s):
        return False
    for i in places(s, r, lambda i: i > 1 and s[i].tag == "VBG" and verb(s[i]) and s[i].low != "going" and s[i - 1].low in ARE and free(s, i - 1) and s[-1].w != "?"):
        third = s[i - 1].low == "is"
        change(s, i, inflect(s[i].lemma, "VBZ") if third else s[i].lemma, "FORM:ing")
        del s[i - 1]
        return True
    for i in places(s, r, lambda i: i > 1 and s[i].tag == "VBG" and verb(s[i]) and s[i - 1].low in ARE and free(s, i - 1) and s[-1].w != "?" and s[i + 1:] and s[i + 1].tag != "VB"):
        return remove(s, i - 1, f"INS:{s[i - 1].low}")  # I leaving tomorrow


def do_tomorrow(s, r):  # what do you do tomorrow? we don't go out tonight
    if not SOON.search(text(s)) or timetable(s):
        return False
    for i in places(s, r, lambda i: s[i].tag == "VBG" and verb(s[i]) and s[i].low != "going" or s[i].low == "going" and i + 2 < len(s) and s[i + 2].tag != "VB"):
        k = be_of(s, i)
        if k < 0 or not free(s, k, i) or not ("n't" in s[k].low or s[-1].w == "?" and k < i - 1):
            continue
        w = s[k].low
        change(s, i, s[i].lemma, "FORM:ing")
        return change(s, k, ("does" if w[:2] == "is" else "do") + ("n't" if "n't" in w else ""), f"REPL:{w}")


def will_be_order(s, r):  # will be the shops open?
    if s[-1].w != "?":
        return False
    for i, v in wills(s, r, lambda i, v: s[i].low == "will" and s[v].low == "be" and v > i + 1):
        if v + 1 >= len(s) - 1:
            continue
        s[v + 1].label = "INS:be"
        del s[v]
        s.insert(i + 1, Item("be", "be", "VB", "", None, "DEL"))
        return True


def will_can(s, r):  # you will can speak English
    for i in range(1, len(s) - 4):
        if s[i].low in ("will", "won't") and [x.low for x in s[i + 1:i + 4]] == ["be", "able", "to"] and free(s, i + 1, i + 2, i + 3, i + 4):
            s[i + 1].w, s[i + 1].label = "can", "REPL:be able to"
            del s[i + 2:i + 4]
            return True


def on_tomorrow(s, r):  # on tomorrow, in next week
    for i in places(s, r, lambda i: i and (s[i].low == "tomorrow" or s[i].low == "next" and i + 1 < len(s) and s[i + 1].low in ("week", "month", "year", "summer", "monday", "friday", "saturday", "sunday"))
                    and s[i - 1].tag not in ("IN", "TO", "DT") and s[i - 1].low != "the"):
        return add(s, i, r.choice(["on", "in", "at"]))


MORE = re.compile(r"\bgoing to \w+|\b(will|shall|won't) \w+|\w+ing .*\b(tomorrow|tonight|next \w+|on \w+day)\b|\b(will|won't) be able to\b|^will \w+( \w+)? be\b|\bgoing to \w+.*\?|\b(isn't|aren't) going to\b|\bwill \w+( \w+)? \w+.*\?|\bwill be\b.*\b(tomorrow|tonight|soon|next)\b|\bing\b.*\b(tomorrow|tonight)\b", re.I)
WANTED = re.compile(r"\b(am|is|are|'m|'s|'re) \w+ing .*\b(tomorrow|tonight|next (week|month|year|\w+day)|on \w+day)\b|^(shall|will) \w+|^\w+ (will|shall) (you|he|she|it|we|they|i)\b|\bshall we\b", re.I)
MISTAKES = {no_be_going: 10, go_to_do: 12, going_do: 14, going_to_doing: 10, do_going: 25, order_going: 25, will_goes: 8, will_be_go: 5,
            do_will: 14, order_will: 18, no_will: 30, will_is: 20, dont_late: 14, go_tomorrow: 40, on_tomorrow: 12, do_tomorrow: 40, will_be_order: 40, will_can: 60}
