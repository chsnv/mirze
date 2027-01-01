"""Rules for modules 2 and 3: the past, and have done. The same form as in grammar.py.

Only patterns that are nearly always a mistake; the rest is left to the model.
"""
import re

from .fix import forms
from .grammar import I_BE, NOW_BE, base_of, is_base, subject
from .tricky import END, JOBS
from .when import SAYS_PAST
from .words import ACTION, DAYS, MONTHS

SINCE = re.compile(r"\bsince (\d{4}|this morning|yesterday|last \w+|(\w+ )?o'clock|\w+ o'clock|(my|his|her|our|their) \w+(?= [.!?])|" + "|".join(DAYS | MONTHS) + r"|(i|he|she) was (a|little|young|born|\w+ years old)|childhood)\b")

UNIT = set("minute minutes hour hours day days week weeks month months year years".split())
COUNT = set("a an one two three four five six seven eight nine ten twenty few many".split())
WAS = {"am": "was", "is": "was", "are": "were"}
HAVE = {"am": "have", "are": "have", "is": "has"}
# Over in a moment
MOMENT = set("go break fall see meet hear ring find lose cut burn hurt drop hit steal knock arrive stop start crash happen".split())
# Goes on for a while
GOES_ON = set("prepare build wash fish fix carry walk cook ski sleep wait drive read watch play work climb run swim study clean lift repair travel talk shop dance eat ride jog paint".split())
OWNED = set("brother sister child children son daughter uncle aunt house car flat dog cat bike bicycle garden farm shop computer phone horse boat".split())
SAID = re.compile(r"\b(in the \w+th century|yesterday|ago|(?<!the )last (night|week|month|year|summer|winter|spring|autumn|weekend|\w+day)|in (19\d\d|20[012]\d))\b")


def is_past(x):
    return x in ("was", "were", "did", "didn't", "had", "wasn't", "weren't") or bool(base_of(x, 1)) and not is_base(x)


def about_past(low, but=-1):
    """Does something else in the sentence say that it is about the past?"""
    return bool(SAYS_PAST.search(" ".join(low)) or SAID.search(" ".join(low))) or any(is_past(x) for k, x in enumerate(low) if k != but and x not in ("left", "found", "felt"))


def clause(w, low, k):
    """(place of the verb, was / were) of the clause that begins at k, or None."""
    s = subject(w, low, k)
    return (k + s[0], WAS[s[1]]) if s and k + s[0] < len(low) else None


def order(w, low, q):
    n, t = len(low), " ".join(low)
    for i in range(n - 1):
        if low[i] in ("haven't", "hasn't") and low[i + 1] == "never":
            return i, i + 1, [low[i][:-3]], "no-not"
        if low[i] == "ago" and low[i + 1] in COUNT:
            k = next((k for k in (i + 2, i + 3) if k < n and low[k] in UNIT), 0)
            if k:
                return i, k + 1, w[i + 1:k + 1] + ["ago"], "since-for"
    if low[0] == "yet" and n > 4 and ("haven't" in low[:6] or "hasn't" in low[:6]) and "," not in low:
        end = n - 1 if low[-1] in END else n
        return 0, end, w[1:end] + ["yet"], "zerf-yeri"
    if re.search(r"\b(haven't|hasn't) yet .*\b(yet|already)\b", t):
        i = low.index("yet")
        return i, i + 1, [], "zerf-yeri"


def when_past(w, low, q):
    if q or "now" in low or "," not in low:
        return None
    c = low.index(",")
    if low[0] == "when" and any(is_past(x) for x in low[1:c]):
        s = clause(w, low, c + 1)
        if s and low[s[0]] in WAS and clause(w, low, 1):  # when I was a child, I am afraid of dogs
            return s[0], s[0] + 1, [s[1]], "kecmis-zaman"
        a = clause(w, low, 1)
        if a and s and low[a[0]] in ("was", "were") and base_of(low[a[0] + 1], 3) in ("ring", "break", "knock", "start", "stop", "finish", "enter") and is_past(low[s[0]]) and low[s[0]] not in ("was", "were", "had"):
            return a[0], a[0] + 2, [forms()["verbs"][base_of(low[a[0] + 1], 3)][1]], "kecmis-zaman"
        if low[c + 1:c + 3] in (["it", "rained"], ["it", "snowed"]) and {"up", "left", "arrived"} & set(low[:c]) and low[c + 3] in END:
            return c + 2, c + 3, ["was", low[c + 2][:-2] + "ing"], "indiki-davam"


def was_when(w, low, q):  # my brother is playing a game when I came home
    s = clause(w, low, 0)
    if q or not s or low[s[0]] not in WAS or s[0] + 1 >= len(low) or not base_of(low[s[0] + 1], 3) or "when" not in low[s[0]:]:
        return None
    b = clause(w, low, low.index("when") + 1)
    if b and is_past(low[b[0]]):
        return s[0], s[0] + 1, [s[1]], "kecmis-zaman"


def third(x):
    """went, did, ate → gone, done, eaten; None if x is no plain past form."""
    if x == "did":
        return "done"
    b = base_of(x, 1)
    part = forms()["verbs"][b][2] if b else x
    return part if part != x and x not in ("found", "felt", "left", "got", "had", "lit") and not x.endswith("ed") else None


def simple(x):
    """gone → go"""
    return "do" if x == "done" else "be" if x == "been" else "have" if x == "had" else x if x in ("put", "cut", "read", "come", "become", "run") else base_of(x, 2)


LITTLE = {"just", "already", "never", "ever"}
HAS = {"have", "has", "haven't", "hasn't"}


def have_done(w, low, q):
    """The sure cases of have + third form."""
    n = len(low)
    s = subject(w, low, 1) if low[0] in HAS | NOW_BE else None
    if s and 1 + s[0] + 1 < n:
        k, have = 1 + s[0], HAVE[s[1]]
        if low[0] in NOW_BE and low[k] == "ever" and simple(low[k + 1]):  # are you ever been to London?
            return 0, 1, [have], "perfect-forma"
        if low[0] in ("has", "have") and low[0] != have and (low[k] in LITTLE or simple(low[k])) and q:
            return 0, 1, [have], "have-has"
    if low[0] in ("have", "has") and low[1] == "ever" and (s := subject(w, low, 2)) and 2 + s[0] < n and simple(low[2 + s[0]]):  # have ever your friends lied
        return 1, 2 + s[0], w[2:2 + s[0]] + ["ever"], "zerf-yeri"
    if low[:2] == ["how", "long"] and low[2] in ("has", "have", "do", "does") and (s := subject(w, low, 3)) and 3 + s[0] < n:
        k, have = 3 + s[0], HAVE[s[1]]
        if low[2] in ("has", "have") and low[2] != have and (simple(low[k]) or low[k] == "been"):
            return 2, 3, [have], "have-has"
        if low[2] in ("do", "does") and low[k] == "know":
            return 2, k + 1, [have, *w[3:k], "known"], "perfect-forma"
    for i in range(n - 1):
        x, nxt = low[i], low[i + 1]
        if x in HAS and i and low[i - 1] not in ("to", "not"):
            if third(nxt) and base_of(nxt, 1) != "have":  # have did
                return i + 1, i + 2, [third(nxt)], "perfect-forma"
            if x in ("have", "has") and simple(nxt) and low[i + 2:i + 3] == ["just"] and low[i + 3:i + 4] in ([], ["."], ["!"]):  # they have arrived just
                return i + 1, i + 3, ["just", w[i + 1]], "zerf-yeri"
            if nxt in LITTLE and i + 2 < n and third(low[i + 2]):
                return i + 2, i + 3, [third(low[i + 2])], "perfect-forma"
            if low[i - 1] in LITTLE - {"ever"} and i > 1 and x in ("have", "has") and simple(nxt) and (low[i - 2] in I_BE or subject(w, low, 0) and subject(w, low, 0)[0] == i - 1):  # I never have liked it
                return i - 1, i + 1, [w[i], w[i - 1]], "zerf-yeri"


WHEN_ASKED = re.compile(r"^(when|what time)$")


def have_yesterday(w, low, q):
    """When have you arrived? He has written it in the twelfth century."""
    t = " ".join(low)
    if q:
        k = 1 if low[0] == "when" else 2 if low[:2] == ["what", "time"] else 0
        said = k or SAID.search(t) and "since" not in low
        s = subject(w, low, k + 1) if said and "about" not in low and low[k] in ("have", "has") else None
        j = k + 1 + s[0] if s else 0
        if s and j < len(low) and low[k + 1] != "i" and not any(is_past(x) or x == "happened" for x in low[j + 1:]) and low[j] != "been" and simple(low[j]) and simple(low[j]) != "have":
            return k, j + 1, ["did", *w[k + 1:j], simple(low[j])], "perfect-ve-vaxt"
        return None
    if not SAID.search(t) or "for last" in t or {"since", "and", "but", ",", "that", "which", "who", "what", "compared", "before", "about"} & set(low):
        return None
    s = clause(w, low, 0)
    if not s or s[0] + 1 >= len(low) or low[s[0]] not in ("have", "has"):
        return None
    k = s[0]
    if low[k + 1:k + 3] == ["been", "to"]:
        return k, k + 2, ["went"], "perfect-ve-vaxt"
    if low[k + 1] == "been" and not base_of(low[k + 2], 3):
        return k, k + 2, [s[1]], "perfect-ve-vaxt"
    b = simple(low[k + 1])
    if b and b not in ("be", "have"):
        return k, k + 2, ["did" if b == "do" else forms()["verbs"][b][1]], "perfect-ve-vaxt"


def when_moment(w, low, q):
    """We were having dinner when somebody was knocking → knocked. What was she do when… → doing."""
    if "when" not in low[2:]:
        return None
    k = low.index("when", 2)
    s = clause(w, low, k + 1)
    if s and s[0] + 1 < len(low) and low[s[0]] in ("was", "were") and base_of(low[s[0] + 1], 3) in (MOMENT | {"call", "phone", "enter", "open"}) - {"go"} \
            and any(low[i] in ("was", "were") for i in range(k)) and any(base_of(x, 3) or x == "having" for x in low[:k]):
        return s[0], s[0] + 2, [forms()["verbs"][base_of(low[s[0] + 1], 3)][1]], "kecmis-zaman"
    if q and low[0] in ("what", "where", "who", "why") and low[1] in ("was", "were") and (s := subject(w, low, 2)) and s[0] <= 2 and is_base(low[2 + s[0]]):
        return 2 + s[0], 3 + s[0], [forms()["verbs"][low[2 + s[0]]][3]], "indiki-davam"


STAYS = {"now", "today", "always", "usually", "often", "never", "still", "every", "can", "will"}


def so_then(w, low, q):  # he was tired, so he goes to bed early
    if q or "so" not in low[2:] or STAYS & set(low):
        return None
    i = low.index("so", 2)
    a, b = clause(w, low, 0), clause(w, low, i + 1)
    if a and b and low[i - 1] == "," and is_past(low[a[0]]) and low[a[0]] != "had":
        v = low[b[0]]
        base = v if is_base(v) else base_of(v, 0)
        if base in ACTION - {"put", "read", "think"}:
            return b[0], b[0] + 1, [forms()["verbs"][base][1]], "kecmis-zaman"


def today_but(w, low, q):
    """…, but today he stays at home → is staying. I can't talk now because I drive → am driving."""
    t = " ".join(low)
    k = next((i + 2 for i in range(1, len(low) - 3) if low[i:i + 2] == ["but", "today"]), 0)
    if not k and re.search(r"\b(can't|cannot) \w+( \w+| to \w+)? now because\b", t):
        k = low.index("because") + 1
    s = subject(w, low, k) if k and not q else None
    if s and k + s[0] < len(low):
        v = low[k + s[0]]
        base = v if is_base(v) else base_of(v, 0)
        if base in ACTION - {"think", "feel", "agree"}:
            return k + s[0], k + s[0] + 1, [s[1], forms()["verbs"][base][3]], "indiki-davam"


def small_slips(w, low, q):
    n = len(low)
    for i in range(1, n - 1):
        if low[i] in ("was", "were") and low[i + 1] in ("have", "had") and not (q and i < 3):
            return i, i + 2, ["had"], "kecmis-zaman"
        if low[i] == "been" and low[i + 1] == "in" and i + 2 < n and w[i + 2][:1].isupper() and low[i + 3:i + 4] == ["yet"]:
            return i + 1, i + 2, ["to"], "onsoz"
    if q and low[0] in ("why", "where", "what", "when", "how") and (s := subject(w, low, 1)) and 2 + s[0] < n:
        k = 1 + s[0]
        if low[k] in ("isn't", "aren't", "don't", "doesn't", "didn't") and (is_base(low[k + 1]) or low[k + 1] == "have"):  # why your brother isn't have a car
            do = "didn't" if low[k] == "didn't" else "doesn't" if s[1] == "is" else "don't"
            return 1, k + 1, [do, *w[1:k]], "sual-sirasi"
        if low[0] == "what" and low[k] == "did" and (low[k + 1] in END or SAID.match(" ".join(low[k + 1:]))):  # what you did yesterday
            return 1, k + 1, ["did", *w[1:k], "do"], "sual-do"
    if low[:2] == ["how", "long"] and low[2] in NOW_BE and (s := subject(w, low, 3)) and 3 + s[0] < n:
        k = 3 + s[0]
        if low[k] in ("married", "ill", "sick", "friends") or low[k] in ("a", "an") and low[k + 1] in JOBS | {"pilot", "nurse", "teacher", "doctor", "driver", "student"}:
            return 2, k, [HAVE[s[1]], *w[3:k], "been"], "perfect-forma"
    s = subject(w, low, 0)
    if s and s[0] + 1 < n and not q and low[s[0]] == "been" and not any(x.endswith("'s") for x in low[:s[0] + 1]):  # my parents been married
        return s[0], s[0], [HAVE[s[1]]], "perfect-forma"
    if s and s[0] + 1 < n and not q and low[s[0]] == "not" and low[s[0] + 1] in ("at", "in", "here", "ready", "happy", "hungry", "tired", "ill", "sick", "sure", "old", "young", "well", "very") and not about_past(low):
        return s[0], s[0], [s[1]], "be-lazim"
    if low[:2] == ["what", "did"] and low[2] in ("happen", "happened") and low[3:4] != ["not"]:
        return 1, 3, ["happened"], "who-sual"
    if low[0] == "did" and low[1] in I_BE and low[2] == "to" and is_base(low[3]):
        return 2, 3, [], "artiq-onsoz"
    s = subject(w, low, 0)
    if s and s[0] + 1 < n and low[s[0]] == "done" and low[s[0] + 1] in ("my", "his", "her", "our", "their", "the", "it", "a", "nothing"):
        return s[0], s[0] + 1, ["did"], "kecmis-zaman"
    if s and s[0] + 1 < n and low[s[0]] in ("isn't", "aren't") and base_of(low[s[0] + 1], 2) and low[-2 if low[-1] in END else -1] == "yet" and base_of(low[s[0] + 1], 2) in ("stop", "start", "arrive", "come", "leave", "eat", "begin", "call", "answer", "decide"):
        return s[0], s[0] + 1, [HAVE[s[1]] + "n't"], "perfect-forma"
    if s and s[0] + 1 < n and low[s[0]] in ("don't", "doesn't") and is_base(low[s[0] + 1]) and SINCE.search(" ".join(low)):  # I don't see him since March
        return s[0], s[0] + 2, [HAVE[s[1]] + "n't", forms()["verbs"][low[s[0] + 1]][2]], "perfect-forma"
    for i in range(1, n - 3):
        if low[i] == "since" and low[i + 1] in ("i", "he", "she") and low[i + 2] in ("am", "is") and low[i + 3] in ("a", "young", "little", "small") and {"have", "has", "'ve"} & set(low[:i]) and (low[i + 3] != "a" or low[i + 4] in ("child", "boy", "girl", "baby", "student")):
            return i + 2, i + 3, ["was"], "kecmis-zaman"
        if low[i] == "for" and low[i + 2] == "o'clock" and "been" in low[:i]:
            return i, i + 1, ["since"], "since-for"


def while_doing(w, low, q):
    if "while" not in low:
        return None
    k = low.index("while")
    s = clause(w, low, k + 1)
    end = next((j for j in range(k, len(low)) if low[j] == ","), len(low))
    main = low[:k] if k else low[end + 1:]
    if not s or s[0] + 1 >= len(low):
        return None
    v = low[s[0]]
    if v in WAS and base_of(low[s[0] + 1], 3) and any(is_past(x) for x in main):
        return s[0], s[0] + 1, [s[1]], "kecmis-zaman"
    if any(base_of(x, 1) in MOMENT or x in ("cut", "hurt", "hit") for x in main):
        if base_of(v, 1) in GOES_ON:
            return s[0], s[0] + 1, [s[1], forms()["verbs"][base_of(v, 1)][3]], "indiki-davam"
        if v == "had" and {"lunch", "dinner", "breakfast", "shower", "bath", "party"} & set(low[s[0] + 1:s[0] + 3]):
            return s[0], s[0] + 1, [s[1], "having"], "indiki-davam"
    if low[s[0]] in ("was", "were"):
        m = clause(w, low, 0 if k else end + 1)
        if m and low[m[0]] in ("was", "were") and base_of(low[m[0] + 1], 3) in MOMENT:
            return m[0], m[0] + 2, [forms()["verbs"][base_of(low[m[0] + 1], 3)][1]], "kecmis-zaman"


def was_having(w, low, q):
    s = clause(w, low, 1 if low[0] == "suddenly" else 0)
    if q or not s or low[s[0]] not in ("was", "were") or s[0] + 2 >= len(low):
        return None
    v = low[s[0] + 1]
    if v == "having" and low[s[0] + 2] in COUNT and OWNED & {x.removesuffix("s") for x in low[s[0] + 3:s[0] + 6]} and "party" not in low:
        return s[0], s[0] + 2, ["had"], "hal-felleri"
    if low[0] == "suddenly" and base_of(v, 3) and not {"when", "while"} & set(low):
        return s[0], s[0] + 2, [forms()["verbs"][base_of(v, 3)][1]], "kecmis-zaman"


JOIN = {".", "!", "back", "that", "who", "which", "because", "when", "if", "and", "but", "or", ",", "while", "what", "where", "how", "since", "after", "before", "until"}


def plain_past(w, low, q):  # we have a good time at the wedding last Saturday
    if q or not SAID.search(" ".join(low)) or JOIN & set(low[:-1]):
        return None
    s = clause(w, low, 1 if low[0] == "yesterday" else 2 if low[0] == "last" else 0)
    if not s or any(is_past(x) for x in low):
        return None
    v = low[s[0]]
    base = v if is_base(v) else base_of(v, 0)
    if v in ("have", "has") and low[s[0] + 1] in ("a", "an", "breakfast", "lunch", "dinner", "two", "three"):
        return s[0], s[0] + 1, ["had"], "kecmis-zaman"
    if v in WAS and not base_of(low[s[0] + 1], 3) and not {"than", "as", "today", "this", "still"} & set(low) and re.search(r"(yesterday( \w+)?|last \w+|ago|in \d{4})( [.!])?$", " ".join(low)) and not re.search(r"\b(the|of|from|below|above|like|\w+'s) (last|yesterday|in \d)|\bthe \w+ \w+ for\b", " ".join(low)):
        return s[0], s[0] + 1, [s[1]], "kecmis-zaman"
    if base in ACTION - {"think", "feel", "hold", "read", "put"}:
        return s[0], s[0] + 1, [forms()["verbs"][base][1]], "kecmis-zaman"


LONG_KNOWN = {"know", "own", "belong", "believe", "understand", "like", "hate"}


def been_knowing(w, low, q):  # I have been knowing her for ten years
    for i in range(1, len(low) - 2):
        if low[i] == "been" and (b := base_of(low[i + 1], 3)) in LONG_KNOWN and {"have", "has", "'ve"} & set(low[:i]):
            return i, i + 2, [forms()["verbs"][b][2]], "perfect-forma"


def since_when(w, low, q):
    """He works here since January → has worked. → (place, …) or None."""
    whole = subject(w, low, 0)
    for i in range(len(low) - 3, whole[0] - 1 if whole else 0, -1):  # …because we are friends since 2008: only that part
        if low[i] == "and" and low[i + 1] not in I_BE:
            continue
        if low[i] in ("because", "but", "and", "so") and "since" in low[i:]:
            r = since_when(w[i + 1:], low[i + 1:], q)
            return r and (r[0] + i + 1, r[1] + i + 1, *r[2:])
        if low[i] in ("because", "but", "and", "so") and "since" in low[:i]:
            return since_when(w[:i] + ["."], low[:i] + ["."], q)
    t = " ".join(low)
    m = SINCE.search(t)
    known = re.search(r"\bfor (a long time|ages|(\w+ )?(years|months))\b", t)
    if q or not (m or known) or {"have", "has", "had", "haven't", "hasn't", ","} & set(low[:-1]) - ({"have", "has"} if m else set()) or "'ve" in t or "'s been" in t or "and" in low or re.search(r"\w{3}est\b", t):
        return None
    s = subject(w, low, 0)
    if not s or s[0] + 1 >= len(low):
        return None
    k, have = s[0], HAVE[s[1]]
    v = low[k]
    if low[0] == "it" and v in ("is", "was") and not base_of(low[k + 1], 3):
        return None  # it is ten years since
    base = v if is_base(v) else base_of(v, 0) or base_of(v, 1)
    if {"have", "has"} & set(low[:k] + low[k + 1:-1]):
        return None
    if m and base and base not in ("start", "begin", "change", "say"):
        return k, k + 1, [have, forms()["verbs"][base][2]], "perfect-forma"
    if m and v in ("have", "has") and low[k + 1] in ("a", "an", "this", "the", "my", "our", "his", "her"):
        return k, k + 1, [have, "had"], "perfect-forma"
    if v in NOW_BE and base_of(low[k + 1], 3) in LONG_KNOWN:  # I am knowing him since 2015
        return k, k + 2, [have, forms()["verbs"][base_of(low[k + 1], 3)][2]], "perfect-forma"
    if v in NOW_BE and low[k + 1] != "going" and (m or low[k + 1] in ("married", "ill", "sick", "friends") or low[k + 1] in ("a", "an") and low[k + 2] in JOBS):
        return k, k + 1, [have, "been"], "perfect-forma"
    if known and is_base(v) | bool(base_of(v, 0)) and base in ("know", "own") and "for" in (low[k + 2], low[k + 3:k + 4][0] if low[k + 3:] else ""):
        return k, k + 1, [have, forms()["verbs"][base][2]], "perfect-forma"


PAST = [order, when_moment, so_then, today_but, small_slips, have_yesterday, have_done, was_when, when_past, while_doing, was_having, been_knowing, since_when, plain_past]
