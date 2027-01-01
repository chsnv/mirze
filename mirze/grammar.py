"""The rules that never change, said in code: after "does" the verb has no -s, a question starts with "is".

These need no model. Each function looks at the words and gives back
(from, to, new words, rule of rules/az.yaml), or None when the sentence is fine for it.
A rule is written only where the pattern is nearly always a mistake; the rest is left to the model.
Every one is tried on right sentences by tests/rules_on_right.py.
"""
import json
import re

from .tables import table
from .fix import forms, plural
from .when import ALWAYS, SAYS_ALWAYS, SAYS_PAST, time_of
from .words import ACTION, BE, OFTEN

I_BE = {"i": "am", "you": "are", "we": "are", "they": "are", "he": "is", "she": "is", "it": "is"}
THIRD = {"he", "she", "it"}
OWNER = {"my", "your", "his", "her", "our", "their", "its"}
START = OWNER | {"the", "this", "that", "these", "those"}
WH = {"where", "why", "when", "who", "what", "how"}
NOW_BE = {"am", "is", "are"}
# Work that one sees going on: with "now" it is the -ing form ("he lives here now" is right, so "live" is not here)
SEEN = set("listen boil ring bark knock paint repair iron prepare fix burn shine sleep rain snow cook eat watch read write cry wait wash run come sing dance laugh shout smile talk clean bake drink swim".split())
KNOWING = set("remember belong contain recognize recognise mean know understand want need believe own prefer love hate like".split())  # "I'm loving it" is said, so not all of them
ADJ = set("""tired scared excited pleased surprised married hungry thirsty happy sad ready busy ill sick angry late afraid sure cold hot old young tall short
rich poor alone alive dead famous nervous bored hungry worried interested sleepy healthy strong lazy polite right wrong correct black white brown grey blue yellow green""".split())
USUAL = ACTION | KNOWING | set("like love cost fit grow sound taste smell seem hurt matter happen depend own hope miss care last end need spend pass".split())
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


NOT_MANY = set("sometimes species diabetes mumps measles rhinoceros netherlands news maths physics bus gas boss class glass dress address business series its this his is was has yes us always perhaps tennis".split())


def plural_noun(w):
    return w in ("people", "children", "parents", "police") or w.endswith("men") or w in _plurals() or \
        w.isalpha() and w.endswith("s") and not w.endswith(("ss", "us", "is", "ics")) and len(w) > 3 and w not in NOT_MANY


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


def is_noun(x):
    """Good enough after "which" and "what": not a verb, not a small word."""
    f = forms()
    return x.isalpha() and x not in HELPERS | {"if", "about", "of", "else", "on", "in", "kind", "not", "so", "ever"} and x not in I_BE and x not in START \
        and not (x in f["base"] and x not in ("book", "books", "sport", "sports", "films", "colour", "color", "drink", "drinks")) or x in ("book", "film", "colour", "sport")


ONE = {"somebody", "someone", "everybody", "everyone", "nobody", "anybody", "anyone", "something", "everything", "nothing"}
KIND = set("favourite favorite old new little big young younger older elder best small good first other red black white blue green english".split())
PERSON = set("""sister brother father mother friend son daughter uncle aunt cousin teacher doctor neighbour neighbor wife husband boss boy girl
man woman baby child student grandfather grandmother grandson dad mum mom colleague dog cat manager driver""".split())
_small = None


def _small_words():
    global _small
    _small = _small or set(table("small.json"))
    return _small


def is_name(word):
    return word.isalpha() and word[:1].isupper() and len(word) > 2 and not word.endswith("s") and word.lower() not in _small_words()


def subject(w, low, k):
    """(how many words, am / is / are) of the subject that starts at k, or None."""
    if k >= len(low):
        return None
    x = low[k]
    n, be = 0, ""
    if x in I_BE:
        n, be = 1, I_BE[x]
    elif x in ONE:
        n, be = 1, "is"
    elif x in START and k + 1 < len(low):
        n = 3 if (low[k + 1] in KIND or low[k + 1].endswith(("'s", "s'"))) and k + 2 < len(low) and low[k + 2].isalpha() and low[k + 2] not in HELPERS else 2
        noun = low[k + n - 1]
        if not noun.isalpha() or noun in HELPERS | WH or noun in I_BE or noun in OFTEN | {"and", "or", "of", "not", "no", "very", "to", "keep", "all", "in", "on", "at", "for", "with"} \
                or noun not in PERSON and is_base(noun) and (x in ("this", "that") and noun in ACTION | {"feel", "sound", "taste", "smell", "seem", "mean", "make", "want"} or n == 3):
            return None
        be = "are" if x in ("these", "those") or plural_noun(noun) else "is"
    elif is_name(w[k]):
        n, be = 1, "is"
    elif k == 0 and plural_noun(x) and x in _small_words() and not base_of(x, 0) and x not in HELPERS:
        n, be = 1, "are"
    if n and k + n + 1 < len(low) and low[k + n] == "and" and x != "it":
        more = (1, "is") if low[k + n + 1] in PERSON else subject(w, low, k + n + 1)  # my uncle and aunt
        if more:
            return n + 1 + more[0], "are"
    return (n, be) if n else None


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
    if low[0] in ("which", "what") and is_noun(low[1]) and subject(w, low, 2):
        k = 2  # which book you are reading
    n = phrase(low, k)
    if not n and (s := subject(w, low, k)) and (k or low[0] in ONE or is_name(w[0])):
        n = s[0]  # why everybody is, what Aysel is
    if k == 2 and low[1] in HELPERS or n > 1 and set(low[k:k + n]) & set(I_BE):
        return None
    if not n or k + n >= len(low) or low[k + n] not in NOW_BE | {"was", "were"} or "of" in low[:3] or not k and k + n + 1 >= len(low) - 1:
        return None
    if set(low[k + n + 1:]) & (NOW_BE | {"what", "who", "how", "why", "where"}):
        return None  # two sentences in one
    new = [low[k + n]] + ([w[k].lower() if k == 0 and w[k] != "I" and not is_name(w[0]) else w[k]] + w[k + 1:k + n])
    return k, k + n + 1, new, "sual-sirasi"


def negative_question(w, low, q):  # why your son doesn't go to school?
    if q and low[0] in ("why", "where", "who", "what") and (s := subject(w, low, 1)):
        n = 1 + s[0]
        if low[n] in ("don't", "doesn't", "isn't", "aren't", "can't", "won't", "didn't") and "," not in low and not set(low[n + 1:]) & HELPERS:
            return 1, n + 1, [low[n], *w[1:n]], "sual-sirasi"


def question_without_do(w, low, q):  # where you live? why your son cries? your brother likes football?
    kind = low[:3] in (["what", "kind", "of"], ["what", "sort", "of"])
    if not q or not kind and "of" in low or {",", ".", "!", ";", "hell", "heck", "fuck", "devil"} & set(low) or "?" in low[:-1]:
        return None
    k = 0
    if low[0] in ("where", "why", "when", "how", "what", "who"):
        k = 1
        if low[0] == "how" and low[1] in ("often", "much", "many", "long", "far"):
            k = 2
            if low[1] in ("much", "many") and not subject(w, low, 2):
                k = 3  # how many languages you speak
        elif low[0] == "what" and low[1] in ("time", "kind", "colour", "color", "languages", "language", "sport", "music", "food"):
            k = 2
    if low[0] in ("which", "what") and k < 2 and not subject(w, low, 1) and is_noun(low[1]):
        k = 2  # which sport you like
    if kind:
        k = 4  # what kind of car Farid has
    s = subject(w, low, k)
    if not s:
        return None
    n, be = s
    v = low[k + n]
    if k and (v in ("do", "does") and not is_base(low[k + n + 1]) and low[k + n + 1] not in ("not", "have") or v in ("has", "have") and (k + n + 1 == len(low) - 1 or low[0] == "what" and low[k + n + 1] in ("in", "on", "for"))) \
            and not set(low[:k + n] + low[k + n + 1:]) & HELPERS:
        return k, k + n + 1, ["does" if be == "is" else "do", *w[k:k + n], "do" if v in ("do", "does") else "have"], "sual-do"  # what you do in the evening?
    if set(low) & HELPERS:
        return None
    b = v if is_base(v) else base_of(v, 0)
    if not b or v in _past_too(b) or k == 0 and b not in USUAL or k + n + 1 == len(low) - 1 and k == 0 and v == "know":
        return None
    if n > 1 and v != b and be == "are" or k == 0 and low[1] in ("know", "see", "mean", "say", "think"):
        return None  # "you know what?"
    first = w[k].lower() if k == 0 and not is_name(w[k]) and w[k] != "I" else w[k]
    return k, k + n + 1, ["does" if be == "is" else "do", first, *w[k + 1:k + n], b], "sual-do"


def _past_too(b):
    """Forms that are past as well (put, read): then nobody can tell do from did."""
    f = forms()["verbs"].get(b, ["", "", "", ""])
    return {f[1]} if f[1] == b else set()


def cost_mean(w, low, q):  # how much costs this phone? what means this word?
    if not q:
        return None
    if low[:3] == ["what", "time", "is"] and low[3] in ("now", "?"):
        return 2, 3, ["is", "it"], "it-lazim"
    if low[:2] == ["what", "time"] and base_of(low[2], 0) in ("start", "open", "close", "finish", "begin", "leave", "arrive", "come") and (s := subject(w, low, 3)) and 3 + s[0] == len(low) - 1:
        return 2, len(w) - 1, ["do" if s[1] == "are" else "does", *w[3:-1], base_of(low[2], 0)], "sual-do"
    if low[:3] in (["how", "long", "takes"], ["how", "long", "take"]) and (s := subject(w, low, 3)) and 3 + s[0] == len(low) - 1:
        return 2, len(w) - 1, ["do" if s[1] == "are" else "does", *w[3:-1], "take"], "sual-do"
    for start, verbs in ((["how", "much"], ("cost", "costs")), (["how", "much"], ("weigh", "weighs")), (["how", "long"], ("last", "lasts")), (["what"], ("mean", "means"))):
        k = len(start)
        if low[:k] == start and len(low) > k + 2 and low[k] in verbs and low[k + 1] in START | {"a", "an", "it"}:
            thing = w[k + 1:-1]
            if len(thing) > 4:
                return None
            many = plural_noun(low[len(low) - 2]) or low[k + 1] in ("these", "those")
            return k, len(w) - 1, ["do" if many else "does", *thing, verbs[0]], "sual-do"


# --- do and be

def dont_ing(w, low, q):  # don't worrying about it
    if low[0] == "don't" and low[1].endswith("ing") and (b := forms()["base"].get(low[1])) and b != low[1]:
        return 1, 2, [b], "emr"


def after_do(w, low, q):  # she doesn't eats, does he works, what does this word means
    for i, x in enumerate(low):
        if x not in ("do", "does", "did", "don't", "doesn't", "didn't"):
            continue
        j = i + 1
        if j < len(low) and "n't" not in x:
            if not q or i and low[i - 1] not in WH | {"time", "often", "much", "many", "long", "and", "so"} and low[0] not in WH | {"which"}:
                continue
            if low[j] in I_BE:
                j += 1
            elif (s := subject(w, low, j)) and (x == "does" and s[1] == "is" or low[j + s[0]] in ("has", "does")) and low[j + s[0]] not in ("and", "of", "in", "that", "who"):
                j += s[0]
            else:
                continue
        while j < len(low) and low[j] in OFTEN | {"really", "still"}:
            j += 1
        if j >= len(low) or i and low[i - 1] in ("what", "all") and not q:
            continue
        b = base_of(low[j], 0) or (base_of(low[j], 1) if x in ("did", "didn't") and low[j] not in ("bore", "ground", "wound", "lay", "used") else None)
        if low[j] in ("has", "had"):
            b = "have"
        elif low[j] == "does" and j > i + 1:
            b = "do"
        if b and not is_base(low[j]) and not (q and "n't" in x and (not i or low[i - 1] in WH)):  # why don't dogs like cats?
            return j, j + 1, [b], "do-dan-sonra"


def do_with_ing(w, low, q):  # do you working? I don't watching. Does your sister ill?
    for i, x in enumerate(low[:-1]):
        if x not in ("do", "does", "don't", "doesn't"):
            continue
        asked = "n't" not in x
        if asked:
            s = subject(w, low, i + 1) if q and (not i or low[i - 1] in WH | {"time", "often"}) else None
            if not s:
                continue
            be, j = s[1], i + 1 + s[0]
        else:
            s = next((s for k in range(i) if (s := subject(w, low, k)) and k + s[0] == i), None)
            be, j = s[1] if s else "is" if x == "doesn't" else "are", i + 1
        if j >= len(low):
            continue
        b = base_of(low[j], 3)
        if b and (b in KNOWING or SAYS_ALWAYS.search(" ".join(low))):
            return j, j + 1, [b], "do-dan-sonra"
        if (b or low[j] in ADJ) and not is_base(low[j]) and (asked or s):
            return i, i + 1, [be] if asked else [be, "not"] if be == "am" else [be + "n't"], "be-do"


def be_with_knowing(w, low, q):  # I am not understanding, are you wanting, she isn't know, I am not like tea
    for i, x in enumerate(low[:-2]):
        be = x.removesuffix("n't")
        if be not in NOW_BE:
            continue
        j, asked = i + 1, False
        if q and i <= 3 and (s := subject(w, low, j)) and j + s[0] + 1 < len(low):
            asked, j = True, j + s[0]
        no = "n't" in x or low[j] == "not"
        if low[j] == "not":
            j += 1
        if j + 1 >= len(low) or not asked and (not i or low[i - 1] in ("there", "what", "that", "all", "and")):
            continue
        v = low[j]
        b = base_of(v, 3) or base_of(v, 0) or v
        if v in ("loving", "hating", "liking") and low[j + 1] in ("it", "every", "this", "that", "."):
            continue
        if v == "like":
            nxt = w[j + 1]  # "are you like him?" is right, "are you like football?" is not
            if not (asked or no) or nxt.lower() not in THINGS:
                continue
        elif b not in KNOWING or v in ("own", "love", "hate", "mean") or v.endswith("ing") and not low[j + 1].isalpha() or low[j + 1] in ("and", "or", "but", "of"):
            continue
        if not asked and not (low[i - 1] in I_BE or i > 1 and low[i - 2] in START or no and is_name(w[i - 1])):
            continue  # "wisdom is knowing the way"
        third = be == "is"
        do = "does" if third else "do"
        if asked:
            who = [x if i or x == "I" or is_name(x) else x.lower() for x in w[i + 1:j]]
            return i, j + 1, [do + ("n't" if "n't" in x else ""), *who, b], "hal-felleri"
        if no:
            return i, j + 1, [do + "n't", b], "hal-felleri"
        s = forms()["verbs"][b][0] if third else b
        return i, j + 1, [s], "hal-felleri"


THINGS = set("""tea coffee milk water juice football tennis chess music fish meat cheese apples bananas chocolate pizza ice cats dogs
animals sport sports school english maths history cold hot winter summer spring autumn rain snow books films fruit vegetables
swimming reading cooking dancing travelling traveling shopping singing running coffee cola bread rice eggs sweets cakes""".split())


MEALS = {"breakfast", "lunch", "dinner", "supper", "party", "fun", "shower", "bath", "rest", "break"}


def be_have(w, low, q):  # I am have a problem, is he have a job?
    who, _, be = low[0].partition("'")
    if who in I_BE and be in ("m", "s", "re") and low[1] == "have":
        return (1, 2, ["having"], "zaman-indi") if MEALS & set(low) else (0, 2, [who, "has" if who in THIRD else "have"], "artiq-be")
    if q and low[0] in NOW_BE and (s := subject(w, low, 1)) and low[1 + s[0]] == "have" and not MEALS & set(low):
        return 0, 1, ["does" if s[1] == "is" else "do"], "be-do"
    if not q and MEALS & set(low) and time_of(" ".join(low)) != ALWAYS:
        for i in range(1, len(low) - 1):
            if low[i] in NOW_BE and low[i + 1] in ("have", "has") and low[i - 1] not in ("do", "does", "what", "all"):
                return i + 1, i + 2, ["having"], "zaman-indi"
    for i in range(1, len(low) - 1):
        if low[i] in NOW_BE and low[i + 1] in ("have", "has") and low[i - 1] not in ("what", "all", "do", "does") and not q:
            return i, i + 2, ["has" if low[i] == "is" else "have"], "artiq-be"


MINE = set("eyes hair nose ears face legs arms hands head beard moustache family job problem sister sisters brother brothers son sons daughter daughters car cars house flat dog dogs cat cats bike bicycle phone computer garden".split())


def having(w, low, q):  # I am having two sisters
    for i in range(1, len(low) - 2):
        if low[i] in NOW_BE and low[i + 1] == "having" and any((s := subject(w, low, k)) and k + s[0] == i for k in range(i)) and not q and not {"problem", "problems", "cut", "done"} & set(low) and MINE & set(low[i + 2:i + 5]):
            return i, i + 2, ["has" if low[i] == "is" else "have"], "hal-felleri"


def im_agree(w, low, q):  # I'm agree with you
    who, _, be = low[0].partition("'")
    if who in I_BE and be in ("m", "s", "re") and low[1] in (KNOWING | {"agree", "live", "go"}) - {"own", "like", "love", "hate"}:
        return 0, 2, [who, forms()["verbs"][low[1]][0] if who in THIRD else low[1]], "artiq-be"
    if low[0] in I_BE and low[1] == I_BE[low[0]] and low[2] == "agree":
        return 1, 3, ["agrees" if low[0] in THIRD else "agree"], "artiq-be"


def ing_without_be(w, low, q):  # they waiting for the bus, somebody knocking at the door
    s = subject(w, low, 0)
    if not s or q or low[0] not in I_BE and any(base_of(x, 1) or base_of(x, 0) for x in low[s[0] + 1:]) or low[0] in ("the", "this", "that", "these", "those") and low[s[0] - 1] not in PERSON:
        return None
    n, v = s[0], low[s[0]]
    if base_of(v, 3) and (base_of(v, 3) in ACTION or low[0] in I_BE) and v != "lying" and not is_base(v) and not SAYS_PAST.search(" ".join(low)) and not ({"when", "while"} & set(low) and about_past(low)) \
            and not set(low[n + 1:]) & (HELPERS | {"had"}):
        return n, n, [s[1]], "be-lazim"


def no_with_verb(w, low, q):  # I no like, my phone no work
    s = subject(w, low, 0)
    n = s[0] if s and low[0] not in ONE | {"the", "this", "that", "these", "those"} else 0
    if n and not q and low[n] in ("no", "not") and n + 2 <= len(low):
        v = low[n + 1]
        b = v if is_base(v) else "like" if v in ("like", "likes") and low[n] == "no" else base_of(v, 0)
        if b:
            third = s[1] == "is"
            return n, n + 2, ["doesn't" if third else "don't", b], "do-uygunluq"


def you_got(w, low, q):  # you got a pen?
    if q and low[0] in ("you", "we", "they") and low[1] == "got" and low[2] in ("a", "an", "any", "some"):
        return 0, 1, ["have", low[0]], "sual-sirasi"


def is_no(w, low, q):  # he is no wearing a jacket
    for i in range(1, len(low) - 1):
        if low[i] == "no" and low[i - 1] in NOW_BE and (base_of(low[i + 1], 3) in ACTION or low[i + 1] in ADJ) \
                and any((s := subject(w, low, k)) and k + s[0] == i - 1 and low[k] != "it" for k in range(i)):
            return i, i + 1, ["not"], "no-not"


LOOKS = ADJ | set("""broken open closed empty full dirty clean cheap expensive heavy light dark blue green red black white brown big small
long new beautiful ugly nice good bad easy difficult boring interesting delicious tasty wet dry free tall""".split())


def no_be(w, low, q):  # my phone broken, her eyes blue
    s = subject(w, low, 0)
    if q or not s or low[0] in ONE | {"this", "that", "these", "those"} and low[s[0]] not in ("very", "so", "too") or low[0] in I_BE and base_of(low[1], 1) or low[s[0]] == "closed" and low[0] == "the":
        return None
    j = s[0]
    j += low[j] in ("very", "so", "too")
    if j + 2 >= len(low) - 1 and low[j] in LOOKS and (j + 1 == len(low) - 1 or low[j + 1] in ("today", "now")):
        return s[0], s[0], [s[1]], "be-lazim"


def havent_a(w, low, q):  # she hasn't a bicycle
    for i in range(1, len(low) - 2):
        if low[i] in ("haven't", "hasn't") and low[i + 1] in ("a", "an", "any") and not {"said", "told"} & set(low[:i]) and not {"clue", "idea"} & set(low):
            return i, i + 1, ["don't" if low[i] == "haven't" else "doesn't", "have"], "have-inkar"


# --- not, it, always

def im_knowing(w, low, q):  # I'm not knowing this man
    who, _, be = low[0].partition("'")
    j = 1 + (low[1] == "not")
    b = base_of(low[j], 3)
    if who in I_BE and be in ("m", "s", "re") and b in KNOWING and low[j] not in ("loving", "liking", "hating", "meaning") and low[j + 1].isalpha() and low[j + 1] not in ("and", "or", "but", "of"):
        third = who in THIRD
        return 0, j + 1, [who, *(["doesn't" if third else "don't", b] if j == 2 else [forms()["verbs"][b][0] if third else b])], "hal-felleri"


def two_nots(w, low, q):  # he never doesn't help me, she hasn't got no friends
    for i in range(1, len(low) - 2):
        if low[i] == "never" and low[i + 1] in ("don't", "doesn't") and is_base(low[i + 2]):
            return i + 1, i + 3, [forms()["verbs"][low[i + 2]][0] if low[i + 1] == "doesn't" else low[i + 2]], "some-any"
        if low[i] == "no" and low[i + 1].isalpha() and low[i + 1] not in ("one", "longer", "matter", "more", "idea") and low[i - 1] in ("got", "have", "want", "need", "know", "eat", "drink") \
                and any(x.endswith("n't") for x in low[max(0, i - 3):i]):
            return i, i + 1, ["any"], "some-any"


def thinking_that(w, low, q):  # I am thinking this is a bad idea
    if low[:2] == ["i'm", "thinking"] and not q and (low[2] in ("that", "this", "it") or low[2] in I_BE) and low[3] in NOW_BE | {"can", "should", "will"} and "now" not in low:
        return 0, 2, ["I", "think"], "hal-felleri"
    for i in range(1, len(low) - 4):
        if low[i] in NOW_BE and low[i + 1] == "thinking" and low[i - 1] in I_BE and not q and (low[i + 2] in ("that", "this", "it") or low[i + 2] in I_BE) \
                and low[i + 3] in NOW_BE | {"can", "should", "will"} and "now" not in low:
            return i, i + 2, ["thinks" if low[i] == "is" else "think"], "hal-felleri"


def has_shower(w, low, q):  # he has a shower at the moment
    s = subject(w, low, 0)
    text = " ".join(low)
    if s and not q and low[s[0]] in ("has", "have") and MEALS & set(low[s[0] + 1:s[0] + 4]) and re.search(r"\b(at the moment|now)\b", text) and not SAYS_ALWAYS.search(text):
        return s[0], s[0] + 1, [s[1], "having"], "zaman-indi"


def timetable(w, low, q):  # the post office open at nine
    for j in range(2, min(5, len(low) - 2)):
        if low[j] in ("open", "close", "start", "finish", "begin", "leave", "arrive") and low[j + 1] == "at" and low[0] in START and not q \
                and all(x.isalpha() and x not in HELPERS | {"to", "and", "not"} | set(I_BE) for x in low[1:j]) and not plural_noun(low[j - 1]) and low[0] not in ("these", "those"):
            return j, j + 1, [forms()["verbs"][low[j]][0]], "he-she-it-s"


def go_now(w, low, q):  # I go now, I make some now
    if not q and low[0] in ("i", "we") and low[-2] == "now" and low[1] in ("go", "leave", "come", "make", "bring", "call") and len(low) < 8:
        return 1, 2, [I_BE[low[0]], forms()["verbs"][low[1]][3]], "zaman-indi"


_who = None


def said_of_it(x):
    """How often the word is said of "it" and not of "I": raining 1.0, hot 0.96, late 0.66, tired 0.0."""
    global _who
    _who = _who or table("who.json")
    return _who.get(x, 0.)


def i_or_it(w, low, q):  # I isn't raining → it isn't raining, I isn't tired → I am not tired
    for i, x in enumerate(low[:-2]):
        if x != "i" or i and (low[i - 1] not in CLAUSE or low[i - 1] in ("and", "or")):
            continue
        v = low[i + 1]
        j = i + 2 + (low[i + 2] == "not")
        j += low[j] in ("very", "so", "too", "really", "still", "quite") if j < len(low) else 0
        about = said_of_it(low[j]) if j < len(low) else 0
        if v in ("is", "isn't", "are", "aren't"):
            if about >= .75:
                return i, i + 2, ["it", "isn't" if "n't" in v else "is"], "it-lazim"
            return i + 1, i + 2, ["am", "not"] if "n't" in v else ["am"], "i-am-not" if "n't" in v else "be-uygunluq"
        if v == "am" and low[j] in ("raining", "snowing", "sunny", "windy", "cloudy", "foggy"):
            return i, i + 2, ["it", "is"], "it-lazim"


CLAUSE = {",", "and", "but", "because", "so", "if", "when", "or", "that", "while", ";"}


def whose(w, i):
    """am / is / are that fits the word at i, when a subject stands right before it at the start of a clause, else None.
    "I don't like Fred and Fred doesn't": the first Fred belongs to "like", so it is one Fred."""
    low = [x.lower() for x in w]
    for k in range(i):
        s = subject(w, low, k)
        if s and k + s[0] == i and (not k or low[k - 1] in CLAUSE):
            return s[1]
    return None


FAMILY = [{"am", "is", "are", "isn't", "aren't"}, {"do", "does", "don't", "doesn't"}, {"has", "have", "hasn't", "haven't"}]


def agrees(w, i, new=None):
    """Does the verb at i already fit its subject? Then the model must not change its number (does → do)."""
    be, v = whose(w, i), w[i].lower()
    if not be or new and not any(new in f and v in f for f in FAMILY):
        return False
    if be == "is":
        return v in ("is", "isn't", "does", "doesn't", "has", "hasn't") or bool(base_of(v, 0)) and not is_base(v)
    return v in (be, "do", "don't", "have", "haven't") or v == "aren't" and be == "are" or is_base(v) and be != "is" and not base_of(v, 1)


LASTING = {"work", "live", "study", "teach", "know", "have", "own", "play", "speak"}


SAYS_PAST_NEAR = re.compile(r"\b(yesterday|ago|last \w+|in \d{4}|when)\b")


SWITCH = set("light lights lamp tv television radio computer music it them oven cooker fan heating heater phone laptop machine engine gas water tap".split())
WOULD = {"would", "wouldn't", "could", "couldn't", "might"}


NO = {"not", "no", "never", "nobody", "nothing", "none", "nowhere", "cannot", "neither"}


COLOUR = {"black", "white", "red", "blue", "green", "yellow", "brown", "grey", "gray", "pink", "orange", "purple"}


def leave_it(words, i, x):
    """True where the model is known to touch what is right."""
    low = [y.lower() for y in words]
    nxt = low[i + 1] if i + 1 < len(low) else ""
    if i and x[:4] == "FORM" and x != "FORM:pos" and words[i][:1].isupper() and words[i - 1].isalpha():
        return True  # Emin is a name, not a verb
    if x == "FORM:ing" and forms()["base"].get(low[i], low[i]) in LASTING and "now" in low and not re.search(r"^(look|listen|quiet|hurry|shh|don't)\b|at the moment", " ".join(low)):
        return agrees(words, i)  # she works in a bank now
    if x == "FORM:pos" and base_of(nxt, 3) and {"is", "are"} & set(low[:i]):
        return True  # what is Murad cooking?
    if x in ("INS:is", "INS:are") and low[i] in ("open", "close") and nxt == "at":
        return True  # the banks open at nine
    if x[:5] == "REPL:" and i and low[i - 1] in (".", "!") and low[i + 2:i + 3] == ["?"] and low[i + 1] in I_BE and x[5:].endswith("n't") != low[i].endswith("n't"):
        return True  # I work in a bank. Do you? That is interest, not a question tag
    if x == "REPL:there" and low[i] == "it" and not {"there", "yesterday", "tomorrow", "tonight", "last", "next", "ago", "much", "many", "lot", "some", "any", "two", "three"} & set(low) and not {"in", "on", "at", "near", "here", "there", "under", "behind", "between", "next", "opposite"} & set(low[i + 1:]) and low[i + 1:i + 4] != ["a", "lot", "of"]:
        return True  # it is a big park; but "was it a lot of snow" → there
    if low[i].endswith("n't") and x[:5] == "REPL:" and not x.endswith("n't") and x not in ("REPL:not", "REPL:not to") and not any(y.endswith("n't") or y in NO and not (k and k < i and low[k - 1].endswith("ing")) for k, y in enumerate(low) if k != i):
        return True  # never take away the only "not": it turns the meaning round
    if x == "FORM:ing" and i and low[i - 1] in OWNER | {"a", "an", "the"} and is_base(low[i]):
        return True  # your bag is no verb
    if x == "REPL:there" and low[i] == "it" and low[i + 2:i + 3] in (["a"], ["an"]) and low[i + 3] in GOOD - {"old", "new", "big", "small"}:
        return True  # it is a nice hotel near the sea
    if x in ("FORM:sg", "FORM:base") and low[i] in ("coffees", "teas", "waters", "juices") and i and low[i - 1] in NUMBERS:
        return True  # two coffees, please
    if x == "INS:to" and low[:1] in (["here"], ["there"]) and i == 2:
        return True  # here comes the bus
    if low[0] == "it" and re.search(r"^it (is|was) (\w+ )?\w+ (years|months|weeks|days|time) since", " ".join(low)):
        return True  # it is five years since I left school
    if x in ("REPL:did", "REPL:didn't") and low[i] in ("have", "has", "haven't", "hasn't") and {"what", "which", "who", "that"} & set(low[i + 1:]):
        return True  # I haven't done what I had to do yesterday
    if x in ("FORM:en", "FORM:ed", "INS:has", "INS:have") and re.search(r"\bsince \w+( \w+)? (is|are|am|'s|'re|'m) (a|an|the|my|your|his|her|our|their|not|so|very)\b", " ".join(low)) and is_base(low[i]):
        return True  # I know him since he is my neighbour: here since means because
    if x == "FORM:pos" and i + 1 < len(words) and words[i + 1][:1].isupper() and nxt != "i":
        return True  # this is my sister Aygun
    if x in ("INS:a", "INS:an", "REPL:a") and i and words[i][:1].isupper() and low[i] != "i" and (nxt in {".", "?", "!", ",", "yesterday", "last", "today", "and", "at", "in", "on", "two", "is", "has"}) and not low[i].endswith(("an", "ish", "ese", "ek")):
        return True  # I saw Tural yesterday
    if x in ("REPL:aren't", "REPL:isn't") and not i and low[0] == "don't":
        return True  # don't worry
    if x[:10] in ("REPL:turn ", "REPL:turne") and low[i][:4] in ("open", "clos", "shut") and not SWITCH & set(low[i + 1:i + 5]):
        return True  # he opened the tin
    if x == "INS:up" and i and low[i - 1] in ("grow", "grows", "grew", "grown", "growing") and low[i] not in ("in", "on", "there", "here", "with", "near", "abroad", "and", ".", "?"):
        return True  # the children grew very fast
    if x[:4] == "FORM" and low[i] in ("mine", "yours", "hers", "ours", "theirs"):
        return True
    if x == "REPL:is" and low[:3] == ["which", "of", "these"] and low[i] == "are" and "or" not in low[i:]:
        return True  # which of these pens are hers?
    if x in ("REPL:he", "REPL:she", "REPL:it") and low[i] == x[5:] + "'s" and base_of(nxt, 2) and not SAYS_PAST_NEAR.search(" ".join(low)):
        return True  # he's put his keys somewhere
    if x == "DEL" and low[i] in ("have", "has") and base_of(nxt, 2) and not SAYS_PAST_NEAR.search(" ".join(low)) and not {"do", "does", "did", "don't", "doesn't", "didn't", "have", "has", "haven't", "hasn't", "is", "are", "am"} & set(low[:i]):
        return True  # he has put his keys somewhere
    if x == "DEL" and low[i] in ("have", "has") and "but" in low[i + 1:] and not SAYS_PAST_NEAR.search(" ".join(low[i:low.index("but", i)])):
        return True  # he has lived abroad, but he came back last year
    if x == "FORM:ing" and i and low[i - 1] in ("-", "–", "!") and is_base(low[i]) and nxt in ("in", "on", "here", "back", "with", "to", "and"):
        return True  # the café is open - come in!
    if x[:4] == "FORM" and low[i] in COLOUR and i and low[i - 1] in NOW_BE | {"was", "were", "not", "very", "isn't", "aren't"}:
        return True  # the dog is black
    if x == "FORM:ing" and low[i] in ADJ | {"dirty", "open", "empty", "clean", "clear", "quiet", "narrow", "warm", "cool", "dry"} and not low[i].endswith("ed") and i and low[i - 1] in NOW_BE | {"was", "were", "very"}:
        return True  # the information is not correct
    if x == "FORM:ed" and is_base(low[i]) and (not i or low[i - 1] in I_BE or {"when", "if", "before", "after", "until", "and", "than"} & set(low[:i])) and not (low[i] == "use" and nxt == "to") and not about_past(low, i) and not ("if" in low and WOULD & set(low)) and not {"said", "told", "asked", "thought", "knew"} & set(low[:i]):
        return True  # when you come home, call me
    if x in ("REPL:has", "REPL:have") and low[:2] == ["how", "long"] and i == 2 and (not {"in", "at", "here", "there", "married", "ill"} & set(low[3:]) and not any(base_of(y, 3) or base_of(y, 2) for y in low[3:]) or {"staying", "going", "planning"} & set(low)):
        return True  # how long is the film? how long are you staying?
    if x in ("REPL:isn't", "REPL:aren't") and low[i] in ("don't", "doesn't") and nxt in ("open", "close") and nxt != low[-1]:
        return True  # the shops don't open on Sunday
    if x == "SWAP" and i and low[i - 1] in ("so", "neither", "nor"):
        return False  # so do I
    if x == "SWAP" and low[i] in I_BE and next((y for y in low[i:] if y in {".", "?", "!"}), ".") != "?":
        return True  # I can't find my keys. Is there a key on the table?
    if x == "SWAP" and low[i] in I_BE and words[-1] != "?" and nxt.removesuffix("n't") in NOW_BE | {"was", "were"}:
        return True  # no, you aren't
    return False


def agree_later(w, low, q):  # I am tired because he work a lot
    if q or {"was", "were", "did", "didn't", "everyone", "everybody", "anyone", "anybody", "nobody", "nothing", "all", "other"} & set(low):
        return None
    for k in range(2, len(low) - 2):
        if low[k - 1] in ("but", "because", "so", "if"):
            r = agree(w[k:], low[k:], q)
            if r:
                return r[0] + k, r[1] + k, r[2], r[3]
        elif low[k - 1] == "and" and low[k] in OWNER and (s := subject(w, low, k)) and k + s[0] < len(low) and s[1] == "is" and low[k + s[0]] == "are":
            # I am from Baku and my wife are from Ganja; but "I think Tom and his wife are here" is right
            before = any((s := subject(w[:k - 1], low[:k - 1], m)) and m + s[0] == k - 1 and (not m or low[m - 1] not in ("from", "in", "at", "to")) for m in range(k - 1))
            if not before and not plural_noun(low[k - 2]) and (s := subject(w, low, 0)) and low[s[0]] in NOW_BE and "that" not in low[:k]:
                at = k + subject(w, low, k)[0]
                return at, at + 1, ["is"], "be-uygunluq"


def asked_many(w, low, q):  # what is your phone numbers?
    if q and low[0] in WH and low[1] in ("is", "are") and low[2] in START and (s := subject(w, low, 2)) and s[1] != low[1] and "and" not in low:
        n = 2 + s[0]
        if low[1] == "is" and s[0] == 2 and plural_noun(low[n]) and low[n + 1] == "?" and not base_of(low[n], 0):
            return 1, 2, ["are"], "be-uygunluq"  # your phone numbers
        if n < len(low) and (low[n] == "?" or base_of(low[n], 3)) and (s[1] == "are" and low[2] not in ("this", "that") and not low[n - 1].endswith("s'")):
            return 1, 2, ["are"], "be-uygunluq"


def are_name(w, low, q):  # are Aylin having lunch?
    if q and low[0] == "are" and is_name(w[1]) and "and" not in low and (base_of(low[2], 3) or low[2] == "having" or low[2] in ADJ):
        return 0, 1, ["is"], "be-uygunluq"


def has_a(w, low, q):  # your brother has a motorbike?
    s = subject(w, low, 0)
    if q and s and low[s[0]] in ("has", "have") and low[s[0] + 1] in ("a", "an", "any") and not {",", "to", ".", "!"} & set(low):
        first = w[0] if w[0] == "I" or is_name(w[0]) else low[0]
        return 0, s[0] + 1, ["does" if s[1] == "is" else "do", first, *w[1:s[0]], "have"], "sual-do"


def is_likes(w, low, q):  # Murad is likes his school
    for i in range(1, len(low) - 2):
        if low[i] in NOW_BE and low[i + 1] in ("likes", "loves", "hates", "needs", "wants", "knows") and not q and whose(w, i):
            return i, i + 2, [low[i + 1] if whose(w, i) == "is" else base_of(low[i + 1], 0)], "artiq-be"


def tasting_good(w, low, q):  # this soup is tasting good
    for i in range(1, len(low) - 2):
        b = base_of(low[i + 1], 3)
        if low[i] in NOW_BE and b in ("taste", "smell", "sound", "seem") and not q and whose(w, i) == low[i] and low[i + 2 + (low[i + 2] in ("very", "so", "too", "really"))] in LOOKS | {"strange", "terrible", "awful", "great", "sweet", "horrible", "wonderful", "fantastic", "amazing", "lovely", "fresh", "salty"}:
            return i, i + 2, [forms()["verbs"][b][0] if low[i] == "is" else b], "hal-felleri"


def these_questions(w, low, q):  # this questions are difficult
    if low[0] in ("this", "that") and low[1] in _small_words() and plural_noun(low[1]) and low[1] not in ("people", "police", "means", "makes") and low[2] in ("are", "aren't", "were", "have", "don't"):
        return 0, 1, ["these" if low[0] == "this" else "those"], "this-these"


def never_cleaning(w, low, q):  # my son is never cleaning his room
    s = subject(w, low, 0)
    if s and not q and low[s[0]] == s[1] and low[s[0] + 1] == "never" and (b := base_of(low[s[0] + 2], 3)) in ACTION - {"come", "go", "leave", "get", "give", "take", "do", "make", "stop", "return", "see", "talk", "speak"} \
            and not {"again", "back", "that", "this", "another", "with"} & set(low):
        return s[0], s[0] + 3, ["never", forms()["verbs"][b][0] if s[1] == "is" else b], "zaman-adet"


def usually_is_working(w, low, q):  # he usually is working at night
    s = subject(w, low, 0)
    if s and not q and low[s[0]] in ("usually", "often") and low[s[0] + 1] == s[1] and low[s[0] + 2] == "having" and MEALS & set(low):
        return s[0] + 1, s[0] + 3, ["has" if s[1] == "is" else "have"], "zaman-adet"
    if s and not q and low[s[0]] in ("usually", "often", "always", "never", "sometimes") and low[s[0] + 1] == s[1] and (b := base_of(low[s[0] + 2], 3)) in ACTION:
        return s[0] + 1, s[0] + 3, [forms()["verbs"][b][0] if s[1] == "is" else b], "zaman-adet"


AFTER_PLACE = {"now", "yesterday", "today", "tomorrow", "every", "at", "after", "before", "last", "with", "by", "on", "early", "late", "and", "but", "because", "when", "in", "this", ".", "?", "!", ","}


def on_yesterday(w, low, q):  # I went there on yesterday
    for i in range(1, len(low) - 1):
        if low[i] == "on" and low[i + 1] in ("yesterday", "tomorrow") and low[i + 2] in ".!?" and low[i - 1] in PLACE | {"there", "here", "school", "home", "shopping"}:
            return i, i + 1, [], "artiq-onsoz"


def are_always_have(w, low, q):  # we are always have lunch together
    for i in range(1, len(low) - 2):
        if low[i] in NOW_BE and low[i + 1] in OFTEN and (low[i + 2] in ("have", "has") or is_base(low[i + 2]) and low[i + 2] in ACTION) and not q and whose(w, i) == low[i]:
            b = "have" if low[i + 2] == "has" else low[i + 2]
            return i, i + 3, [low[i + 1], ("has" if b == "have" else forms()["verbs"][b][0]) if low[i] == "is" else b], "artiq-be"


def speaks_languages(w, low, q):  # is Nigar speaking three languages?
    if q and low[0] in NOW_BE and low[-2] in ("languages", "fluently") and (s := subject(w, low, 1)) and low[1 + s[0]] == "speaking" and "now" not in low:
        return 0, 2 + s[0], ["does" if s[1] == "is" else "do", *[x if x == "I" or is_name(x) else x.lower() for x in w[1:1 + s[0]]], "speak"], "zaman-adet"


def not_now(w, low, q):  # I don't watch it now
    if q or "now" not in low or SAYS_ALWAYS.search(" ".join(low)):
        return None
    for i in range(1, len(low) - 2):
        if low[i] in ("don't", "doesn't") and low[i + 1] in ("rain", "snow", "watch", "listen", "sleep", "cry", "wait", "shine", "ring") and "now" in low[i:] and whose(w, i):
            be = whose(w, i)
            return i, i + 2, [*(["am", "not"] if be == "am" else [be + "n't"]), forms()["verbs"][low[i + 1]][3]], "zaman-indi"


def coat_it_snows(w, low, q):  # put on your coat, it snows
    if not q and low[0] in ("put", "take", "wear", "close", "don't", "bring", "stay") and low[-4:-1] in ([",", "it", "snows"], [",", "it", "rains"]):
        return len(low) - 2, len(low) - 1, ["is", "snowing" if low[-2] == "snows" else "raining"], "zaman-indi"


def these_exercise(w, low, q):  # these exercise are easy
    if low[0] in ("these", "those") and low[2] in ("are", "aren't", "have", "don't", "were") and low[1].isalpha() and not plural_noun(low[1]) and low[1] not in ADJ | LOOKS | KIND | HELPERS | OFTEN | {"present", "all", "both", "who", "which", "that", "here", "there"}:
        many = plural(low[1])
        if table("small.json").get(many, 0) >= 30:
            return 1, 2, [many], "cem"


def go_home(w, low, q):  # he went to home yesterday, I am going to shopping
    for i in range(1, len(low) - 2):
        b = forms()["base"].get(low[i], low[i])
        if low[i + 1] != "to" or low[i + 3] not in AFTER_PLACE:
            continue
        if b in ("go", "come", "get", "return", "drive", "walk", "run") and low[i + 2] == "home" or b == "go" and low[i + 2] in GOING:
            return i + 1, i + 2, [], "artiq-onsoz"


GOING = {"shopping", "swimming", "fishing", "skiing", "camping", "running", "dancing", "jogging", "cycling", "sightseeing"}
PLACE = {"cinema", "theatre", "theater", "bank", "gym", "beach", "station", "airport", "supermarket", "park", "library", "hospital", "doctor", "dentist", "hairdresser", "toilet"}


def to_the_cinema(w, low, q):  # we went to cinema yesterday
    for i in range(1, len(low) - 2):
        b = forms()["base"].get(low[i], low[i])
        if b in ("go", "walk", "drive", "run") and low[i + 1] == "to" and low[i + 2] in PLACE - {"hospital"} and low[i + 3] in AFTER_PLACE:
            return i + 2, i + 2, ["the"], "artikl-lazim"


def not_before_be(w, low, q):  # I not am tired, my father no is old
    n = (subject(w, low, 0) or (0,))[0]
    if n and n + 2 < len(low) and low[n] in ("no", "not") and low[n + 1] in BE:
        return n, n + 2, [w[n + 1], "not"], "not-yeri"


def no_it(w, low, q):  # is cold today
    if not q and low[0] in ("is", "was") and len(low) > 1 and (low[1] in WEATHER or w[1].endswith("day") and w[1].istitle() and len(low) < 6) and not set(low[2:]) & {"is", "are"} and w[0][:1].isupper():
        return 0, 1, ["it", low[0]], "it-lazim"


def and_i_am(w, low, q):  # my sister and I am
    for a in (1, 2):
        if len(low) > a + 3 and low[a:a + 2] == ["and", "i"] and low[a + 2] in ("am", "is", "was") and (a == 2 and low[0] in OWNER or a == 1 and w[0].istitle() and not is_base(low[0])):
            return a + 2, a + 3, ["were" if low[a + 2] == "was" else "are"], "be-uygunluq"


def often_place(w, low, q):  # I go always to bed late
    n = (subject(w, low, 0) or (0,))[0]
    if n and not q and (is_base(low[n]) or base_of(low[n], 0) or low[n] in ("do", "does", "have", "has")) and not set(low[n + 1:]) & {",", "that", "who", "and", "but", "is", "are"}:
        for j in range(n + 2, min(n + 7, len(low) - 1)):
            if low[j] in ("always", "usually", "never", "often") and low[j + 1] in ("in", "at", "on", "after", "before") and low[j - 1] not in HELPERS | {"not", "very", "to"}:
                return n, j + 1, [low[j], *w[n:j]], "zerf-yeri"  # she does her homework always in the evening
    if n and not q and low[n] in ("go", "goes") and low[n + 1] == "often" and low[n + 2] == "to":
        return n, n + 2, ["often", w[n]], "zerf-yeri"
    if n and len(low) > n + 3 and low[n + 1] in ("always", "usually", "never") and low[n + 2].isalpha() \
            and low[n] not in ("promise", "promised", "swore", "swear", "left", "know", "hate", "love", "vowed", "decided") and not (low[n + 1] == "never" and low[n + 2] == "to"):
        v = low[n]
        b = v if is_base(v) else base_of(v, 0) or base_of(v, 1)
        if b and v not in ("dared", "had") and (n == 1 or b in ACTION | KNOWING and not is_base(low[n + 2]) and not base_of(low[n + 2], 0) and not base_of(low[n + 2], 1)):
            return n, n + 2, [low[n + 1], w[n]], "zerf-yeri"


# --- who does it

DAYS_LOW = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
GROUP = {"family", "team", "police", "staff", "class", "government", "rest", "majority", "number", "couple", "pair", "lot", "rich", "poor"}


def agree(w, low, q):  # he go, I gets, they is, my parents lives, Leyla have
    if q or len(low) < 3 or "-" in low[:5]:
        return None
    b = base_of(low[1], 0)
    if plural_noun(low[0]) and low[0] in _small_words() and b in USUAL and low[2].isalpha() and low[2] not in HELPERS and not is_base(low[1]):
        return 1, 2, [b], "s-artiq"  # cats likes milk
    s = subject(w, low, 0)
    if not s or s[0] >= len(low) - 1 or low[0] in ("mine", "yours", "hers", "ours", "theirs"):  # hers is new: one or many, who knows
        return None
    (n, be), who, noun = s, low[0], low[s[0] - 1]
    v, nxt, plain = low[n], low[n + 1], n == 1 and who in I_BE
    if low[0] == "the" and (noun in GROUP or noun in ("dead", "best", "old", "young", "sick") or n == 2 and w[1][:1].isupper()) or noun in GROUP | {"fish", "sheep", "data", "series", "media"}:
        return None
    if v in ("last", "long") and nxt in ("night", "week", "month", "year", "summer", "winter", "spring", "autumn", "time", *DAYS_LOW):
        return None  # he last night watched a film: that is about the order
    if v in NOW_BE and v != be and (plain or be == "are" or who in OWNER or is_name(w[0])):
        return n, n + 1, [be], "be-uygunluq"
    if v in ("isn't", "aren't") and be != "am" and v != be + "n't":
        return n, n + 1, [be + "n't"], "be-uygunluq"
    if v in ("don't", "doesn't") and v != ("doesn't" if be == "is" else "don't"):
        return n, n + 1, ["doesn't" if be == "is" else "don't"], "do-uygunluq"
    if v in ("haven't", "hasn't") and nxt == "got" and v != ("hasn't" if be == "is" else "haven't"):
        return n, n + 1, ["hasn't" if be == "is" else "haven't"], "have-has"
    if be == "is" and v == "have" and nxt != "to" or be != "is" and v in ("has", "haves"):
        return n, n + 1, ["has" if be == "is" else "have"], "have-has"
    if v in OFTEN and n + 2 < len(low):
        n, v, nxt = n + 1, nxt, low[n + 2]
    if v == "been":  # he never been: has never been
        return None
    if be == "is" and is_base(v) and v not in _past_too(v) and v not in ("father", "mother") and nxt not in ("am", "is", "are", "was", "were", "has") and not (v == "use" and nxt == "to") and (plain or who in ("nobody", "everything", "nothing") or v in USUAL
                                                               and (noun in PERSON or is_name(w[0])) and nxt not in HELPERS):
        return n, n + 1, [forms()["verbs"][v][0]], "he-she-it-s"
    b = base_of(v, 0)
    if be != "is" and b and not is_base(v) and (plain or b in USUAL and nxt not in HELPERS and not plural_noun(nxt) and (nxt.isalpha() or who in OWNER)):
        return n, n + 1, [b], "s-artiq"


# --- now or always

def seen_now(w, low, q):  # the baby sleeps now, look! the bus comes
    text = " ".join(low)
    look = re.search(r"^(look|listen|quiet|be quiet|hurry up|careful|be careful|look out|watch out) [!,.]", text)
    moment = re.search(r"\bat the moment\b", text)
    if q or not look and not moment and low[0] not in ("don't", "please", "shh", "wait") and not re.search(r"\bnow\b", text) or SAYS_ALWAYS.search(text) or "now and then" in text or "better" in low:
        return None
    starts = [0] + [i + 1 for i, x in enumerate(low[:-1]) if x in "!,."]
    k = starts[-1]
    for a, b in zip(starts, starts[1:]):
        if "now" in low[a:b] and subject(w, low, a) and not {"can't", "busy"} & set(low[a:b]):
            k = a  # the kettle boils now, turn it off
            break
    if low[:3] == ["at", "the", "moment"]:
        k = max(k, 3)
    call = re.search(r"\b(call|ring|phone) (\w+ )?(later|back)\b", text) and "now" in low[k:]
    s = subject(w, low, k)
    if not s or k + s[0] >= len(low):
        return None
    n, be = s
    busy = {"can't", "wait", "busy", "later", "quiet"} & set(low[:k]) or call  # I can't talk now, I drive
    hush = k and {"shh", "noise", "noisy", "disturb", "wake", "shout", "loud", "loudly", "talk"} & set(low[:k])  # don't make noise, the baby sleeps
    v, nxt = low[k + n], low[k + n + 1] if k + n + 1 < len(low) else ""
    homework = v in ("do", "does") and "homework" in low
    b = "do" if homework else v if is_base(v) else base_of(v, 0)
    if not (look or moment or busy or hush or "now" in low[k:]):
        return None
    fits = homework or b in SEEN or hush and b in ACTION - {"see", "live", "think", "say", "hear", "come", "go"} or b == "play" and {"garden", "outside", "yard", "park", "street"} & set(low[k:]) or b == "speak" and nxt in ("on", "to", "with") or b == "look" and nxt == "for" or moment and b in ACTION - {"live", "think", "see", "hear"} or busy and b in ACTION - {"see", "live", "think", "say"} \
        or look and (n > 1 or b in ACTION) and b not in KNOWING | {"work", "say", "look", "see", "hear", "think", "get", "make", "mean", "seem", "feel", "cost", "be", "have"}
    if not b or not fits or v in _past_too(b) and not moment:
        return None
    return k + n, k + n + 1, [be, "doing" if homework else forms()["verbs"][b][3]], "zaman-indi"


def asked_now(w, low, q):  # what do you do now? what is he do now?
    if not q or "now" not in low and low[-4:-1] != ["at", "the", "moment"]:
        return None
    k = 1 if low[0] in WH else 0
    s = subject(w, low, k + 1) if low[k] in ("do", "does", "am", "is", "are") else None
    if not s or low[k + 1] in ("i", "we"):  # "what do we do now?" is right
        return None
    j = k + 1 + s[0]
    if low[j] == "do" and low[0] == "what" and low[j + 1] in ("now", "at") or low[0] == "where" and low[j] in ("go", "run", "walk", "drive", "travel") or low[j] in SEEN and (low[k] in ("do", "does") or is_base(low[j])):
        who = [x if i or x == "I" or is_name(x) else x.lower() for i, x in enumerate(w[k + 1:j])]
        return k, j + 1, [s[1], *who, "doing" if low[j] == "do" else forms()["verbs"][low[j]][3]], "zaman-indi"


HELPERS = NOW_BE | {"was", "were", "do", "does", "did", "can", "will", "would", "should", "could", "must", "might", "may", "shall", "cannot", "has", "have", "had"}
def always_true(w, low, q):  # water is boiling at 100 degrees
    if not q and "degrees" in low and "now" not in low and (s := subject(w, low, 0) or ((1, "is") if low[0] in ("water", "ice", "iron", "gold", "milk") else None)):
        n = s[0]
        b = base_of(low[n + 1], 3)
        if low[n] == s[1] and b in ("boil", "freeze", "melt", "burn"):
            return n, n + 2, [forms()["verbs"][b][0] if s[1] == "is" else b], "zaman-adet"


GROWING = {"getting", "becoming", "growing", "changing", "increasing", "rising", "improving", "going", "dying", "learning"}


MADE = set("clean wash repair paint make build sell buy open close cook use send write deliver grow cut lock empty check clean print produce bake water feed".split())


def every_day(w, low, q):  # he is working in a bank every day, he is usually getting up, what are you doing every evening?
    text = " ".join(low)
    every = re.search(r"\bevery (day|week|month|year|morning|evening|night|summer|winter|weekend|\w+day)\b", text)
    every = every or q and re.search(r"\bon (mon|tues|wednes|thurs|fri|satur|sun)days\b", text)
    if re.search(r"\b(this|these|now|until|more|lately|better|while|when)\b", text) or not (every or {"usually", "often"} & set(low)):
        return None
    if q:
        k = 2 if low[:2] == ["how", "often"] else 1 if low[0] in WH else 0
        every = every or k == 2 or {"often", "usually"} & set(low)  # how often are you going, are you often going
        s = subject(w, low, k + 1) if low[k] in NOW_BE else None
        if not every or not s or k + 1 + s[0] >= len(low):
            return None
        j = k + 1 + s[0]
        often = [low[j]] if low[j] in ("often", "usually") else []
        j += len(often)
        b = "do" if low[j] == "doing" else base_of(low[j], 3)
        if low[j] == "going" and (low[j + 1] != "to" or not is_base(low[j + 2])):
            b = "go"
        elif not b or low[j] in GROWING:
            return None
        return k, j + 1, ["does" if s[1] == "is" else "do", *[x if i or x == "I" or is_name(x) else x.lower() for i, x in enumerate(w[k + 1:j])], b], "zaman-adet"
    s = subject(w, low, 0)
    if not s or s[0] + 2 >= len(low) or low[s[0]] != s[1]:
        return None
    i, often = s[0], []
    j = i + 1
    if low[j] in ("usually", "often"):
        often, j = [low[j]], j + 1
    elif not every:
        return None
    b = "do" if low[j] == "doing" else base_of(low[j], 3)
    if low[j] == "going" and low[j + 1] == "to" and low[j + 2] not in ("be", "have", "do") and (not is_base(low[j + 2]) or low[j + 2] == "work" and low[j + 3] in ("by", "every", "on", "with", "at", "in")) or low[j] == "going" and low[j + 1] in ("fishing", "shopping", "swimming", "dancing", "running", "skiing", "camping"):
        b = "go"
    elif low[j] in GROWING and low[j:j + 2] != ["getting", "up"]:
        return None
    if b in MADE and (w[0].lower() in ("the", "these", "those") and low[i - 1] not in PERSON | {"men", "women", "children"} and low[i - 1].removesuffix("s") not in PERSON and low[j + 1] in ("every", "by")):
        return None  # the streets are cleaning every night: are cleaned
    if b:
        return i, j + 1, [*often, ("does" if b == "do" else forms()["verbs"][b][0]) if s[1] == "is" else b], "zaman-adet"


RULES = [dont_ing, i_or_it, question_with_be, negative_question, question_without_do, cost_mean, after_do, do_with_ing, be_with_knowing, be_have, having, you_got, is_no, no_be, im_agree, im_knowing, thinking_that, has_shower, timetable, go_now, two_nots, ing_without_be, no_with_verb, havent_a, not_before_be,
         no_it, and_i_am, often_place, agree, agree_later, is_likes, asked_many, are_name, has_a, seen_now, asked_now, always_true, every_day, tasting_good, these_questions, never_cleaning, usually_is_working, speaks_languages, not_now, coat_it_snows, these_exercise, on_yesterday, are_always_have, go_home, to_the_cinema]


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


def crying(words):
    """Why do you cry? What's wrong? The second sentence says that it is going on now."""
    low = [x.lower() for x in words]
    text = " ".join(low)
    if low[:1] == ["where"] and low[1:2] in (["is"], ["are"]) and "?" in low[:-1]:  # Where is Emin? He has a shower.
        k = low.index("?") + 1
        s = subject(words, low, k)
        if s and low[k] in I_BE and low[k + 1:k + 2] in (["has"], ["have"]) and MEALS & set(low[k + 2:k + 5]) and not SAYS_ALWAYS.search(text):
            return k + 1, k + 2, [s[1], "having"], "zaman-indi"
    k = 1 if low[:1] == ["why"] else 0
    if not (k and re.search(r"\? (what's wrong|what is wrong|what's the matter|what's happened|what happened)\b", text) or re.search(r"\? (i'm|i am) (talking|speaking) to\b", text)):
        return None
    s = subject(words, low, k + 1) if low[k:k + 1] in (["do"], ["does"]) else None
    j = k + 1 + s[0] if s else 0
    if not s or j >= len(low) or low[j] not in SEEN:
        return None
    be = s[1][:1].upper() + s[1][1:] if not k else s[1]
    return k, j + 1, [be, *words[k + 1:j], forms()["verbs"][low[j]][3]], "zaman-indi"


def grammar(words, early=False):
    """The same for a text of several sentences. "Look!" stays with what comes after it. early: before the model has looked, so without the rules of LATE."""
    first = crying(words) or context(words)
    if first:
        a, b, new, rule = first
        rest, notes = grammar(words[:a] + new + words[b:], early)
        return rest, [(a, " ".join(words[a:b]), " ".join(new), rule)] + notes
    parts, a = [], 0
    for i, x in enumerate(words[:-1]):
        if x in ".?!" and i - a > 1 and not {"quiet", "hurry", "look", "listen", "wait", "careful", "watch"} & {y.lower() for y in words[a:i]}:
            i += words[i + 1] in ("-", "–")  # Where is Leyla? - She cooks: the dash is no part of the sentence
            parts.append(words[a:i + 1])
            a = i + 1
    parts.append(words[a:])
    out, notes = [], []
    for p in parts:
        new, more = _grammar(p, early)
        notes += [(i + len(out), x, y, r) for i, x, y, r in more]
        out += new
    return out, notes


def _grammar(words, early=False):
    """→ (words, notes) with the unchanging rules put right."""
    notes = []
    for _ in range(6):
        found = one(words, EARLY if early else None)
        if not found:
            break
        a, b, new, rule = found[1]
        old = words[a:b]
        big = a == 0 and words[0][:1].isupper()
        new = ["I" if x == "i" else x for x in new]
        if big and not new:  # the Azerbaijan is → Azerbaijan is
            words = words[:b] + [words[b][:1].upper() + words[b][1:]] + words[b + 1:]
        elif big:
            new = [new[0][:1].upper() + new[0][1:]] + new[1:]
        words = words[:a] + new + words[b:]
        notes.append((a, " ".join(old), " ".join(new), rule))
    return words, notes


from .tricky import FIRST, context  # noqa: E402  (that file uses the helpers above)

from .a1 import A1, GOOD, NUMBERS  # noqa: E402

from .past import PAST, about_past  # noqa: E402

from .wave1 import WAVE1  # noqa: E402

RULES[:0] = FIRST + WAVE1 + A1 + PAST
LATE = {after_do, i_or_it, question_with_be}  # "did you tired" has two ways out, and the model knows better which one is meant
EARLY = [f for f in RULES if f not in LATE]
