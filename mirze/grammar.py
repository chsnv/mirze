"""The rules that never change, said in code: after "does" the verb has no -s, a question starts with "is".

These need no model. Each function looks at the words and gives back
(from, to, new words, rule of rules/az.yaml), or None when the sentence is fine for it.
A rule is written only where the pattern is nearly always a mistake; the rest is left to the model.
Every one is tried on right sentences by tests/rules_on_right.py.
"""
import re

from .fix import forms
from .when import SAYS_ALWAYS, SAYS_PAST
from .words import BE, OFTEN

I_BE = {"i": "am", "you": "are", "we": "are", "they": "are", "he": "is", "she": "is", "it": "is"}
THIRD = {"he", "she", "it"}
OWNER = {"my", "your", "his", "her", "our", "their", "its"}
START = OWNER | {"the", "this", "that", "these", "those"}
WH = {"where", "why", "when", "who", "what", "how"}
NOW_BE = {"am", "is", "are"}
# Work that one sees going on: with "now" it is the -ing form ("he lives here now" is right, so "live" is not here)
SEEN = set("sleep rain snow cook eat watch read write cry wait wash run come sing dance laugh shout smile talk clean bake drink swim".split())
KNOWING = set("know understand want need believe own prefer".split())  # "I'm loving it" is said, so not all of them
ADJ = set("""married hungry thirsty happy sad ready busy ill sick angry late afraid sure cold hot old young tall short
rich poor alone alive dead famous nervous bored hungry worried interested sleepy healthy strong lazy polite right wrong""".split())
WEATHER = set("""cold hot warm late early dark sunny windy cloudy rainy foggy raining snowing important easy difficult hard possible
impossible necessary interesting dangerous expensive cheap nice good bad very too not a an my""".split())
NO_VERB = set("""this his its us yes as is was has does news always sometimes perhaps besides less glasses clothes thanks
near your free like own down back open well people right
kids guys boys girls states sort need snuck broadcast spit proofread pat wet run chain busy fucking tom""".split())


def base_of(w, kind):
    """The verb of which w is the form `kind` (0 -s, 1 past, 3 -ing), else None."""
    if w in NO_VERB:
        return None
    f = forms()
    b = f["base"].get(w)
    return b if b and b != w and f["verbs"].get(b, [""] * 4)[kind] == w and b not in ("be", "have", "do") else None


_other = None


def is_base(w):
    """A verb with no ending, and not a form of another verb (found, came, lay)."""
    global _other
    if _other is None:
        _other = {x for v, f in forms()["verbs"].items() for x in f if x != v} | {"had", "did", "has", "does", "dared", "used", "ought"}
    return w in forms()["verbs"] and w not in _other and w not in NO_VERB and w not in OFTEN and w not in BE and w not in ("be", "have", "do")


def plural_noun(w):
    return w in ("people", "children", "men", "women", "parents") or w in _plurals()


_many = None


def _plurals():
    global _many
    _many = _many or set(forms()["plurals"].values())
    return _many


def phrase(low, i):
    """How many words of a simple subject start at i: you, my brother, this old car. 0 if it is none."""
    if i >= len(low):
        return 0
    if low[i] in I_BE:
        return 1
    if low[i] in START:
        for n in (2, 3):
            if i + n < len(low) and low[i + n] in NOW_BE | {"was", "were"} and all(w.isalpha() and w not in WH | {"who", "which"} for w in low[i:i + n]):
                return n
        return 1 if low[i] in ("this", "that", "these", "those") else 0
    return 0


# --- questions

def question_with_be(w, low, q):  # where my glasses are? your mother is at work?
    if not q or low[1] in ("if", "in", "come", "on", "about") or {",", ".", "!", ";", "right", "hell", "heck", "devil", "fuck"} & set(low):
        return None
    k = 0
    if low[0] in WH:
        k = 1
        if low[0] == "how" and len(low) > 3 and low[1] not in START | set(I_BE):
            k = 2  # how old, how much
        elif low[0] == "what" and len(low) > 4 and low[1] not in START | set(I_BE) and low[2] in START | set(I_BE):
            k = 2  # what colour your car is
    n = phrase(low, k)
    if not n or k + n >= len(low) or low[k + n] not in NOW_BE | {"was", "were"}:
        return None
    if set(low[k + n + 1:]) & (NOW_BE | {"what", "who", "how", "why", "where"}):
        return None  # two sentences in one
    new = [low[k + n]] + ([w[k].lower() if k == 0 and w[k] != "I" else w[k]] + w[k + 1:k + n])
    return k, k + n + 1, new, "sual-sirasi"


def question_without_do(w, low, q):  # where you live? why she cries?
    if not q or {",", ".", "!"} & set(low) or low[0] not in ("where", "why", "when", "how", "what"):
        return None
    k = 1
    if low[0] == "how":
        k = 2 if low[1] in ("often", "much", "many", "long", "far") else 1
    elif low[0] == "what":
        if low[1] != "time":
            return None
        k = 2
    if k + 3 < len(low) and low[k] in START and low[k] not in ("this", "that") and not set(low[k + 1:]) & HELPERS:
        many, v = plural_noun(low[k + 1]), low[k + 2]
        b = v if many and is_base(v) else base_of(v, 0) if not many else None
        if b and v not in _past_too(b) and (many or not is_base(v)):
            return k, k + 3, ["do" if many else "does", w[k], w[k + 1], b], "sual-do"
    if k + 1 >= len(low) or low[k] not in I_BE or set(low[k + 1:]) & HELPERS:
        return None
    third, v = low[k] in THIRD, low[k + 1]
    b = v if is_base(v) else base_of(v, 0)
    if not b or v in _past_too(b):
        return None
    return k, k + 2, ["does" if third else "do", w[k], b], "sual-do"


def _past_too(b):
    """Forms that are past as well (put, read): then nobody can tell do from did."""
    f = forms()["verbs"].get(b, ["", "", "", ""])
    return {f[1]} if f[1] == b else set()


def cost_mean(w, low, q):  # how much costs this phone? what means this word?
    if not q:
        return None
    for start, verbs in ((["how", "much"], ("cost", "costs")), (["what"], ("mean", "means"))):
        k = len(start)
        if low[:k] == start and len(low) > k + 2 and low[k] in verbs and (low[k + 1] in START | {"a", "an", "it"}):
            subject = w[k + 1:-1]
            if len(subject) > 4:
                return None
            many = plural_noun(low[len(low) - 2]) or low[k + 1] in ("these", "those")
            return k, len(w) - 1, ["do" if many else "does", *subject, verbs[0]], "sual-do"


# --- do and be

def after_do(w, low, q):  # she doesn't eats, does he works, what does this word means
    for i, x in enumerate(low):
        if x not in ("do", "does", "did", "don't", "doesn't", "didn't"):
            continue
        j = i + 1
        if j < len(low) and "n't" not in x:
            if not q or i and low[i - 1] not in WH | {"time", "often", "much", "many", "long", "and", "so"}:
                continue
            if low[j] in I_BE:
                j += 1
            elif low[j] in START and j + 2 < len(low) and low[j + 2] not in ("and", "of", "in", "that", "who") and q \
                    and x == "does" and not plural_noun(low[j + 1]):
                j += 2
            else:
                continue
        while j < len(low) and low[j] in OFTEN | {"really", "still"}:
            j += 1
        if j >= len(low) or i and low[i - 1] in ("what", "all") and not q:
            continue
        b = base_of(low[j], 0) or (base_of(low[j], 1) if x in ("did", "didn't") and low[j] not in ("bore", "ground", "wound", "lay", "used") else None)
        if low[j] in ("has", "had"):
            b = "have"
        if b and not is_base(low[j]) and not (q and "n't" in x and (not i or low[i - 1] in WH)):  # why don't dogs like cats?
            return j, j + 1, [b], "do-dan-sonra"


def do_with_ing(w, low, q):  # do you working? I don't watching. Does she married?
    for i, x in enumerate(low[:-1]):
        if x not in ("do", "does", "don't", "doesn't"):
            continue
        j = i + 1
        asked = "n't" not in x
        if asked:
            if low[j] not in I_BE or not q or i and low[i - 1] not in WH | {"time", "often"}:
                continue
            who, j = low[j], j + 1
        else:
            who = low[i - 1] if i else ""
            if who in I_BE and i > 1 and low[i - 2] == "and":
                who = "we"
        if j >= len(low):
            continue
        be = I_BE.get(who, "is" if x.startswith("does") else "are")
        b = base_of(low[j], 3)
        if b and (b in KNOWING or SAYS_ALWAYS.search(" ".join(low))):
            return j, j + 1, [b], "do-dan-sonra"
        if (b or low[j] in ADJ) and not is_base(low[j]) and (asked or who):
            if asked:
                return i, i + 1, [be], "be-do"
            return i, i + 1, ([be, "not"] if be == "am" else [be + "n't"]), "be-do"


def be_with_knowing(w, low, q):  # I am not understanding, are you wanting, she isn't know, I am not like tea
    for i, x in enumerate(low[:-2]):
        be = x.removesuffix("n't")
        if be not in NOW_BE:
            continue
        j, asked = i + 1, False
        if q and i <= 3 and low[j] in I_BE:
            asked, j = True, j + 1
        no = "n't" in x or low[j] == "not"
        if low[j] == "not":
            j += 1
        if j + 1 >= len(low) or not asked and (not i or low[i - 1] in ("there", "what", "that", "all", "and")):
            continue
        v = low[j]
        b = base_of(v, 3) or base_of(v, 0) or v
        if v == "like":
            nxt = w[j + 1]  # "are you like him?" is right, "are you like football?" is not
            if not (asked or no) or nxt.lower() not in THINGS:
                continue
        elif b not in KNOWING or v == "own" or v.endswith("ing") and not low[j + 1].isalpha() or low[j + 1] in ("and", "or", "but", "of"):
            continue
        if not asked and not (low[i - 1] in I_BE or i > 1 and low[i - 2] in START):
            continue  # "wisdom is knowing the way"
        third = be == "is"
        do = "does" if third else "do"
        if asked:
            return i, j + 1, [do, w[i + 1], b], "hal-felleri"
        if no:
            return i, j + 1, [do + "n't", b], "hal-felleri"
        s = forms()["verbs"][b][0] if third else b
        return i, j + 1, [s], "hal-felleri"


THINGS = set("""tea coffee milk water juice football tennis chess music fish meat cheese apples bananas chocolate pizza ice cats dogs
animals sport sports school english maths history cold hot winter summer spring autumn rain snow books films fruit vegetables
swimming reading cooking dancing travelling traveling shopping singing running coffee cola bread rice eggs sweets cakes""".split())


def be_have(w, low, q):  # I am have a problem
    for i in range(1, len(low) - 1):
        if low[i] in NOW_BE and low[i + 1] in ("have", "has") and low[i - 1] not in ("what", "all") and not q:
            return i, i + 2, ["has" if low[i] == "is" else "have"], "artiq-be"


MINE = set("sister sisters brother brothers son sons daughter daughters car cars house flat dog dogs cat cats bike bicycle phone computer garden".split())


def having(w, low, q):  # I am having two sisters
    for i in range(1, len(low) - 2):
        if low[i] in NOW_BE and low[i + 1] == "having" and low[i - 1] in I_BE and not q and MINE & set(low[i + 2:i + 5]):
            return i, i + 2, ["has" if low[i] == "is" else "have"], "hal-felleri"


def im_agree(w, low, q):  # I'm agree with you
    who, _, be = low[0].partition("'")
    if who in I_BE and be in ("m", "s", "re") and low[1] in KNOWING | {"agree", "like", "live", "go"} - {"own", "like"}:
        return 0, 2, [who, forms()["verbs"][low[1]][0] if who in THIRD else low[1]], "artiq-be"
    if low[0] in I_BE and low[1] == I_BE[low[0]] and low[2] == "agree":
        return 1, 3, ["agrees" if low[0] in THIRD else "agree"], "artiq-be"


def ing_without_be(w, low, q):  # they waiting for the bus
    if low[0] in I_BE and base_of(low[1], 3) and low[1] != "lying" and not is_base(low[1]) and not SAYS_PAST.search(" ".join(low)) and not set(low[2:]) & NOW_BE:
        return 1, 1, [I_BE[low[0]]], "be-lazim"


def no_with_verb(w, low, q):  # I no like, my phone no work
    n = 1 if low[0] in I_BE else 2 if low[0] in OWNER else 0
    if n and not q and low[n] == "no" and n + 2 <= len(low):
        v = low[n + 1]
        b = v if is_base(v) else base_of(v, 0)
        if b:
            third = low[0] in THIRD if n == 1 else not plural_noun(low[1])
            return n, n + 2, ["doesn't" if third else "don't", b], "do-uygunluq"


def havent_a(w, low, q):  # she hasn't a bicycle
    for i in range(1, len(low) - 2):
        if low[i] in ("haven't", "hasn't") and low[i + 1] in ("a", "an", "any") and not {"clue", "idea"} & set(low):
            return i, i + 1, ["don't" if low[i] == "haven't" else "doesn't", "have"], "have-inkar"


# --- not, it, always

def not_before_be(w, low, q):  # I not am tired, my father no is old
    n = phrase(low, 0) if low[0] in I_BE else 2 if low[0] in START and len(low) > 4 else 0
    if n and n + 2 < len(low) and low[n] in ("no", "not") and low[n + 1] in BE:
        return n, n + 2, [w[n + 1], "not"], "not-yeri"


def no_it(w, low, q):  # is cold today
    if not q and low[0] in ("is", "was") and len(low) > 1 and low[1] in WEATHER and not set(low[2:]) & {"is", "are"} and w[0][:1].isupper():
        return 0, 1, ["it", low[0]], "it-lazim"


def and_i_am(w, low, q):  # my sister and I am
    for a in (1, 2):
        if len(low) > a + 3 and low[a:a + 2] == ["and", "i"] and low[a + 2] in ("am", "is", "was") and (a == 2 and low[0] in OWNER or a == 1 and w[0].istitle() and not is_base(low[0])):
            return a + 2, a + 3, ["were" if low[a + 2] == "was" else "are"], "be-uygunluq"


def often_place(w, low, q):  # I go always to bed late
    if low[0] in I_BE and len(low) > 4 and low[2] in ("always", "usually", "never") and low[3].isalpha() \
            and low[1] not in ("promise", "promised", "swore", "swear", "left", "know", "hate", "love", "vowed", "decided") and not (low[2] == "never" and low[3] == "to"):
        v = low[1]
        if is_base(v) or base_of(v, 0) or base_of(v, 1) and v not in ("dared", "had"):
            return 1, 3, [low[2], w[1]], "zerf-yeri"


# --- who does it

def agree(w, low, q):  # he go, I gets, they is, my parents lives
    if q or len(low) < 3 or "-" in low[:4]:
        return None
    who, v = low[0], low[1]
    if who in I_BE:
        if v in NOW_BE and v != I_BE[who]:
            return 1, 2, [I_BE[who]], "be-uygunluq"
        if v in ("isn't", "aren't") and who != "i" and v != I_BE[who] + "n't":
            return 1, 2, [I_BE[who] + "n't"], "be-uygunluq"
        if who in THIRD and v == "have" or who not in THIRD and v in ("has", "haves"):
            return 1, 2, ["has" if who in THIRD else "have"], "have-has"
        if who in THIRD and is_base(v) and v not in _past_too(v):
            return 1, 2, [forms()["verbs"][v][0]], "he-she-it-s"
        b = base_of(v, 0)
        if who not in THIRD and b and not is_base(v):
            return 1, 2, [b], "s-artiq"
    elif who in START and plural_noun(v) and v not in ("fish", "sheep", "data", "series") and not is_base(low[2]):
        b = base_of(low[2], 0)
        if b and len(low) > 3 and low[3] in ("in", "at", "to", "a", "an", "the", "my", "their", "his", "her", "very", "every", "from", "with", "on"):
            return 2, 3, [b], "s-artiq"


# --- now or always

def seen_now(w, low, q):  # the baby sleeps now, look! the bus comes
    text = " ".join(low)
    if q or not re.search(r"\bnow\b|^(look|listen|quiet|be quiet) !", text) or SAYS_ALWAYS.search(text) or "now and then" in text or "better" in low:
        return None
    k = low.index("!") + 1 if "!" in low[:-1] else 0
    n = 1 if k < len(low) and low[k] in I_BE else 2 if k < len(low) and low[k] in START else 0
    if not n or k + n >= len(low):
        return None
    v = low[k + n]
    homework = v in ("do", "does") and "homework" in low
    b = "do" if homework else v if v in SEEN else base_of(v, 0)
    if b not in SEEN and not homework or v in _past_too(b):
        return None
    third = v != b or v == "does"
    be = I_BE[low[k]] if n == 1 else "is" if third else "are"
    return k + n, k + n + 1, [be, forms()["verbs"][b][3] if b != "do" else "doing"], "zaman-indi"


def asked_now(w, low, q):  # what do you do now? what is he do now?
    if not q or low[0] != "what" or "now" not in low or len(low) < 6:
        return None
    if low[2] in ("you", "he", "she", "they") and low[3] == "do" and low[1] in ("do", "does", "am", "is", "are") and low[4] == "now":
        return 1, 4, [I_BE[low[2]], w[2], "doing"], "zaman-indi"


HELPERS = NOW_BE | {"was", "were", "do", "does", "did", "can", "will", "would", "should", "could", "must", "has", "have", "had"}
GROWING = {"getting", "becoming", "growing", "changing", "increasing", "rising", "improving", "going", "dying", "learning"}


def every_day(w, low, q):  # he is working in a bank every day
    text = " ".join(low)
    if q or not re.search(r"\bevery (day|week|month|year|morning|evening|night)\b", text) or re.search(r"\b(this|these|now|until|more|lately|better|while|when)\b", text):
        return None
    if low[0] in I_BE and low[1] == I_BE[low[0]]:
        i = 1
    elif low[0] in OWNER and len(low) > 4 and low[2] in ("is", "are"):
        i = 2
    else:
        return None
    b = base_of(low[i + 1], 3)
    if low[i + 1] == "going" and low[i + 2] == "to" and (not is_base(low[i + 3]) or low[i + 3] == "work" and low[i + 4] in ("by", "every", "on", "with", "at", "in")):
        b = "go"
    elif low[i + 1] in GROWING:
        return None
    if b:
        return i, i + 2, [forms()["verbs"][b][0] if low[i] == "is" else b], "zaman-adet"


RULES = [question_with_be, question_without_do, cost_mean, after_do, do_with_ing, be_with_knowing, be_have, having, im_agree, ing_without_be, no_with_verb, havent_a, not_before_be,
         no_it, and_i_am, often_place, agree, seen_now, asked_now, every_day]


def one(words, rules=None):
    """The first rule that has something to say, or None."""
    if len(words) < 2:
        return None
    low = [x.lower() for x in words]
    if words[-1] not in ".?!":
        words, low = words + ["."], low + ["."]  # learners forget the full stop
    for f in rules or RULES:
        try:
            r = f(words, low, words[-1] == "?")
        except IndexError:  # the sentence is shorter than the pattern
            r = None
        if r and [x.lower() for x in r[2]] != low[r[0]:r[1]]:
            return f, r
    return None


def grammar(words):
    """→ (words, notes) with the unchanging rules put right."""
    notes = []
    for _ in range(4):
        found = one(words)
        if not found:
            break
        a, b, new, rule = found[1]
        old = words[a:b]
        big = a == 0 and words[0][:1].isupper()
        new = ["I" if x == "i" else x for x in new]
        if big:
            new = [new[0][:1].upper() + new[0][1:]] + new[1:]
        words = words[:a] + new + words[b:]
        notes.append((a, " ".join(old), " ".join(new), rule))
    return words, notes
