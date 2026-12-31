"""More rules for modules 1 to 3, found with the third round of fresh exams. The same form as in grammar.py."""
import re

from .fix import forms
from .grammar import I_BE, NOW_BE, OWNER, base_of, is_base, subject
from .past import COUNT, GOES_ON, HAVE, UNIT, WAS, about_past, is_past, simple
from .tricky import END
from .words import OFTEN

NO_MANY = set("bread money furniture advice information homework luggage rice cheese butter".split())
# He was tired, late…: words that need am / is / are
STATE = set("late tired ill sick hungry thirsty angry busy asleep ready afraid happy sad".split())
ONCE = set("buy start call leave arrive come meet die finish move lose find see get begin sell phone".split())
THE = OWNER | {"the", "this", "that", "these", "those"}


def slips(w, low, q):
    n = len(low)
    if q and low[0] in ("don't", "doesn't") and low[1] != "i" and (s := subject(w, low, 1)) and 1 + s[0] < n and base_of(low[1 + s[0]], 3):
        return 0, 1, [s[1] + "n't"], "zaman-indi"  # don't you listening now?
    if low[0] in I_BE and low[1] in OFTEN and low[2] in NOW_BE and low[3] not in END and not q:
        return 1, 3, [w[2], w[1]], "zerf-yeri"  # we often are tired
    if low[:1] == ["the"] and low[1] in ("life", "happiness") and low[2] == "is":
        return 0, 2, [w[1]], "artiq-artikl"
    if low[0] in ("my", "his", "her") and low[1] == "name" and n in (3, 4) and w[2][:1].isupper() and (n == 3 or low[3] in END):
        return 2, 2, ["is"], "be-lazim"  # my name Rəşad
    if low[0] == "who's" and low[2] in ("is", "are") and low[3] in ("this", "that", "these", "those", "it"):
        return 0, 1, ["whose"], "oxsar-soz"
    if q and low[0] == "how" and low[1] in ("many", "much") and (b := base_of(low[3], 0)) and (s := subject(w, low, 4)) and 4 + s[0] < n and low[4 + s[0]] in END:
        return 3, 4 + s[0], ["does" if s[1] == "is" else "do", *w[4:4 + s[0]], b], "sual-do"  # how many languages speaks your teacher?
    for i in range(min(n - 1, 3)):
        if low[i] in ("information", "advice", "furniture", "homework", "money", "news", "luggage") and low[i + 1] in ("are", "aren't", "were", "weren't") and (not i or low[i - 1] in THE):
            return i + 1, i + 2, [{"are": "is", "aren't": "isn't", "were": "was", "weren't": "wasn't"}[low[i + 1]]], "be-uygunluq"
    for i in range(1, n - 3):
        if low[i] in ("like", "likes", "love", "loves", "enjoy", "enjoys") and low[i + 1:i + 3] == ["very", "much"] and (s := subject(w, low, 0)) and s[0] == i and low[-1] in END and 0 < n - 1 - (i + 3) < 4 and not {"to", "when", "that", "how", ",", "for", "and"} & set(low[i + 3:]):
            what = w[i + 3:n - 1]  # she likes very much the coffee
            return i + 1, n - 1, [*what, "very", "much"], "zerf-yeri"
        if low[i] in ("is", "are") and low[i + 1] == "costing" and not {"now", "me", "us", "you", "him", "her", "them"} & set(low):
            return i, i + 2, ["costs" if low[i] == "is" else "cost"], "hal-felleri"
    for i in range(n - 2):
        x = low[i]
        if q and x in ("have", "has") and (s := subject(w, low, i + 1)) and i + 1 + s[0] < n and low[i + 1 + s[0]] == "got" and x != HAVE[s[1]]:
            return i, i + 1, [HAVE[s[1]]], "have-has"
        if x == "never" and low[i + 2] == "something" and low[i + 3:i + 4] in (["."], ["!"]):
            return i + 2, i + 3, ["anything"], "some-any"
        if x in ("two", "three", "four", "five") and low[i + 1] in NO_MANY and low[i + 2] in END | {",", "for", "and", "in", "on"}:
            return i, i + 1, ["some"], "tek"
        if x == "this" and low[i + 1] in ("colours", "colors", "shoes", "trousers", "jeans", "glasses", "gloves", "socks", "books", "flowers", "pictures", "photos", "birds", "words", "exercises", "questions") and i:
            return i, i + 1, ["these"], "this-these"


def past_slips(w, low, q):
    n, t = len(low), " ".join(low)
    s = subject(w, low, 0)
    if s and not q and s[0] + 1 < n:
        k = s[0]
        if low[k] in STATE and about_past(low) and low[k + 1] not in ("to", "them", "him", "her", "me", "us", "at", "against") and not low[k + 1].endswith(("self", "selves")):
            return k, k, [WAS[s[1]]], "be-lazim"  # the bus late this morning, so I missed it
        if low[k] in NOW_BE | {"was", "were"} and (low[k + 1] in ("went", "came", "arrived", "slept") or low[k + 1] == "walked" and low[k + 2:k + 3] in (["home"], ["to"])) and low[k + 2] != "in":
            return k, k + 1, [], "artiq-be"  # we are walked home
        if low[k] in ("have", "has") and low[k + 1] == "been" and low[k + 2] not in ("to", "there", "in", "at") and not base_of(low[k + 2], 3) and "when" in low[k:]:
            j = low.index("when", k)
            b = subject(w, low, j + 1)
            if b and j + 1 + b[0] < n and is_past(low[j + 1 + b[0]]) and not {",", ".", "since"} & set(low[k:j]):
                return k, k + 2, [WAS[s[1]]], "perfect-ve-vaxt"  # I have been happy when I heard
        if base_of(low[k], 1) in GOES_ON and not is_base(low[k]) and re.search(r"\bwhen (i|we) (saw|met) (him|her|them) \.?$", t) and "," not in low:
            return k, k + 1, [WAS[s[1]], forms()["verbs"][base_of(low[k], 1)][3]], "indiki-davam"
    for i in range(n - 2):  # what did your grandfather did?
        if q and low[i] == "did" and (a := subject(w, low, i + 1)) and low[i + 1 + a[0]:i + 2 + a[0]] == ["did"]:
            return i + 1 + a[0], i + 2 + a[0], ["do"], "do-dan-sonra"
    if low[:2] == ["who", "did"] and is_past(low[2]) and not is_base(low[2]):
        return 1, 2, [], "who-sual"  # who did wrote this song?


def done_slips(w, low, q):
    n, t = len(low), " ".join(low)
    end = n - 1 if low[-1] in END else n
    if "yet" in low:
        i = low.index("yet")
        if 1 < i < end - 1 and low[i + 1] in THE - {"that"} and low[i + 2] not in UNIT | {"morning", "evening", "afternoon", "summer", "winter", "spring", "autumn"} and {"have", "has", "haven't", "hasn't"} & set(low[:i]) and not {",", "and", "but"} & set(low[i:]):
            return i, end, [*w[i + 1:end], "yet"], "zerf-yeri"  # have you read yet this book?
        if q and low[0] in ("is", "are") and i == end - 1 and (s := subject(w, low, 1)) and simple(low[1 + s[0]]) in ("leave", "arrive", "come", "eat", "begin", "call"):
            return 0, 1, [HAVE[s[1]]], "perfect-forma"  # are they left yet?
    for i in range(1, n - 1):
        if low[i] in ("haven't", "hasn't") and low[i + 1] == "still":
            return (i + 1, i + 2, [], "zerf-yeri") if low[end - 1] == "yet" else (i, i + 2, ["still", w[i]], "zerf-yeri")
        if low[i] == "since" and low[i + 1] in ("i", "he", "she") and low[i + 2] in ("am", "is") and low[i + 3:i + 4] and (low[i + 3] in COUNT - {"a", "an", "few", "many"}) and {"have", "has"} & set(low[:i]):
            return i + 2, i + 3, ["was"], "kecmis-zaman"  # since he is five
        if low[i] == "since" and i + 2 < n and low[i + 1] in COUNT and low[i + 2] in UNIT and low[i + 3:i + 4] and low[i + 3] in END:
            a = next((j for j in range(i, -1, -1) if low[j] in END), -1) + 1
            if any(base_of(x, 1) in ONCE and not is_base(x) for x in low[a:i]) and not {"have", "has", "haven't", "hasn't", "had", "'ve"} & set(low[a:i]):
                return i, i + 3, [w[i + 1], w[i + 2], "ago"], "since-for"  # I bought it since a month
    if q and low[:2] == ["how", "long"]:
        if low[2] in ("do", "does") and (s := subject(w, low, 3)) and low[3 + s[0]] in ("live", "work", "study") and low[4 + s[0]] == "here":
            return 2, 4 + s[0], [HAVE[s[1]], *w[3:3 + s[0]], forms()["verbs"][low[3 + s[0]]][2]], "perfect-forma"
        if low[2] in NOW_BE and (s := subject(w, low, 3)) and re.match(r"in (the army|hospital|prison)\b", " ".join(low[3 + s[0]:])):
            return 2, 3 + s[0], [HAVE[s[1]], *w[3:3 + s[0]], "been"], "perfect-forma"
        if low[2] in ("have", "has") and (s := subject(w, low, 3)) and "been" not in low and low[3 + s[0]] in ("in", "at", "here", "there", "ill", "sick", "married"):
            return 3 + s[0], 3 + s[0], ["been"], "perfect-forma"
    k = 2 if low[:2] == ["how", "long"] else 1 if low[0] in ("where", "why", "what", "how") else 0
    if q and k and (s := subject(w, low, k)) and k + s[0] + 1 < n and low[k + s[0]] in ("have", "has") and (simple(low[k + s[0] + 1]) or low[k + s[0] + 1] in ("had", "been")):
        return k, k + s[0] + 1, [HAVE[s[1]], *w[k:k + s[0]]], "sual-sirasi"  # how long your parents have had it?
    if q and k == 1 and low[1] in ("have", "has") and (s := subject(w, low, 2)) and low[2 + s[0]] == "been" and re.search(r"\b(yesterday|last (night|week|month|year|\w+day)) \?$", t) and not base_of(low[3 + s[0]], 3):
        return 1, 3 + s[0], ["were" if s[1] != "is" and s[1] != "am" else "was", *w[2:2 + s[0]]], "perfect-ve-vaxt"  # where have you been last night?


WAVE1 = [slips, past_slips, done_slips]
