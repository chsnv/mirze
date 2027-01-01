"""Module 15: a and the: play the tennis, by the bus, the next week, three times in week, same, Mount Everest, the news are."""
import re

from .noise import Item, add, change, free, places, remove, text
from .words import UNCOUNTABLE

GAMES = set("football tennis chess basketball soccer cards baseball golf volleyball hockey badminton".split())
RIDE = set("bus car train plane taxi bike boat bicycle air sea".split())
LANG = set("english french german spanish japanese chinese russian turkish italian arabic math maths history physics".split())
FIXED = set("same end top middle left right beginning first second third last next only whole".split())
ADJ = set("long short good bad nice hot cold blond brown black heavy hard beautiful fresh loud old useful important interesting".split())


def play_the(s, r):  # she plays the tennis, by the bus, speaks the English
    for i in places(s, r, lambda i: i and (s[i].low in GAMES and s[i - 1].lemma == "play" or s[i].low in RIDE and s[i - 1].low == "by" or s[i].low in LANG and s[i].tag in ("NNP", "NN", "JJ") and s[i - 1].lemma in ("speak", "learn", "study", "teach", "like"))
                     and (i + 1 == len(s) or s[i + 1].tag not in ("NN", "NNS", "NNP") and s[i + 1].low != "of")):
        return add(s, i, "the")


def the_next(s, r):  # I saw him the last week
    for i in places(s, r, lambda i: s[i].low in ("last", "next") and i + 1 < len(s) and re.fullmatch(r"week|month|year|night|summer|winter|spring|\w+day", s[i + 1].low) and s[i + 1].low != "birthday" and (not i or s[i - 1].tag not in ("DT", "PRP$", "IN", "POS", "NN$", "CD"))):
        if i == 0:
            s[0].w = s[0].low
            return add(s, 0, "The")
        return add(s, i, "the")


def in_week(s, r):  # three times in week, twice in the week
    for i in places(s, r, lambda i: i and i + 1 < len(s) and s[i].low in ("a", "an") and s[i + 1].low in ("day", "week", "month", "year", "hour", "minute") and s[i - 1].low in ("once", "twice", "times", "hours", "days", "kilometers", "kilometres", "miles", "dollars", "minutes", "manats")):
        return change(s, i, "in", f"REPL:{s[i].low}")


def no_same(s, r):  # they live in same street, at end of the road
    if r.random() < .5:
        return False
    for i in places(s, r, lambda i: i + 1 < len(s) and s[i].low == "the" and s[i + 1].low in FIXED and (i == 0 or s[i - 1].low not in ("all",))):
        nxt = s[i + 2].low if i + 2 < len(s) else ""
        if s[i + 1].low in ("first", "second", "third", "last", "next", "right", "left", "only", "end") and not (nxt == "of" or s[i + 1].low in ("first", "second", "third", "only") and i + 2 < len(s) and s[i + 2].tag in ("NN", "NNS")) and not (s[i + 1].low in ("left", "right") and i and s[i - 1].low == "on"):
            continue
        return remove(s, i, "INS:the")


def the_mount(s, r):  # the Mount Everest, the Oxford Street, the Tom
    for i in places(s, r, lambda i: s[i].tag == "NNP" and s[i].w[0].isupper() and s[i].w.isalpha() and (i == 0 or s[i - 1].tag not in ("NNP", "DT", "PRP$", "JJ", "CD", "NN", "NN$"))):
        two = i + 1 < len(s) and s[i + 1].tag == "NNP"
        if two and (s[i].low in ("mount", "lake") or s[i + 1].low in ("street", "airport", "station", "park", "square")) or s[i].low in ("tom", "mary") and not two and r.random() < .02:
            if i == 0:
                s.insert(0, Item("The", "the", "", "", -1, "DEL"))
                return True
            return add(s, i, "the")


def news_are(s, r):  # the news are good, my hair are long
    for i in places(s, r, lambda i: i and s[i].low in ("is", "was", "isn't", "wasn't", "has") and s[i - 1].low in UNCOUNTABLE and s[i - 1].dep == "nsubj" and s[i - 1].tag in ("NN", "NNS")):
        return change(s, i, {"is": "are", "was": "were", "isn't": "aren't", "wasn't": "weren't", "has": "have"}[s[i].low], f"REPL:{s[i].low}")


def a_good_news(s, r):  # a good news, a long hair, a hard work
    for i in places(s, r, lambda i: i and i + 1 < len(s) and s[i].low in ADJ and s[i + 1].low in UNCOUNTABLE | {"weather", "hair"} and s[i + 1].low not in ("coffee", "tea", "time", "beer") and s[i - 1].tag not in ("DT", "PRP$", "CD", "JJ", "RB", "NN$", "RBR", "RBS") and s[i - 1].low not in ("some", "any", "no", "much", "such") and (i + 2 >= len(s) or s[i + 2].tag not in ("NN", "NNS", "HYPH"))):
        return add(s, i, "an" if s[i].low[0] in "aeiou" and s[i].low != "useful" else "a")


MORE = re.compile(r"\bplay\w* (football|tennis|chess|basketball|soccer|cards|baseball|golf|volleyball)\b|\bby (bus|car|train|plane|taxi|bike|boat)\b|\b(once|twice|times|hours|days|miles|dollars|kilometers) an? (day|week|month|year|hour|minute)\b|\bthe (same|end of|top|middle|beginning)\b|\bon the (left|right)\b|\b(Mount|Lake) [A-Z]|\b(news|hair|furniture|advice|information|money|luggage|homework) (is|was|isn't|wasn't)\b|\b(long|short|black|brown|blond) hair\b|\b(good|bad) (news|weather|luck)\b", re.I)
WANTED = MORE
MISTAKES = {play_the: 14, the_next: 10, in_week: 40, no_same: 12, the_mount: 10, news_are: 20, a_good_news: 20}
