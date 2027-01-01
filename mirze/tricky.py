"""Rules for the confusing cases: word order, look-alikes (its / it's), "who does live", "don't have got",
and what the sentence before says (Are you tired? No, I'm not. Where's Murad? He is sleeping).

A rule of one sentence has the same form as in grammar.py. FIRST run before the others there.
"""
import re

from .fix import forms
from .grammar import (ADJ, HELPERS, I_BE, LOOKS, MEALS, MINE, NOW_BE, OWNER, PERSON, SEEN, START, THIRD, WEATHER, WH, base_of, is_base,
                      is_name, plural_noun, subject)
from .when import SAYS_ALWAYS
from .words import ACTION, DAYS, OFTEN

END = {".", "?", "!", ","}
DO, HAVE = {"do", "does", "don't", "doesn't"}, {"have", "has", "haven't", "hasn't"}
JOBS = set("""teacher doctor nurse engineer driver student writer singer dentist lawyer farmer waiter waitress cook chef pilot policeman artist
actor actress musician journalist manager secretary mechanic builder painter baker programmer translator photographer footballer scientist""".split())


def s_form(b):
    return "has" if b == "have" else "does" if b == "do" else forms()["verbs"][b][0]


def verb_of(x):
    if x in PERSON or x in I_BE or x in OWNER:
        return None  # "we" is no verb
    return "have" if x in ("have", "has") else x if is_base(x) or x in ("like", "own", "open", "clean", "run") else "like" if x == "likes" else "run" if x == "runs" else base_of(x, 0)


def fits(b, be):
    """The verb as this subject wants it."""
    return s_form(b) if be == "is" else b


def lower(words, i0):
    """The first word of a sentence, now that it is no longer the first."""
    return [x if x == "I" or i0 + k or is_name(x) else x.lower() for k, x in enumerate(words)]


# --- look-alikes

TIGHT = {"a", "an", "the", "my", "your", "our", "not"}
AFTER_ADJ = END | {"again", "today", "now", "here", "outside", "and", "but", "to", "for", "in", "at", "because", "with", "about", "of", "this", "tonight"}


def is_state(low, j):
    """late again, very cold: words that come after "it's" and not after "its"."""
    j += low[j] in ("very", "too", "so", "really") and low[j + 1] in ADJ | LOOKS | WEATHER | {"kind"}
    return low[j] in ADJ | LOOKS | WEATHER | {"welcome", "ok", "crazy", "funny", "lucky", *(["kind"] if low[j - 1] in ("very", "too", "so", "really") else []), "early", "tired"} - TIGHT - {"well"} and low[j + 1] in AFTER_ADJ


def look_alike(w, low, q):
    for i, x in enumerate(low[:-1]):
        nxt, start = low[i + 1], not i or low[i - 1] in END | {"and", "but", "because", "so", "if", "when", "think", "know", "that"}
        going = base_of(nxt, 3) in ACTION and low[i + 2] in TIGHT | {"to", "in", "at", "for", "me", "it", "too"} if i + 2 < len(low) else False
        if x == "its" and start and (nxt in TIGHT - {"your"} | {"raining", "snowing", "your"} or is_state(low, i + 1) or nxt == "time"):
            return i, i + 1, ["it's"], "oxsar-soz"
        if x == "your" and start and (nxt in TIGHT - {"your"} or is_state(low, i + 1) or going):
            return i, i + 1, ["you're"], "oxsar-soz"
        if x == "his" and start and nxt in TIGHT:
            return i, i + 1, ["he's"], "oxsar-soz"
        if x in ("their", "they're", "theirs") and nxt in ("is", "are", "was", "were") and x != "theirs":
            if i > 2 and low[i - 1] in ("but", "and") and (OWNER | {"me", "us"}) & set(low[:i]) and low[i + 2] not in {"a", "an", "no", "some", "any", "many", "two", "lots", "the", "not"}:
                continue  # our garden is old, but their is new: theirs
            there = low[i + 2] in {"a", "an", "no", "some", "many", "any", "two", "three", "four", "five", "ten", "lots"} | ({"a"} if nxt == "is" else set())
            return i, i + 1, ["there" if there or nxt in ("is", "was") else "they"], "oxsar-soz"
        if x == "their" and start and (nxt in TIGHT or is_state(low, i + 1) or going):
            return i, i + 1, ["they're"], "oxsar-soz"
        if x in ("there", "they're") and nxt in MINE | PERSON | {"house", "parents", "friends", "children", "room", "names", "name", "flat", "shoes", "clothes", "teacher", "school"} \
                and (start and low[i + 2] in NOW_BE | {"was", "were", "has", "have"} or low[i - 1] in ("with", "in", "of", "like", "love", "to", "at", "from", "for")):
            return i, i + 1, ["their"], "oxsar-soz"
        if x == "whose" and not i and (nxt in ("this", "that") and not NOW_BE & set(low[2:5]) or nxt in TIGHT | {"he", "she", "it"} or base_of(nxt, 3) in ACTION and low[2] in TIGHT | {"in", "at", "on", "with", "there", "here", "next", "now", "to", "?"}):
            return 0, 1, ["who's"], "oxsar-soz"
        if x == "who's" and not i and nxt in MINE | {"shoes", "keys", "books", "pen"} | {"bag", "book", "coat", "hat"} and low[2] in NOW_BE | {"this", "that", "these", "those"}:
            return 0, 1, ["whose"], "oxsar-soz"
        if x == "were" and not i and nxt in NOW_BE | {"do", "does", "did"}:
            return 0, 1, ["where"], "oxsar-soz"
        if x == "to" and i and (low[i - 1] in NOW_BE or low[i - 1].endswith(("'s", "'m", "'re"))) and nxt in {"late", "big", "small", "expensive", "old", "young", "hot", "cold", "tired", "short", "long", "difficult", "much"} and low[i + 2] in AFTER_ADJ:
            return i, i + 1, ["too"], "oxsar-soz"
        if x.endswith("'s") and i and x[:-2] in ACTION | {"like", "want", "need", "know", "love"} and (low[i - 1] in THIRD or i > 1 and low[i - 2] in OWNER and not plural_noun(low[i - 1]) and x[:-2] in ("like", "want", "need", "know", "love", "live", "speak")):
            return i, i + 1, [s_form(x[:-2])], "oxsar-soz"  # she work's


# --- the place of words

def whole(w, low, k):
    """The subject at k takes everything up to the end of the sentence. → am / is / are"""
    s = subject(w, low, k) or ((len(low) - 1 - k, "are") if low[k] in ("people", "children") and len(low) - 2 == k else None)
    return s[1] if s and k + s[0] == len(low) - 1 else None


def often_first(w, low, q):  # Always is he late, never I eat breakfast
    if q or low[0] not in ("always", "never", "usually", "often"):
        return None
    if low[1] in NOW_BE and (s := subject(w, low, 2)) and low[0] != "never":
        n = 2 + s[0]
        return 0, n, [*lower(w[2:n], 1), low[1], low[0]], "zerf-yeri"
    s = subject(w, low, 1) if low[0] in ("always", "never") else None
    if s and 1 + s[0] < len(low) - 1:
        n = 1 + s[0]
        if low[n] in NOW_BE:
            return 0, n + 1, [*w[1:n], low[n], low[0]], "zerf-yeri"
        if verb_of(low[n]):
            return 0, n, [*w[1:n], low[0]], "zerf-yeri"


def often_before_subject(w, low, q):  # are always you busy?
    k = 1 if low[0] in WH else 0
    if q and low[k] in NOW_BE | {"do", "does"} and low[k + 1] in OFTEN and (s := subject(w, low, k + 2)) and k + 2 + s[0] < len(low) - 1:
        n = k + 2 + s[0]
        return k + 1, n, [*w[k + 2:n], low[k + 1]], "zerf-yeri"


def verb_before_subject(w, low, q):  # what does want your brother? what time does begins the lessons?
    if not q:
        return None
    for k in range(min(4, len(low) - 3)):
        if low[k] in ("do", "does") and (not k or low[0] in WH) and not {"did", "to", "can", "will", "should", "would"} & set(low[:k]) and not any(x in PERSON or x in I_BE for x in low[1:k]):
            b = verb_of(low[k + 1])
            be = whole(w, low, k + 2) if b and low[0] != "who" else None
            if be and low[k + 2] not in ("it", "you") and not (low[0] in ("what", "how") and b in ("happen", "do")):
                return k, len(low) - 1, ["does" if be == "is" else "do", *w[k + 2:-1], b], "sual-sirasi"
            return None


def do_after_subject(w, low, q):  # how often your sister does go to the gym?
    if not q or low[0] not in WH:
        return None
    for k in (1, 2):
        s = subject(w, low, k)
        if s and k + s[0] + 1 < len(low) and low[k + s[0]] in ("do", "does") and verb_of(low[k + s[0] + 1]) and (k == 1 or low[1] in ("often", "much", "long", "time", "many", "kind", "far")):
            n = k + s[0]
            return k, n + 1, ["does" if s[1] == "is" else "do", *w[k:n]], "sual-sirasi"


def is_raining(w, low, q):  # is raining outside?
    if q and low[0] in ("is", "was") and low[1] in WEATHER | {"far", "true"} - TIGHT - {"no", "very", "good", "nice", "bad", "too", "hard"} \
            and low[2] in {"?", "outside", "today", "in", "now", "to", "there", "here", "at", "from", "for", "that", "if"}:
        return 1, 1, ["it"], "it-lazim"


def where_from(w, low, q):  # where from are you?
    if q and low[:2] == ["where", "from"] and low[2] in NOW_BE | {"do", "does"}:
        return 1, len(low) - 1, [*w[2:-1], "from"], "sual-sirasi"


def object_first(w, low, q):  # I you love
    if not q and low[0] in I_BE and low[1] in {"me", "you", "him", "her", "us", "them", "it"} and low[1] != low[0] and verb_of(low[2]) in ACTION | {"love", "like", "know", "want", "need", "hate"} \
            and low[3] in END | {"every", "very", "now", "always", "and", "but", "with", "in", "at", "on", "a"}:
        return 1, 3, [w[2], w[1]], "soz-sirasi"


# --- have got

def have_got(w, low, q):
    n = len(low)
    for i in range(n - 2):
        if low[i] in ("don't", "doesn't") and (low[i + 1] in ("have", "has") and low[i + 2] == "got" or low[i + 1] == "got"):
            s = next((s for k in range(i) if (s := subject(w, low, k)) and k + s[0] == i), None)
            third = s[1] == "is" if s else low[i] == "doesn't"
            return i, i + 2 + (low[i + 1] != "got"), ["hasn't" if third else "haven't", "got"], "have-inkar"
        if low[i] in ("has", "have") and low[i + 1] == "not" and low[i + 2] in ("a", "an", "any") and low[i + 3] not in ("few", "little") and not q:
            return i, i + 2, ["doesn't" if low[i] == "has" else "don't", "have"], "have-inkar"
    k = 1 if low[0] in WH else 0
    s = subject(w, low, k + 1) if q else None
    if s:
        j = k + 1 + s[0]
        if low[k] in ("do", "does") and low[j] == "got":
            return k, k + 1, ["has" if s[1] == "is" else "have"], "sual-sirasi"
        if low[k] in ("have", "has") and low[-2] == "got" and j < n - 2:
            return j, n - 1, ["got", *w[j:-2]], "sual-sirasi"


# --- who, what, how many as the subject

def who_does(w, low, q):  # who does live here? how many people do live here?
    if not q:
        return None
    if low[0] in ("who", "what") and low[1] in ("do", "does") and (b := verb_of(low[2])) and (low[0] == "who" or b in ("happen", "cause", "make", "help")) and not (b == "have" and low[3] == "to"):
        return 1, 3, [s_form(b)], "who-sual"
    if low[0] == "which" and low[2] in ("do", "does") and (b := verb_of(low[3])) and low[4] in ("to", "at", "from", "in", "on"):
        return 2, 4, [b if plural_noun(low[1]) else s_form(b)], "who-sual"  # which bus do go to the airport?
    if low[:2] == ["how", "many"] and low[3] in ("do", "does") and (b := verb_of(low[4])) and not verb_of(low[5]) and plural_noun(low[2]):
        return 3, 5, [b], "who-sual"
    if low[:2] == ["whose", "is"] and low[2] in ("these", "those"):
        return 1, 2, ["are"], "be-uygunluq"


# --- several at once

def not_never(w, low, q):  # she don't never drinks, he is never at home not on Mondays
    for i in range(1, len(low) - 2):
        if low[i] in ("don't", "doesn't") and low[i + 1] == "never" and (b := verb_of(low[i + 2])):
            s = next((s for k in range(i) if (s := subject(w, low, k)) and k + s[0] == i), None)
            if s:
                return i, i + 3, ["never", fits(b, s[1])], "some-any"
        if low[i] == "not" and "never" in low[:i] and low[i + 1] in ("on", "in", "at") and low[i - 1] not in END | {"but", "and"} | NOW_BE:
            return i, i + 1, [], "some-any"


def is_always_makes(w, low, q):  # these boys is always makes noise
    for i in range(1, len(low) - 2):
        if low[i] in NOW_BE and low[i + 1] in OFTEN and base_of(low[i + 2], 0) and not q:
            s = next((s for k in range(i) if (s := subject(w, low, k)) and k + s[0] == i), None)
            if s:
                return i, i + 3, [low[i + 1], fits(base_of(low[i + 2], 0), s[1])], "artiq-be"


def amnt(w, low, q):
    for i, x in enumerate(low[:-1]):
        if x == "amn't":
            b = verb_of(low[i + 1])
            return (i, i + 2, ["don't", b], "be-do") if b else (i, i + 1, ["am", "not"], "i-am-not")


SPORTS = {"football", "tennis", "basketball", "volleyball", "chess", "hockey", "golf"}
RIDE = {"bus", "car", "train", "taxi", "plane", "metro", "bike", "bicycle", "tram"}


def small_words(w, low, q):  # on the Sundays, like the football, go with bus, maths are
    if low[0] in ("maths", "physics", "news", "mathematics") and low[1] in ("are", "aren't", "don't", "have"):
        return 1, 2, [{"are": "is", "aren't": "isn't", "don't": "doesn't", "have": "has"}[low[1]]], "be-uygunluq"
    for i in range(1, len(low) - 1):
        if low[i:i + 2] == ["by", "foot"] and low[i - 1] != "on":
            return i, i + 1, ["on"], "onsoz"
        if low[i:i + 3] == ["very", "well", "english"]:
            return i, i + 3, [w[i + 2], "very", "well"], "soz-sirasi"
    for i in range(1, len(low) - 2):
        if low[i:i + 2] == ["on", "the"] and low[i + 2].endswith("s") and low[i + 2][:-1] in DAYS:
            return i + 1, i + 2, [], "artiq-artikl"
        if low[i] == "the" and low[i + 1] in SPORTS and low[i + 2] in END | {"very", "every", "on", "with", "and", "but"} and verb_of(low[i - 1]) in ("like", "play", "love", "hate"):
            return i, i + 1, [], "artiq-artikl"
        if low[i] == "with" and low[i + 1] in RIDE and low[i + 2] in END | {"every", "to", "on", "in", "because", "and", "but", "today", "at"} and {verb_of(x) or x for x in low[:i]} & {"go", "come", "travel", "went", "get", "going", "coming", "travelling"}:
            return i, i + 1, ["by"], "onsoz"


FIRST = [look_alike, amnt, not_never, is_always_makes, often_first, often_before_subject, have_got, who_does, verb_before_subject, do_after_subject,
         is_raining, where_from, object_first, small_words]


# --- what the sentence before says

def sentences(words):
    """[(from, to)] of the sentences of a text."""
    out, a = [], 0
    for i, x in enumerate(words):
        if x in ".?!" or i == len(words) - 1:
            out.append((a, i + 1))
            a = i + 1
    return out


def short_answer(low, a, b, c, d):
    """Are you tired? No, I don't. → (from, to, new words, rule) for the answer c:d to the question a:b"""
    ask, say = low[a], [x for x in low[c:d] if x not in END]
    if low[b - 1] != "?" or len(say) < 2 or say[0] not in ("yes", "no"):
        return None
    who, _, short = say[1].partition("'")
    if who not in I_BE:
        return None
    be, tail = I_BE[who], ([{"m": "am", "re": "are", "s": "is"}.get(short, short)] if short else []) + say[2:]
    if ask in ("do", "does") and NOW_BE & set(low[a:b]):
        return None  # do you think that you are better? No, you aren't
    if ask in ("do", "does"):
        yes = "does" if be == "is" else "do"
    elif ask in NOW_BE:
        yes = be
    elif ask in ("have", "has") and "got" in low[a:b]:
        yes = "has" if be == "is" else "have"
    else:
        return None
    no = [yes, "not"]
    right = [[yes]] if say[0] == "yes" else [no, [yes + "n't"]]
    flat = " ".join(tail)
    wrong_verb = say[0] == "yes" and ask in ("do", "does") and flat in ("like", "likes", "want", "wants", "need", "needs", "love", "loves")
    if ask in ("do", "does") and say[0] == "yes" and len(tail) == 1 and (v := verb_of(tail[0])) and v in low[a + 1:b]:
        wrong_verb = True  # Does it go there? Yes, it goes.
    if tail in right and not (say[0] == "yes" and short) or not (wrong_verb or flat and set(tail) <= NOW_BE | DO | HAVE | {"got", "not", "isn't", "aren't", "amn't"}):
        return None
    if say[0] == "yes" and "not" in flat + "".join(x for x in tail if "n't" in x).replace("n't", "not"):
        return None  # "yes, I don't" may as well be a wrong "yes"
    if say[0] == "no" and flat in ("do", "does", "am", "is", "are", "have", "has"):
        return None
    at = low.index(say[1], c)
    end = d - (low[d - 1] in ".?!")
    who = "I" if who == "i" else who
    new = [who, yes] if say[0] == "yes" else [who + "'m", "not"] if yes == "am" else [who, yes + "n't"]
    return at, end, new, "qisa-cavab"


BUSY = re.compile(r"\b(turn .*(down|off)|be quiet|quiet|shh|don't make|can't talk|can't come|i'm busy|i am busy|not now|go away|leave me|wait)\b")


def goes_on(words, low, c, d, extra=(), sure=False):
    """The sentence c:d with its verb in -ing, when it is something that one sees going on."""
    s = subject(words, low, c)
    j = c + s[0] if s else d
    if not s or j >= d or not sure and SAYS_ALWAYS.search(" ".join(low[c:d])):
        return None
    no = low[j] in ("don't", "doesn't")
    v = low[j + no]
    homework = v in ("do", "does") and "homework" in low[j:d]
    b = "do" if homework else verb_of(v)
    if v in ("has", "have") and MEALS & set(low[j:j + 4]) and not no:
        return j, j + 1, [s[1], "having"], "zaman-indi"
    if not b or b not in SEEN | {"play", "do", "try"} | set(extra) and not (b == "look" and low[j + 1 + no] == "for"):
        return None
    ing = "doing" if b == "do" else forms()["verbs"][b][3]
    new = [s[1], ing] if not no else ["am", "not", ing] if s[1] == "am" else [s[1] + "n't", ing]
    return j, j + 1 + no, new, "zaman-indi"


def context(words):
    """→ (from, to, new words, rule) for the first thing that the neighbour sentence shows to be wrong, or None."""
    low = [x.lower() for x in words]
    parts = sentences(low)
    for (a, b), (c, d) in zip(parts, parts[1:]):
        one, two = " ".join(low[a:b]), " ".join(low[c:d])
        if d - c < 2:
            continue
        r = short_answer(low, a, b, c, d)
        if not r and re.match(r"(where's|where is|where are) ", one) and one.endswith("?"):
            r = goes_on(words, low, c, d) if low[c] in I_BE else None
        if not r and one.startswith("whose ") and (k := c + (low[c] in ("-", "–")) + (2 if low[c + (low[c] in ("-", "–")):][:2] == ["it", "is"] else 1 if "it's" in low[c:c + 2] else 9)) == d - 2 and words[k][:1].isupper() and words[k].isalpha():
            r = k, k + 1, [words[k] + "'s"], "yiyelik-s"
        if not r and low[b - 1] == "!" and b - a <= 5 and (s := subject(words, low, a)) and verb_of(low[a + s[0]]) in ("ring", "boil", "burn", "cry", "bark", "knock", "rain", "snow") and a + s[0] == b - 2:
            r = goes_on(words, low, a, b)
        if not r and re.match(r"(look at|listen to) ", one):
            r = goes_on(words, low, c, d, ("wear", "carry", "climb", "jump", "fly", "drive"), sure=not {"every", "always", "usually", "often", "never", "sometimes"} & set(low[c:d]))
        if not r and re.search(r"\b(call|ring|phone) you (back|later)\b", one) and low[c] in ("i", "we"):
            r = goes_on(words, low, c, d, ("work", "drive", "study", "eat"))
        if not r and re.search(r"\bcan't (talk|come|answer|speak)\b", one) and low[c] in ("i", "we") and d - c <= 3 and verb_of(low[c + 1]):
            r = goes_on(words, low, c, d, ("work", "drive", "study", "cook", "eat"))
        if not r and re.search(r"\bis a vegetarian\b", one) and low[c + 1:c + 4] in (["isn't", "eating", "meat"], ["isn't", "eating", "fish"]):
            r = c + 1, c + 3, ["doesn't", "eat"], "zaman-adet"
        if not r and low[c:c + 2] in (["he", "is"], ["she", "is"]) and re.search(r"\bis a teacher [.!]$", one) and low[c + 2] == "teaching" and d - c == 5:
            r = c + 1, c + 3, ["teaches"], "zaman-adet"
        if not r and (BUSY.search(one) or re.search(r"\bhelp me\b", one)):
            r = goes_on(words, low, c, d, ("work", "study", "talk", "speak"))
        if not r and re.search(r"\b(umbrella|coat|raincoat|jacket|hat)\b", one) and re.match(r"it (rains|snows)\b", two):
            r = goes_on(words, low, c, d)
        if not r and one in ("what are you doing ?", "what is he doing ?", "what is she doing ?") and re.match(r"(i'm|i am|he's|he is|she's|she is) an? (\w+)", two) and low[d - 2 if low[d - 1] in ".!" else d - 1] in JOBS:
            r = a + 1, b - 1, ["do" if low[a + 2] == "you" else "does", low[a + 2], "do"], "zaman-adet"
        if not r and low[c] in ("he", "she") and low[c + 1:c + 2] == ["is"] and re.search(rf"\b(an?) ({'|'.join(JOBS)}) [.!]$", one) and d - c == 5 and plural_noun(low[c + 3]) \
                and (v := base_of(low[c + 2], 3)) in {"write", "teach", "drive", "sell", "paint", "make", "fix", "build", "repair"}:
            r = c + 1, c + 3, [s_form(v)], "zaman-adet"
        if r:
            return r
    for i in range(3, len(low) - 2):  # he isn't reading now, he watches TV
        if low[i] == "," and low[i + 1] in ("he", "she", "they", "i", "we") and re.search(r"\b(now|at the moment)$", " ".join(low[:i])) and any(x.endswith("n't") or x == "not" for x in low[:i]) and "can't" not in low[:i]:
            end = next((k for k in range(i + 1, len(low)) if low[k] in {".", "!", "?"}), len(low))
            r = goes_on(words, low, i + 1, end)
            if r:
                return r
    for i in range(1, len(low) - 3):  # I usually drink coffee, but today I drink tea
        if low[i] == "but":
            j = i + 1
            m = re.match(r"(today|this week|this month|at the moment|now|tonight) ", " ".join(low[j:]))
            if not m or m[1] == "now" and not SAYS_ALWAYS.search(" ".join(low[:i])):
                continue  # "I used to walk, but now I take the bus" is right
            j += len(m[1].split())
            j += low[j] == ","
            end = next((k for k in range(j, len(low)) if low[k] in {".", "!", "?", "because", ","}), len(low))
            r = goes_on(words, low, j, end, ACTION - {"think", "see", "hear", "feel", "agree", "say", "forget", "stay", "need"} - ({"work", "live", "study", "teach", "play", "speak"} if m[1] == "now" else set()))
            if r and low[j] != "it" or r and "rain" in low[r[0]] + "snow":
                return r
    s = subject(words, low, 0)  # I look for my glasses
    for a, b in parts:
        if low[a:a + 3] in (["i", "look", "for"], ["we", "look", "for"]) and low[a + 3:a + 4] and low[a + 3] in OWNER | {"the", "a"} and not SAYS_ALWAYS.search(" ".join(low[a:b])):
            return a + 1, a + 2, [I_BE[low[a]], "looking"], "zaman-indi"
    return None
