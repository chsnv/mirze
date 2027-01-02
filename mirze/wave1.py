"""More rules for modules 1 to 3, found with the third round of fresh exams. The same form as in grammar.py."""
import re

from .fix import compare, forms
from .grammar import I_BE, NOW_BE, OWNER, base_of, is_base, is_name, subject
from .past import SINCE, COUNT, GOES_ON, HAVE, UNIT, WAS, about_past, is_past, simple, third
from .tricky import END
from .words import ACTION, OFTEN

NO_MANY = set("bread money furniture advice information homework luggage rice cheese butter".split())
# He was tired, late…: words that need am / is / are
STATE = set("late tired ill sick hungry thirsty angry busy asleep ready afraid happy sad".split())
ONCE = set("buy start call leave arrive come meet die finish move lose find see get begin sell phone".split())
TWICE = {"hearded": "heard", "wented": "went", "camed": "came", "boughted": "bought", "tooked": "took", "gaved": "gave", "maded": "made", "broked": "broke", "spoked": "spoke",
         "wroted": "wrote", "tolded": "told", "saided": "said", "thoughted": "thought", "caughted": "caught", "taughted": "taught", "losted": "lost", "sented": "sent", "slepted": "slept"}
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
        if low[k] in NOW_BE | {"was", "were"} and (low[k + 1] in ("went", "came", "arrived", "slept") or low[k + 1] == "walked" and low[k + 2:k + 3] in (["home"], ["to"])) and low[k + 2] != "in" and not {"just", "already", "yet"} & set(low):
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


def fourth(w, low, q):
    """What the fourth round of fresh exams missed."""
    n, t = len(low), " ".join(low)
    s = subject(w, low, 0)
    verbs = forms()["verbs"]
    if low[0] == "ever" and low[1] in I_BE and low[2] in ("have", "has") and simple(low[3]):
        return 0, 3, [HAVE[I_BE[low[1]]], w[1], "ever"], "zerf-yeri"  # ever you have broken a bone?
    k = 1 if low[0] in ("have", "has") else 0
    if q and k and (a := subject(w, low, 1)) and low[1 + a[0]] == "yet" and simple(low[2 + a[0]]) and not {",", "what", "that", "who", "how"} & set(low):
        i, end = 1 + a[0], n - 1
        return i, end, [*w[i + 1:end], "yet"], "zerf-yeri"  # have you yet paid the bill?
    if low[0] in ("have", "has") and (a := subject(w, low, 1)):
        i = 1 + a[0] + (low[1 + a[0]] in ("ever", "never", "already", "just"))
        if i < n and third(low[i]):
            return i, i + 1, [third(low[i])], "perfect-forma"  # have you ever saw this film?
    if s and not q and s[0] + 2 < n:
        k, have = s[0], HAVE[s[1]]
        if low[k] in NOW_BE and low[k + 1] in ("never", "already", "just") and (low[k + 2] == "been" or simple(low[k + 2]) in ("leave", "arrive", "come", "eat", "buy") or low[k + 2] == "seen" and low[k - 1] in I_BE) and "by" not in low:
            return k, k + 1, [have], "perfect-forma"  # they are already left
        if low[k:k + 3] == [have, "been", "born"] and low[0] in ("i", "he", "she", "you"):
            return k, k + 2, [WAS[s[1]]], "perfect-ve-vaxt"
        if low[k] == "didn't" and is_base(low[k + 1]) and (m := SINCE.search(t)) and not re.search(r"(was|were) ", m[0]) and "because" not in low:
            return k, k + 2, [have + "n't", verbs[low[k + 1]][2]], "perfect-forma"  # I didn't see him since Monday
        if low[k] == have and re.search(r"\bon (mon|tues|wednes|thurs|fri|satur|sun)day [.!]$", t) and simple(low[k + 1]) in ONCE | {"go"} and not {"never", "already", "ever", "and", "but"} & set(low):
            return k, k + 2, [verbs[simple(low[k + 1])][1]], "perfect-ve-vaxt"  # he has sold his car on Friday
        if low[k] in ("was", "were") and low[k + 1:k + 3] == ["going", "to"] and w[k + 3][:1].isupper() and re.search(r"\b(ago|yesterday|last \w+) [.!]$", t):
            return k, k + 2, ["went"], "kecmis-zaman"
        if "and" in low[k + 1:]:  # he put on his coat and goes out
            i = low.index("and", k + 1)
            past = is_past(low[k]) or s[1] == "is" and low[k] in ("put", "cut", "hit", "let", "shut", "read")
            b = base_of(low[i + 1], 0)
            if past and b in ("go", "come", "sit", "take", "give", "open", "close", "say", "eat", "buy", "get", "make", "run") and not {"now", "every", "always", "usually", "often", "that", "today", "still", "who", "said", ","} & set(low):
                return i + 1, i + 2, [verbs[b][1]], "kecmis-zaman"
        if low[k] == "too" and w[k - 1].islower() and "'" not in low[k - 1] and not is_past(low[k + 1]) and not base_of(low[k - 1], 0) and k + 3 == n and low[-1] in END and low[k + 1] not in OFTEN and low[k + 1] not in verbs:
            return k, k, [WAS[s[1]] if about_past(low) else s[1]], "be-lazim"  # this soup too salty
    m = re.match(r"(this|it) is the (first|second|third|last|only) time ", t)
    if m and not q:
        a = subject(w, low, 5)
        v = low[5 + a[0]] if a and 5 + a[0] < n else ""
        b = v if is_base(v) else base_of(v, 0)
        if b in ACTION | {"see", "drive", "hear", "try", "visit"}:
            return 5 + a[0], 6 + a[0], [HAVE[a[1]], verbs[b][2]], "perfect-forma"  # this is the first time I drive a lorry
    if re.match(r"there (is|are) \w+ (kilometres|kilometers|miles|metres|meters|minutes|hours) from\b", t):
        return 0, 2, ["it", "is"], "there-it"
    if q and low[:2] == ["it", "is"] and low[2] in ("a", "an") and "near" in low[4:]:
        return 0, 2, ["is", "there"], "there-it"
    if q and low[:2] == ["how", "long"] and (a := subject(w, low, 3)):
        k, have = 3 + a[0], HAVE[a[1]]
        if low[2] in NOW_BE and low[k] in ("a", "an") and (low[3] in I_BE and low[3] != "it" or w[3][:1].isupper()):
            return 2, k, [have, *w[3:k], "been"], "perfect-forma"  # how long are you a member?
        if low[2] in ("do", "does") and low[k] == "have" and low[k + 1] in ("this", "that", "your", "these", "those", "his", "her") and "for" not in low:
            return 2, k + 1, [have, *w[3:k], "had"], "perfect-forma"  # how long do you have this phone?
    if q and low[0] in ("what", "where", "who", "how", "why"):
        a = subject(w, low, 1)
        if a and low[1 + a[0]] in ("haven't", "hasn't") and simple(low[2 + a[0]]):
            return 1, 2 + a[0], [HAVE[a[1]] + "n't", *w[1:1 + a[0]]], "sual-sirasi"  # why you haven't called me?
        a = subject(w, low, 2) if low[1] in ("have", "has") else None
        if a and (b := simple(low[2 + a[0]])) and b != "be" and re.search(r"\b(yesterday|last (night|week|month|year|summer|weekend|\w+day)) \?$", t):
            return 1, 3 + a[0], ["did", *w[2:2 + a[0]], b], "perfect-ve-vaxt"  # what have you done last weekend?
    for i in range(1, n - 2):
        x = low[i]
        if x in ("don't", "doesn't", "didn't") and "if" not in low and is_base(low[i + 1]) and low[i + 2] == "something" and low[i + 3:i + 4] in (["."], ["!"]):
            return i + 2, i + 3, ["anything"], "some-any"
        if low[i:i + 3] == ["got", "not", "any"] and low[i - 1] in ("have", "has"):
            return i - 1, i + 2, [low[i - 1] + "n't", "got"], "have-inkar"
        if x == "since" and low[i + 1] in I_BE and low[i + 2] in ("have", "has") and simple(low[i + 3]) in ONCE | {"forget", "marry"} and {"have", "has", "haven't", "hasn't"} & set(low[:i]):
            return i + 2, i + 4, [verbs[simple(low[i + 3])][1]], "perfect-ve-vaxt"  # since I have forgotten his birthday
        if x == "for" and low[i + 1] in I_BE and low[i + 1] not in ("it", "you") and low[i + 2:i + 3] and base_of(low[i + 2], 1) and not is_base(low[i + 2]) and {"have", "has", "haven't", "hasn't"} & set(low[:i]) and "what" not in low:
            return i, i + 1, ["since"], "since-for"  # they have lived here for they got married
    for i in range(n):
        if low[i] in TWICE:
            return i, i + 1, [TWICE[low[i]]], "kecmis-zaman"


def fifth(w, low, q):
    """What the fifth round of module 3 missed."""
    n, t = len(low), " ".join(low)
    s = subject(w, low, 0)
    verbs = forms()["verbs"]
    if q and low[0] in ("have", "has", "do", "does", "did", "is", "are", "was", "were") and low[1] == "not" and low[2] in I_BE:
        return 0, 3, [w[0] + "n't", w[2]], "sual-sirasi"  # have not they called you?
    for i in range(2, n - 1):
        if low[i] == "before" and low[i + 1] == "ago":
            return i, i + 1, [], "artiq-onsoz"
    if q and low[0] in ("have", "has") and "yet" in low[2:n - 2] and "," not in low:
        i, a = low.index("yet"), subject(w, low, 1)
        if a and i == 2 + a[0] and simple(low[i - 1]) and low[i + 1] in ("a", "an", "the", "my", "your", "his", "her", "our", "their"):
            return i, n - 1, [*w[i + 1:n - 1], "yet"], "zerf-yeri"  # has he found yet a job?
    if low[0] == "when" and (a := subject(w, low, 1)):
        k = 1 + a[0]
        if low[k:k + 2] in (["has", "been"], ["have", "been"]) and low[k + 2] in ("a", "at", "young", "little", "small") and "," in low:
            return k, k + 2, [WAS[a[1]]], "perfect-ve-vaxt"  # when he has been a child
    for m in ([0] + [i + 1 for i in range(n - 3) if low[i] in (".", "?", "!")]) if low[-1] == "." else []:
        a = subject(w, low, m)
        k = m + a[0] if a else n
        if k + 3 < n and low[k] in NOW_BE and low[k + 1].endswith("ing") and (j := next((i for i in range(k + 2, n - 2) if low[i] == "since"), 0)) and low[-2] in ("hour", "hours", "minutes", "days", "weeks", "months", "years") and n - j in (4, 5) and "." not in low[k:-1]:
            return k, j + 1, [HAVE[a[1]], "been", *w[k + 1:j], "for"], "since-for"  # I am waiting for you since an hour
    if not s or q or s[0] + 2 >= n:
        return None
    k, have = s[0], HAVE[s[1]]
    if low[k] == have and simple(low[k + 1]) and low[-2] == "yet" and low[-1] in END and not {"not", "no", "never", "nobody", "nothing", "none", "few", "little", "and", "but", ","} & set(low):
        return k, n - 1, [w[k], "already", *w[k + 1:n - 2]], "zerf-yeri"  # the shops have closed yet
    if low[k] in NOW_BE and low[k + 1:k + 4] == ["already", "gone", "to"]:
        return k, k + 1, [have], "perfect-forma"
    if low[k] == have + "n't" and (b := simple(low[k + 1])) and re.search(r"\bon (mon|tues|wednes|thurs|fri|satur|sun)day [.!]$", t) and not {"since", "yet", "and", "but"} & set(low):
        return k, k + 2, ["didn't", b], "perfect-ve-vaxt"  # she hasn't come to work on Tuesday
    b = base_of(low[k], 0) or (low[k] if is_base(low[k]) else "")
    if b in ("live", "work", "know", "study", "teach") and low[k] in (b, verbs[b][0]) and re.search(r"\bfor (\w+|a long|many) (years|months|time) [.!]$", t) and not {"every", "usually", "often", "always", "only", "when", "if", "then", "will", "must"} & set(low):
        return k, k + 1, [have, verbs[b][2]], "perfect-forma"  # she works in this shop for six years


def at_one(w, low, q):
    """Yes, she has eaten at one o'clock."""
    m = re.search(r"\bat \w+ o'clock [.!]$", " ".join(low))
    if not m or {"since", "already", "never", "ever", "always", "often", "every"} & set(low[max(0, len(low) - 9):]):
        return None
    for i in range(1, len(low) - 4):
        if low[i] in ("have", "has") and low[i - 1] in I_BE and (b := simple(low[i + 1])) and b not in ("be", "have") and not {",", "."} & set(low[i:-1]):
            return i, i + 2, [forms()["verbs"][b][1]], "perfect-ve-vaxt"


ONE_THING = set("""book bag car house flat phone pen room job dog cat coat jacket hat shirt dress computer laptop bike key umbrella desk chair table garden kitchen garage office school lesson city country notebook
camera ball letter address number cup glass bottle ticket question example idea plate lamp map shop hotel picture film sandwich cake watch box knife""".split())
ASKED = {"like": "like", "want": "want", "live": "live", "work": "work", "need": "need", "love": "love", "prefer": "prefer", "come": "come", "go": "go", "study": "study", "cost": "cost"}
READY = STATE | set("open closed married good expensive cheap difficult easy hot cold new old big small interesting free bored worried".split())


def turned(w, low, q):
    """The order of a question turned round, which the model cannot write with one change per word: where lives your brother? are ready your children?"""
    n = len(low)
    if q and n > 3:
        rest = lambda i: (s := subject(w, low, i)) and i + s[0] == n - 1 and s  # the subject is the last thing that is said
        be = lambda s: "do" if s[1] != "is" else "does"
        if low[:2] == ["what", "age"] and low[2] in NOW_BE | {"was", "were"}:
            return 0, 2, ["how", "old"], "what-how"
        if low[0] == "what" and low[1] in ("is", "are", "was", "were") and low[2] == "like" and low[3] in THE:
            j = next((i for i in range(4, n) if low[i] in ("in", "at", "on", "today")), n - 1)
            return 2, j, [*w[3:j], "like"], "what-how"
        if low[:3] == ["how", "many", "costs"] or low[:3] == ["how", "many", "cost"]:
            return 1, 2, ["much"], "what-how"
        if low[1] in ("far", "long") and low[0] == "how" and low[2:4] == ["takes", "it"]:
            return 1, 4, ["long", "does", "it", "take"], "it-takes"
        k = next((i for i in range(4, min(6, n)) if low[i] in ASKED or base_of(low[i], 0) in ASKED), 0) if low[:3] == ["what", "kind", "of"] else 1 if low[0] in ("where", "what", "when") else 0
        if k and k + 1 < n and (b := base_of(low[k], 0) or low[k] in ASKED and low[k]) in ASKED and (s := rest(k + 1)) and not (low[0] == "what" and k == 1 and b in ("come", "go", "live", "work", "cost")):
            who = ["he" if x == "him" else x for x in w[k + 1:n - 1]]
            return k, n - 1, [be(s), *who, b], "sual-do"
        if low[:2] == ["who", "lives"] and low[-2] == "with" and n > 4:
            i = 3 if low[2] == "with" and n > 5 else 2
            if (s := subject(w, low, i)) and i + s[0] == n - 2:
                return 1, n - 2, [be(s), *w[i:n - 2], "live"], "sual-onsoz"
        if low[0] in ("is", "are", "was", "were") and (low[1] in READY or low[1].endswith("ing") and base_of(low[1], 3)) and low[2] in THE | {"my", "your"} and (s := subject(w, low, 2)):
            j = 2 + s[0]
            if j == n - 1 or low[j] in ("today", "now", "yesterday", "tonight", "last", "to", "at", "in", "on", "for"):
                return 1, j, [*w[2:j], w[1]], "sual-sirasi"
    if not q:
        s = subject(w, low, 0)
        i = s[0] if s else n
        if i + 3 < n and low[i + 1] in ("up", "off", "on", "out", "down") and low[i + 2] in ("always", "usually", "never") and (is_base(low[i]) or base_of(low[i], 0) or base_of(low[i], 1)):
            return i, i + 3, [low[i + 2], w[i], w[i + 1]], "zerf-yeri"
        if s and i + 1 < n - 2 and low[n - 2] in ("always", "usually") and low[i] not in {*NOW_BE, "was", "were", "have", "has", "had", "will", "can", "do", "does", "don't", "doesn't", "didn't", "not"} and (is_base(low[i]) or base_of(low[i], 0)) and not {",", "and", "but", "as", "than"} & set(low):
            return i, n - 1, [low[n - 2], *w[i:n - 2]], "zerf-yeri"


def another(w, low, q):  # an another cup, can I have other cup?
    for i, x in enumerate(low[:-1]):
        if x in ("a", "an") and low[i + 1] in ("another", "other"):
            return i, i + 2, ["another"], "some-any"
        if x == "other" and i and low[i - 1] in ("me", "have", "buy", "bought", "want", "need", "find", "found", "take", "like", "got", "get") and low[i + 1] in ONE_THING:
            return i, i + 1, ["another"], "some-any"


def childrens(w, low, q):  # my childrens school, two childrens; me and my brother live here
    for i, x in enumerate(low):
        if x == "childrens":
            nxt = low[i + 1] if i + 1 < len(low) else ""
            thing = nxt in ONE_THING | {"name", "names", "teacher", "toys", "clothes", "books", "shoes", "games", "mother", "father"} or nxt.endswith("s") and nxt not in ("is", "was", "has", "does", "always", "sometimes") and i and low[i - 1] not in ("two", "three", "four", "five", "many")
            return i, i + 1, ["children's" if thing else "children"], "yiyelik-s" if thing else "cem"
    if low[:2] == ["me", "and"] and not q and (s := subject(w, low, 2)) and 2 + s[0] < len(low) - 1 and low[2 + s[0]] not in {"and", ","}:
        return 0, 2 + s[0], [*w[2:2 + s[0]], "and", "I"], "evezlik"


SELF = {"i": "myself", "he": "himself", "she": "herself", "we": "ourselves", "they": "themselves", "it": "itself"}


def enjoyed(w, low, q):  # we enjoyed at the party; it's getting cold more and more; where did went you?
    n = len(low)
    if q and low[0] in ("where", "what", "when", "who", "why", "how") and low[1] == "did" and n > 4 and (b := base_of(low[2], 1)) and not is_base(low[2]) and low[2] not in THE and (s := subject(w, low, 3)):
        j = 3 + s[0]
        if j == n - 1 or low[j] in END | {"yesterday", "last", "home", "two", "three", "a", "this", "after", "before", "in", "on", "at", "to", "for", "with"}:
            return 2, j, [*["he" if x == "him" else x for x in w[3:j]], b], "sual-sirasi"
    for i in range(1, n - 1):
        if low[i] in ("enjoy", "enjoyed") and low[i + 1] in ("at", "in", "yesterday", ".", "!") and not (low[i + 1] in ("at", "in") and n - i < 4):
            s = subject(w, low, 0)
            if s and s[0] == i and not q:
                who = SELF.get(low[0]) if i == 1 else "themselves" if s[1] == "are" else None
                if who:
                    return i, i + 1, [w[i], who], "ozum"
            if q and low[0] == "did" and low[1:i] == ["you"]:
                return i, i + 1, [w[i], "yourself"], "ozum"
        if low[i:i + 3] == ["more", "and", "more"] and i > 1 and low[i - 2] in ("getting", "becoming", "got", "gets", "get") and low[i - 1] in LIKE_WARM:
            x = compare(low[i - 1], False)
            return i - 1, i + 3, [x, "and", x], "feel"


KIN = {"husband", "wife", "brother", "sister", "mother", "father", "son", "daughter", "parents", "friend", "friends", "children"}


def whose_it_is(w, low, q):  # the house of Murad is big, the husband of my sister is a nurse; my parent's car; why my brother wasn't at the party?
    n = len(low)
    if low[0] == "the" and low[2] == "of" and n > 6 and low[1] in (ONE_THING | KIN) - {"city", "country", "garden", "school", "office", "station", "town", "village", "hospital", "university"} and not q:
        is_ = NOW_BE | {"was", "were", "has", "lives", "works"}
        if is_name(w[3]) and low[3] not in ("god", "english") and low[4] in is_ and w[3][-3:] not in ("lon", "dia", "ria", "jan", "key", "don"):
            return 0, 4, [w[3] + "'s", low[1]], "yiyelik-s"
        if low[3] in ("my", "your", "his", "her", "our", "their") and low[4] in KIN - {"parents", "friends", "children"} and low[5] in is_:
            return 0, 5, [w[3], w[4] + "'s", low[1]], "yiyelik-s"
    for i in range(n - 2):
        if low[i] in ("my", "your", "his", "her", "our", "their") and low[i + 1] == "parent's" and low[i + 2].isalpha():
            return i + 1, i + 2, ["parents'"], "yiyelik-s"
    if q and low[0] == "why" and (s := subject(w, low, 1)) and 1 + s[0] < n - 1 and low[1 + s[0]] in ("wasn't", "weren't", "didn't", "don't", "doesn't", "can't", "hasn't", "haven't"):
        j = 1 + s[0]
        return 1, j + 1, [low[j], *w[1:j]], "sual-sirasi"


TELLS = {x for v in ("tell tells told", "give gives gave", "help helps helped", "ask asks asked", "show shows showed", "bring brings brought", "buy buys bought", "send sends sent", "make makes made") for x in v.split()}


def tells_us_always(w, low, q):  # she tells us always stories, all the day at home; its going to rain
    n = len(low)
    for i in range(1, n - 3):
        if low[i] in TELLS and low[i + 1] in ("me", "you", "him", "her", "us", "them") and low[i + 2] in ("always", "usually", "never") and low[i + 3].isalpha() and low[i + 3] not in ("and", "but", "when", "if", "because", "to"):
            s = subject(w, low, 0)
            if not q and s and s[0] == i:
                return i, i + 3, [w[i + 2], w[i], w[i + 1]], "zerf-yeri"
    for i in range(n - 1):
        if low[i] == "its" and (low[i + 1] in ("a", "an", "raining", "snowing", "not") or low[i + 1:i + 3] == ["going", "to"]):
            return i, i + 1, ["It's" if w[i][0] == "I" else "it's"], "apostrof"

def good_travel(w, low, q):  # have a good travel; he felt off his bike; they are at home always
    n = len(low)
    for i in range(1, n - 1):
        if low[i] == "travel" and low[i - 1] in ("good", "nice", "great", "safe", "long", "short", "bad") and low[i + 1] in (".", "!", "?", "to", "from", "and", ",", "last", "yesterday", "by"):
            return i, i + 1, ["trip"], "have-sey"
        if low[i] == "felt" and (low[i + 1] in ("off", "asleep") or low[i + 1] == "down" and ({"the", "stairs", "hurt", "broke", "cut"} & set(low[i + 2:i + 4])) or low[i + 1:i + 3] == ["out", "of"]):
            return i, i + 1, ["fell"], "kecmis-zaman"
        if not q and i < n - 3 and low[i] in NOW_BE | {"was", "were"} and low[i + 1:i + 4] in (["at", "home", "always"], ["at", "home", "often"], ["at", "work", "always"], ["at", "home", "never"]) and (s := subject(w, low, 0)) and s[0] == i:
            return i + 1, i + 4, [w[i + 3], w[i + 1], w[i + 2]], "zerf-yeri"

NUMBER = set("one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety".split())
MOVED = {"went", "go", "goes", "came", "come", "comes", "ran", "walked"}
DONE_TO = {"closed", "opened", "read", "shut", "locked", "ate", "drank", "cleaned", "washed"}


def three_months(w, low, q):  # the baby has three months; we went in the house back; he said me goodbye; she closed quietly the door
    n = len(low)
    for i in range(1, n - 2):
        end = low[i + 3] if i + 3 < n else "."
        if low[i] in ("has", "have") and not q and (low[i + 1] in NUMBER or low[i + 1].isdigit()) and low[i + 2] in ("years", "months") and end in (".", "!", ",", "and"):
            s = subject(w, low, 0) or (i, None) if low[0] in ("the", "my", "his", "her", "our", "their", "your") and i == 2 else subject(w, low, 0)
            if s and s[0] == i:
                return i, i + 3, [{"i": "am"}.get(low[0], "is" if low[i] == "has" else "are"), w[i + 1], w[i + 2], "old"], "be-hungry"
        if low[i] in MOVED and low[i + 1] in ("in", "into", "to") and low[i + 2] in ("the", "my", "his", "her", "our", "their") and i + 4 < n and low[i + 3].isalpha() and low[i + 4] == "back" and (i + 5 == n or low[i + 5] in (".", "!", "?", ",", "and")):
            return i + 1, i + 5, ["back", "into" if low[i + 1] == "in" else w[i + 1], w[i + 2], w[i + 3]], "down-away"
        if low[i] in ("said", "say", "says") and low[i + 1] in ("me", "him", "her", "us", "them") and low[i + 2] in ("goodbye", "hello", "hi", "sorry"):
            return i + 1, i + 3, [w[i + 2], "to", w[i + 1]], "say-tell"
        if low[i] in DONE_TO and low[i + 1] in ("quietly", "slowly", "quickly", "carefully") and low[i + 2] in ("the", "my", "his", "her", "our", "their") and i + 4 < n and low[i + 3].isalpha() and low[i + 4] in (".", "!", "and", ","):
            return i + 1, i + 4, [w[i + 2], w[i + 3], w[i + 1]], "sona"

LIKE_WARM = set("warm cold hot dark long short big small old fat thin late loud hungry busy easy cheap fast slow tall strong weak light wet dry cool".split())

def in_laws(w, low, q):  # two sister-in-laws → two sisters-in-law
    for i in range(len(low) - 4):
        if low[i] in ("sister", "brother", "mother", "father", "son", "daughter") and low[i + 1:i + 5] == ["-", "in", "-", "laws"]:
            return i, i + 5, [w[i] + "s", "-", "in", "-", "law"], "cem"


def in_pieces(w, low, q):  # the cat is washing it self; why you not are at home?; which do you want colour, red or blue?
    n = len(low)
    for i in range(1, n - 1):
        if low[i] in ("my", "your", "it", "him", "her", "them", "our") and low[i + 1] in ("self", "selfs", "selves"):
            many = low[i] in ("them", "our") or low[i] == "your" and low[i + 1] != "self"
            return i, i + 2, [low[i] + ("selves" if many else "self")], "ozum"
    if q and n > 4 and low[0] == "why" and low[1] in ("you", "we", "they", "he", "she", "it") and low[2] == "not" and low[3] in ("are", "is", "was", "were"):
        return 1, 4, [low[3] + "n't", w[1]], "sual-sirasi"
    if q and n > 5 and low[0] == "which" and low[1] in ("do", "does", "did") and low[2] in ("you", "we", "they", "he", "she") and low[3] in ("prefer", "want", "like", "need", "choose", "buy", "take") \
            and low[4] in WHICH and low[5] in (",", "?"):
        return 1, 5, [w[4], w[1], w[2], w[3]], "sual-sirasi"

WHICH = set("colour color size film book bag car bus train dress shirt coat jacket hat phone room house hotel country city language sport song drink cake subject season day number one picture photo game team ring table chair lamp".split())


WAVE1 = [slips, past_slips, done_slips, fourth, fifth, at_one, turned, another, childrens, enjoyed, whose_it_is, tells_us_always, good_travel, three_months, in_laws, in_pieces]
