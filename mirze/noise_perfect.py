"""Module 3, have done: just / already / yet, ever, how long, for / since / ago, have done or did."""
import re

from .noise import MODAL, PAST_TIME, Item, add, change, free, inflect, places, remove, text, verb

HAVE = {"have", "has", "haven't", "hasn't"}
HELPER = MODAL | {"to", "not", "never"}  # "must have been" has nothing to do with this module
LITTLE = {"just", "already", "never", "ever"}
SINCE = re.compile(r"\bsince\b", re.I)
LONG = re.compile(r"\b(since|how long|for (a long time|ages|(\w+ )?(years|months|weeks|days|hours|minutes)))\b", re.I)


def done(s, i):
    """The place of the third form that belongs to the have at place i, or -1."""
    for j in range(i + 1, min(i + 7, len(s))):
        if s[j].tag == "VBN" and (s[i].head is s[j] or s[j].low == "been"):
            return j
    return -1


def haves(s, r, test=lambda i, j: True):
    return places(s, r, lambda i: s[i].low in HAVE and not (i and s[i - 1].low in HELPER) and done(s, i) > 0 and free(s, done(s, i)) and test(i, done(s, i)))


def am_finished(s, r):  # I am finished my work
    for i in haves(s, r, lambda i, j: verb(s[j]) and s[i].low in ("have", "has") and j + 1 < len(s) and s[j + 1].tag in ("DT", "PRP$", "PRP", "NNP")):
        who = s[i - 1].low if i else s[i + 1].low
        return change(s, i, "is" if s[i].low == "has" else "am" if who == "i" else "are", f"REPL:{s[i].low}")


def did_have_done(s, r):  # did you have eaten? we didn't have eaten; did you ever been
    for i in haves(s, r):
        w, j = s[i].low, done(s, i)
        asks = s[-1].w == "?" and i + 1 < j and s[i + 1].tag in ("PRP", "NNP", "NN", "NNS") and "n't" not in w
        if not asks and "n't" not in w:
            continue
        wrong = r.choice(["did", "did", "does" if w[:3] == "has" else "do"]) + ("n't" if "n't" in w else "")
        at = j if asks else i + 1
        return change(s, i, wrong, f"REPL:{w}") and (add(s, at, "have") if r.random() < .6 or not asks else True)


def just_later(s, r):  # they have arrived just; has finished already
    for i in places(s, r, lambda i: s[i].low in LITTLE and i and s[i - 1].low in HAVE | {"i", "you", "we", "they", "he", "she", "it"} and i + 2 < len(s) and s[i + 1].tag == "VBN" and free(s, i + 1)):
        s[i], s[i + 1] = s[i + 1], s[i]
        s[i].label = "SWAP"
        return True


def just_before(s, r):  # we never have met
    for i in places(s, r, lambda i: s[i].low in LITTLE - {"ever"} and i > 1 and s[i - 1].low in ("have", "has") and s[i - 2].tag in ("PRP", "NN", "NNP", "NNS") and free(s, i - 1)):
        s[i], s[i - 1] = s[i - 1], s[i]
        s[i - 1].label = "SWAP"
        return True


def ever_you(s, r):  # have ever you been
    for i in places(s, r, lambda i: s[i].low == "ever" and i > 1 and s[i - 1].tag == "PRP" and s[i - 2].low in ("have", "has") and free(s, i - 1)):
        s[i], s[i - 1] = s[i - 1], s[i]
        s[i - 1].label = "SWAP"
        return True


def yet_already(s, r):  # she hasn't called already
    for i in places(s, r, lambda i: s[i].low == "yet" and i > len(s) - 4 and re.search(r"\b(haven't|hasn't|not)\b", text(s), re.I)):
        return change(s, i, r.choice(["already", "already", "still"]), "REPL:yet")


def already_before(s, r):  # she hasn't already bought the bread
    for i in places(s, r, lambda i: s[i].low == "yet" and i == len(s) - 2):
        k = next((k for k in range(i) if s[k].low in ("haven't", "hasn't")), -1)
        if k >= 0 and s[k + 1].tag == "VBN" and free(s, k + 1, i + 1):
            del s[i]
            s[i].label = "INS:yet"
            return add(s, k + 1, "already")


def yet_for_already(s, r):  # she has yet gone
    for i in places(s, r, lambda i: s[i].low == "already" and i and s[i - 1].low in ("have", "has")):
        return change(s, i, "yet", "REPL:already")


def long_time(s, r):  # how long time have you had it?
    for i in places(s, r, lambda i: s[i].low == "long" and i and s[i - 1].low == "how" and s[-1].w == "?" and i + 1 < len(s) and s[i + 1].low in ("have", "has", "did", "do", "does", "is", "are", "will", "can", "was", "were")):
        s.insert(i + 1, Item("time", "time", "NN", "", None, "DEL"))
        return True


def havent_never(s, r):  # I haven't never been
    for i in places(s, r, lambda i: s[i].low == "never" and i and s[i - 1].low in ("have", "has") and not (i > 1 and s[i - 2].low in HELPER)):
        w = s[i - 1].low
        return change(s, i - 1, w + "n't", f"REPL:{w}")


def be_for_been(s, r):  # have you ever be to London
    for i in haves(s, r, lambda i, j: s[j].low == "been"):
        return change(s, done(s, i), r.choice(["be", "be", "was"]), "REPL:been")


def been_in_to(s, r):  # have you ever been in London
    for i in places(s, r, lambda i: s[i].low == "to" and i and s[i - 1].low == "been" and i + 1 < len(s) and s[i + 1].tag == "NNP" and re.search(r"\b(ever|never|times|twice|once)\b", text(s), re.I)):
        return change(s, i, r.choice(["in", "at"]), "REPL:to")


def present_since(s, r):  # I live here since 2015, she is ill since Monday, how long do you know him
    if not LONG.search(text(s)):
        return False
    since = SINCE.search(text(s))

    def test(i, j):
        return s[i].low in ("have", "has") and (since or s[j].low == "been" or s[j].lemma in ("know", "have"))
    for i in haves(s, r, test):
        w, j = s[i].low, done(s, i)
        been = s[j].low == "been"
        asks = i + 1 < j and s[i + 1].tag in ("PRP", "NN", "NNS", "NNP", "PRP$", "DT")
        who = s[i + 1].low if asks else s[i - 1].low if i else ""
        be = "is" if w == "has" else "am" if who == "i" else "are"
        if asks and been:  # how long are you in Baku: been comes before the next word
            return change(s, i, be, f"REPL:{w}") and free(s, j, j + 1) and remove(s, j, "INS:been")
        if asks:
            return change(s, i, "does" if w == "has" else "do", f"REPL:{w}") and change(s, j, s[j].lemma, "FORM:en")
        if been:
            if not change(s, j, be, "REPL:been"):
                return False
        elif not verb(s[j]) or not change(s, j, inflect(s[j].lemma, "VBZ") if w == "has" else s[j].lemma, "FORM:en"):
            return False
        del s[i]
        return True


def no_have(s, r):  # I lived here since 2015, she been ill
    for i in haves(s, r, lambda i, j: i and j == i + 1 and s[i].low in ("have", "has") and (s[j].low == "been" or SINCE.search(text(s)) or inflect(s[j].lemma, "VBD") != s[j].low)):
        return remove(s, i, f"INS:{s[i].low}")


def since_long(s, r):  # since a long time, for Monday, from 2018
    for i in places(s, r, lambda i: s[i].low in ("for", "since") and i + 1 < len(s) and re.search(r"\b(have|has|haven't|hasn't|'ve|been)\b|'ve\b|'s been", text(s), re.I)):
        rest = " ".join(x.low for x in s[i + 1:i + 4])
        if s[i].low == "for" and re.match(r"(a (long time|while|week|month|year)|ages|(\w+ )?(years|months|weeks|days|hours|minutes))\b", rest):
            return change(s, i, "since", "REPL:for")
        if s[i].low == "since" and re.match(r"(\d{4}|\w+day|this morning|last \w+|then|\w+ o'clock|january|march|april|may|june|july|august|september|october)\b", rest):
            return change(s, i, r.choice(["for", "from", "from"]), "REPL:since")


UNIT = ("years", "year", "months", "month", "weeks", "week", "days", "day", "hours", "hour", "minutes")


def before_ago(s, r):  # we met before two years, since two years
    for i in places(s, r, lambda i: s[i].low == "ago" and i > 1 and i + 1 < len(s) and s[i - 1].low in UNIT and s[i - 2].tag in ("CD", "DT", "JJ") and free(s, i - 1, i - 2, i + 1)):
        k = i - 2
        if k and s[k].tag == "JJ" and s[k - 1].low == "a":
            k -= 1
        if k == 0 or s[k - 1].low in ("until", "since", "till", "from"):
            continue
        s[i + 1].label = "INS:ago"
        del s[i]
        return add(s, k, r.choice(["before", "before", "since"]))


def have_seen_yesterday(s, r):  # when have you arrived? I haven't gone yesterday, he has died in 1990
    t = text(s)
    when = re.match(r"(when|what time)\b", t, re.I)
    if not (PAST_TIME.search(t) or when or re.search(r"\bon (mon|tues|wednes|thurs|fri|satur|sun)day\b", t, re.I)) or re.search(r"\bsince\b", t, re.I):
        return False
    for i in places(s, r, lambda i: s[i].low in ("did", "didn't") and s[i].head in s[i + 1:] and s[i].head.tag == "VB" and verb(s[i].head) and free(s, s.index(s[i].head))):
        v, w = s[i].head, s[i].low
        who = s[i + 1] if w == "did" else s[i - 1] if i else s[i]
        have = "has" if who.low in ("he", "she", "it") or who.tag in ("NN", "NNP") else "have"
        k = s.index(v)
        part = inflect(v.lemma, "VBN")
        if part == v.lemma or change(s, k, part, "FORM:base"):
            return change(s, i, have + w[3:], f"REPL:{w}")
    for i in places(s, r, lambda i: i and s[i].tag == "VBD" and verb(s[i]) and s[i - 1].tag in ("NN", "NNP", "NNS") and free(s, i - 1)):
        part = inflect(s[i].lemma, "VBN")
        if part and part != s[i].low:
            change(s, i, part, "FORM:ed")
        return add(s, i, "have" if s[i - 1].tag == "NNS" else "has")


def be_little(s, r):  # they are already left, she is never been there
    for i in haves(s, r, lambda i, j: s[i].low in ("have", "has") and s[i + 1].low in LITTLE):
        who = s[i - 1].low if i else ""
        return change(s, i, "is" if s[i].low == "has" else "am" if who == "i" else "are", f"REPL:{s[i].low}")


def did_since(s, r):  # I didn't see him since Monday
    if not LONG.search(text(s)):
        return False
    for i in haves(s, r, lambda i, j: s[i].low in ("haven't", "hasn't") and j == i + 1 and verb(s[j])):
        w, wrong = s[i].low, "didn't" if r.random() < .6 else "don't" if s[i].low == "haven't" else "doesn't"
        return change(s, done(s, i), s[done(s, i)].lemma, "FORM:en") and change(s, i, wrong, f"REPL:{w}")


def since_have(s, r):  # we have been friends since we have met
    for i in places(s, r, lambda i: s[i].low == "since" and i + 2 < len(s) and s[i + 1].tag == "PRP" and s[i + 2].tag == "VBD" and verb(s[i + 2]) and re.search(r"\b(have|has|haven't|hasn't|'ve)\b", text(s), re.I)):
        part = inflect(s[i + 2].lemma, "VBN")
        if not free(s, i + 2) or not part:
            continue
        if part != s[i + 2].low:
            change(s, i + 2, part, "FORM:ed")
        return add(s, i + 2, "has" if s[i + 1].low in ("he", "she", "it") else "have")


def for_clause(s, r):  # they have lived here for they got married
    for i in places(s, r, lambda i: s[i].low == "since" and i > 2 and i + 2 < len(s) and s[i + 1].tag in ("PRP", "PRP$", "NNP") and any(x.tag == "VBD" for x in s[i + 2:i + 5])):
        return change(s, i, r.choice(["for", "from"]), "REPL:since")


def first_time(s, r):  # this is the first time I drive a lorry
    if not re.search(r"\bthe (first|second|third|only|last) time\b", text(s), re.I):
        return False
    for i in haves(s, r, lambda i, j: s[i].low in ("have", "has") and verb(s[j]) and i and s[i - 1].tag in ("PRP", "NNP") and j - i < 3):
        w, j = s[i].low, done(s, i)
        if change(s, j, inflect(s[j].lemma, "VBZ") if w == "has" else s[j].lemma, "FORM:en"):
            del s[i]
            return True


# Sentences that few have: each is used several times
MORE = re.compile(r"\b(have|has)\b.*\b(since|for (a long|ages|\w+ (years|months|weeks|days|hours|minutes)))\b|\bhow long (have|has)\b|\bago\b|\bever\b|\byet\b|\bthe (first|second|third|only|last) time\b.*\b(have|has)\b", re.I)
MISTAKES = {am_finished: 8, did_have_done: 8, just_later: 14, just_before: 10, ever_you: 40, yet_already: 40, already_before: 30, yet_for_already: 25, long_time: 60, havent_never: 14, be_for_been: 6, been_in_to: 60,
            present_since: 50, no_have: 5, since_long: 20, before_ago: 40, have_seen_yesterday: 20,
            be_little: 24, did_since: 40, since_have: 40, for_clause: 20, first_time: 50}
WANTED = re.compile(r"\b(have|has|haven't|hasn't)\b.*\b(just|already|yet|ever|never|since|for|been)\b|\btime \w+ (have|has)\b|\bago\b|\w've (just|already|never|been)\b|^(when|what time) did\b", re.I)
