"""Turns a right sentence into the kind a learner writes, and remembers how to undo it.

Every mistake here is one that speakers of Azerbaijani make often: there are no
articles in Azerbaijani, no "to be" in the present, the noun after a number
stays singular, and "-dan" becomes "from" ("taller from me").
"""
import random
import re

from lemminflect import getInflection

from .words import ACTION, BE, DAYS, MONTHS, OFTEN, OWN, PLURALS, SOMETIMES, STATIVE, SUBJECT, UNCOUNTABLE, split, vowel_sound

MODAL = set("can could will would shall should may might must can't couldn't won't wouldn't shouldn't".split())
DID = {"did", "didn't", "do", "don't", "does", "doesn't"}
BE_NOT = {"isn't", "aren't", "wasn't", "weren't"}
AUX = set(BE) | BE_NOT | MODAL | DID | {"have", "has", "had"}
NUMBER = set("two three four five six seven eight nine ten twenty many these those several few".split())
PAST_TIME = re.compile(r"\b(yesterday|last (night|week|month|year|summer|winter|time|monday|friday|sunday)|ago|in (1[89]|200)\d\d?)\b", re.I)
NOW = re.compile(r"\b(now|at the moment)\b|^(look|listen|quiet|be quiet|be careful|hurry up)\b", re.I)
ROUTINE = re.compile(r"\b(every (day|week|month|year|morning|evening|night)|always|usually|often|never|sometimes|on \w+days|twice a week|at weekends)\b", re.I)
NOT = re.compile(r"\b(not|never|no|nobody|nothing|without|\w+n't)\b", re.I)
VERB_PREP = {"listen": "to", "wait": "for", "look": None, "go": "to", "talk": None, "depend": "on", "belong": "to",
             "ask": "for", "think": "about", "pay": "for", "come": "to", "agree": "with", "arrive": None, "speak": "to",
             "worry": "about", "laugh": "at", "explain": "to", "get": "to", "wake": None, "live": "in", "apologize": None,
             "work": None, "dream": None, "believe": "in", "care": None, "write": "to", "say": "to"}
TRANSITIVE = {"discuss": "about", "enter": "to", "marry": "with", "answer": "to", "call": "to", "visit": "to",
              "reach": "to", "help": "to", "phone": "to", "attend": "to", "tell": "to", "ask": "from",
              "watch": "to", "need": "to", "see": "to", "contact": "with"}
GERUND = set("like enjoy love hate finish stop mind keep avoid suggest practice consider prefer".split())
FORM_OF = {"VB": "base", "VBP": "base", "VBZ": "s", "VBD": "ed", "VBN": "en", "VBG": "ing"}
SUBJ_OBJ = [("i", "me"), ("he", "him"), ("she", "her"), ("we", "us"), ("they", "them")]
SAFE_VERB = set("be have do will would can could may might must shall should".split())


def inflect(lemma, tag):
    r = getInflection(lemma, tag=tag)
    return r[0] if r else None


class Item:
    __slots__ = ("w", "lemma", "tag", "dep", "head", "label")

    def __init__(self, w, lemma="", tag="", dep="", head=-1, label="KEEP"):
        self.w, self.lemma, self.tag, self.dep, self.head, self.label = w, lemma, tag, dep, head, label

    @property
    def low(self):
        return self.w.lower()


def items(doc) -> list[Item] | None:
    """spaCy cuts "don't" in two; here it stays one word."""
    out, at, first = [], 0, {}
    toks = list(doc)
    text = doc.text
    for n, w in enumerate(split(text)):
        start = text.find(w, at)
        if start < 0:
            return None
        inside = [t for t in toks if t.idx >= start and t.idx < start + len(w)]
        if not inside:
            return None
        t = inside[0]
        for x in inside:
            first[x.i] = n
        # "brother's" (his) and "it's" (it is) look alike, so the first gets a tag of its own
        tag = "NN$" if any(x.tag_ == "POS" for x in inside[1:]) else t.tag_
        out.append(Item(w, t.lemma_.lower(), tag, t.dep_, t.head.i))
        at = start + len(w)
    for it in out:
        it.head = out[first[it.head]] if it.head in first else None
    return out


def cap(like: str, w: str) -> str:
    return w[:1].upper() + w[1:] if like[:1].isupper() and like != "I" else w


def text(s):
    return " ".join(x.w for x in s)


def free(s, *ii):
    return all(0 <= i < len(s) and s[i].label == "KEEP" for i in ii)


def remove(s, i, label):
    """Take word i out; the next word is told to put it back."""
    if not free(s, i, i + 1) or not s[i + 1].w[0].isalnum():
        return False
    s[i + 1].label = label
    if i == 0:
        s[1].w = cap(s[0].w, s[1].w)
    del s[i]
    return True


def add(s, i, w):
    """Put a word that does not belong before word i."""
    s.insert(i, Item(w, w, "", "", -1, "DEL"))
    return True


def change(s, i, new, label):
    if not new or new.lower() == s[i].low or not free(s, i):
        return False
    s[i].w, s[i].label = cap(s[i].w, new), label
    return True


def verb(it):
    return it.tag in FORM_OF and it.lemma.isalpha() and it.lemma not in SAFE_VERB and "'" not in it.w


def before(s, i, skip=("RB", "PRP")):
    """The nearest word on the left that is not an adverb or a pronoun."""
    j = i - 1
    while j >= 0 and s[j].tag in skip:
        j -= 1
    return j


def helper(s, i):
    """do / does / did of the verb i, also when the subject stands between them; else the word before it."""
    for j in range(i):
        if s[j].low in DID and s[j].head is s[i]:
            return j
    return before(s, i)


# --- the mistakes. Each takes the sentence and a random source, changes one place, says if it did ---

def places(s, rnd, test):
    p = [i for i in range(len(s)) if s[i].label == "KEEP" and test(i)]
    rnd.shuffle(p)
    return p


def no_s(s, r):  # he go
    for i in places(s, r, lambda i: s[i].tag == "VBZ" and verb(s[i])):
        return change(s, i, s[i].lemma, "FORM:s")


def extra_s(s, r):  # they goes
    for i in places(s, r, lambda i: i and s[i].tag == "VBP" and verb(s[i]) and (s[i - 1].low in {"i", "you", "we", "they"} or s[i - 1].tag == "NNS")):
        return change(s, i, inflect(s[i].lemma, "VBZ"), "FORM:base")


def present_for_past(s, r):  # I go yesterday
    if not PAST_TIME.search(" ".join(x.w for x in s)):
        return False
    for i in places(s, r, lambda i: s[i].tag == "VBD" and verb(s[i])):
        third = i and s[i - 1].low in {"he", "she", "it"}
        return change(s, i, inflect(s[i].lemma, "VBZ") if third and r.random() < .5 else s[i].lemma, "FORM:ed")


def regular_past(s, r):  # buyed
    def test(i):
        return s[i].tag in ("VBD", "VBN") and verb(s[i]) and not s[i].low.endswith("ed")
    for i in places(s, r, test):
        l = s[i].lemma
        wrong = l + ("d" if l.endswith("e") else "ed")
        return change(s, i, wrong, "FORM:ed" if s[i].tag == "VBD" else "FORM:en")


def after_helper(s, r):  # didn't went, can goes, to went
    def test(i):
        if s[i].tag != "VB" or not verb(s[i]):
            return False
        j = helper(s, i)
        return j >= 0 and (s[j].low in MODAL | DID or s[j].tag == "TO")
    for i in places(s, r, test):
        j = helper(s, i)
        k = s[j].low
        tag = "VBD" if k in ("did", "didn't") else "VBZ" if k in DID else r.choice(["VBD", "VBZ", "VBG"])
        if k in ("do", "don't", "does", "doesn't") and (s[i].lemma in STATIVE or ROUTINE.search(text(s))) and r.random() < .3:
            tag = "VBG"  # without such a word "do you working" may as well be "are you working"
        return change(s, i, inflect(s[i].lemma, tag), "FORM:base")


def be_number(s, r):  # we was, there is many
    swap = {"is": "are", "are": "is", "was": "were", "were": "was", "am": r.choice(["is", "are"]),
            "isn't": "aren't", "aren't": "isn't", "wasn't": "weren't", "weren't": "wasn't"}
    for i in places(s, r, lambda i: s[i].low in swap):
        right, wrong = s[i].low, swap[s[i].low]
        if right == "are" and i > 1 and s[i - 1].low == "i" and s[i - 2].low == "and":
            wrong = "am"  # my sister and I am
        return change(s, i, wrong, f"REPL:{right}")


def extra_be(s, r):  # I am agree, he is live
    if NOW.search(" ".join(x.w for x in s)):
        return False  # "she is cook now" lacks -ing, it has no word too many
    for i in places(s, r, lambda i: i and s[i].tag in ("VBP", "VBZ") and verb(s[i]) and s[i - 1].low in SUBJECT):
        p = s[i - 1].low
        be = "am" if p == "i" else "is" if p in ("he", "she", "it") else "are"
        if s[i].tag == "VBZ" and r.random() < .7:
            change(s, i, s[i].lemma, "FORM:s")
        elif r.random() < .4 and s[i].tag == "VBP" and s[i].lemma in STATIVE:
            change(s, i, inflect(s[i].lemma, "VBG"), "FORM:base")
        if s[i - 1].label == "KEEP" and r.random() < .3:  # I'm agree
            return change(s, i - 1, ("I" if p == "i" else p) + {"am": "'m", "is": "'s", "are": "'re"}[be], f"REPL:{p}")
        return add(s, i, be)


def no_be(s, r):  # she happy, I going
    past = PAST_TIME.search(" ".join(x.w for x in s))

    def test(i):
        if s[i].low in ("was", "were") and not past:
            return False  # without a time nobody could tell that it was the past
        return i and s[i].low in BE and (s[i - 1].low in SUBJECT or s[i - 1].tag in ("NN", "NNP", "NNS")) \
            and i + 1 < len(s) and s[i + 1].tag in ("JJ", "VBG", "DT", "IN", "RB", "PRP$", "NN")
    for i in places(s, r, test):
        return remove(s, i, f"INS:{s[i].low}")


def a_an(s, r):  # an coffee, a apple
    for i in places(s, r, lambda i: s[i].low in ("a", "an")):
        return change(s, i, "an" if s[i].low == "a" else "a", f"REPL:{s[i].low}")


def no_article(s, r):  # I bought car
    def test(i):
        if i + 1 < len(s) and s[i + 1].low in UNCOUNTABLE:
            return False  # "I want coffee" is right too
        return s[i].low in ("a", "an") or s[i].low == "the" and s[i].tag == "DT" and r.random() < .35
    for i in places(s, r, test):
        return remove(s, i, f"INS:{s[i].low}")


def extra_article(s, r):  # an advice, a books, the Baku
    def test(i):
        if i and (s[i - 1].tag in ("DT", "PRP$", "CD", "JJ", "POS", "NN", "NNP", "NN$") or s[i - 1].low in NUMBER):
            return False
        l = s[i].low
        return l in UNCOUNTABLE - SOMETIMES or s[i].tag == "NNS" or s[i].tag == "NNP" and i and s[i - 1].low in ("in", "to", "from") \
            and l not in DAYS | MONTHS
    for i in places(s, r, test):
        return add(s, i, "the" if s[i].tag == "NNP" else "an" if vowel_sound(s[i].w) else "a")


def no_plural(s, r):  # two brother
    def test(i):
        return s[i].tag == "NNS" and i and s[i].lemma != s[i].low and (
            s[i - 1].low in NUMBER or s[i - 1].w.isdigit() and s[i - 1].w != "1"
            or i > 1 and s[i - 1].tag == "JJ" and s[i - 2].low in NUMBER)
    for i in places(s, r, test):
        return change(s, i, s[i].lemma, "FORM:pl")


def wrong_plural(s, r):  # childs, peoples
    for i in places(s, r, lambda i: s[i].tag == "NNS" and s[i].low in PLURALS.values()):
        one = next(k for k, v in PLURALS.items() if v == s[i].low)
        return change(s, i, r.choice([one, s[i].low]) + "s" if s[i].low != "people" else "peoples", "FORM:pl")


def extra_plural(s, r):  # a books, informations
    def test(i):
        return s[i].tag == "NN" and not s[i].low.endswith("s") and (s[i].low in UNCOUNTABLE - SOMETIMES or i and s[i - 1].low in ("a", "an", "one", "this", "every", "each"))
    for i in places(s, r, test):
        return change(s, i, inflect(s[i].lemma, "NNS") if s[i].low not in UNCOUNTABLE else s[i].low + "s", "FORM:sg")


def many_much(s, r):  # how much apples
    swap = {"many": "much", "much": "many", "few": "little", "little": "few"}
    for i in places(s, r, lambda i: s[i].low in swap and i + 1 < len(s) and s[i + 1].tag in ("NN", "NNS")):
        if s[i].low == "little" and s[i + 1].tag == "NN" and s[i + 1].low not in UNCOUNTABLE:
            continue
        return change(s, i, swap[s[i].low], f"REPL:{s[i].low}")


def more_taller(s, r):
    for i in places(s, r, lambda i: s[i].tag in ("JJR", "RBR", "JJS") and s[i].low.endswith(("er", "est", "better", "worse", "best"))):
        return add(s, i, "most" if s[i].tag == "JJS" else "more")


def than_from(s, r):  # taller from me
    for i in places(s, r, lambda i: s[i].low == "than"):
        return change(s, i, r.choice(["from", "from", "then"]), "REPL:than")


def no_prep(s, r):  # listen music, wait me
    def test(i):
        return s[i].tag in ("IN", "TO", "RP") and i + 1 < len(s) and s[i + 1].tag not in ("VB", ".") and \
            any(s[j].lemma in VERB_PREP and VERB_PREP[s[j].lemma] in (None, s[i].low) for j in (i - 1, i - 2) if j >= 0)
    ok = "to at in on for of with about from".split()
    for i in places(s, r, test):
        if s[i].low in ok:
            return remove(s, i, f"INS:{s[i].low}")


def extra_prep(s, r):  # discuss about it, enter to the room
    def test(i):
        return i and s[i - 1].lemma in TRANSITIVE and s[i - 1].tag in FORM_OF and s[i].tag in ("DT", "PRP", "PRP$", "NNP", "NN", "NNS")
    for i in places(s, r, test):
        return add(s, i, TRANSITIVE[s[i - 1].lemma])


def wrong_prep(s, r):  # in Monday, married with, interested with
    fixed = {("married", "to"): "with", ("good", "at"): "in", ("bad", "at"): "in", ("interested", "in"): "with",
             ("afraid", "of"): "from", ("depend", "on"): "from", ("depends", "on"): "from", ("tired", "of"): "from",
             ("proud", "of"): "with", ("arrived", "at"): "to", ("arrived", "in"): "to", ("arrive", "at"): "to",
             ("arrive", "in"): "to", ("different", "from"): "with", ("angry", "with"): "from", ("full", "of"): "with",
             ("wait", "for"): "to", ("waiting", "for"): "to", ("listen", "to"): "for", ("talk", "about"): "from",
             ("laugh", "at"): "to", ("smile", "at"): "to", ("shout", "at"): "to", ("happy", "with"): "from"}

    def time(i):
        n = s[i + 1].low if i + 1 < len(s) else ""
        n2 = s[i + 2].low if i + 2 < len(s) else ""
        if s[i].low == "on" and (n in DAYS or n2 in DAYS):
            return r.choice(["in", "at"])
        if s[i].low == "in" and (n in MONTHS or re.fullmatch(r"[12]\d{3}", n) or n == "the" and n2 in ("morning", "evening", "afternoon")):
            return r.choice(["on", "at"])
        if s[i].low == "at" and (n in ("night", "noon", "midnight", "home", "work", "school") or re.match(r"\d", n) or n2 == "o'clock"):
            return r.choice(["in", "on"])
        return None
    for i in places(s, r, lambda i: i and s[i].low in ("on", "in", "at", "to", "of", "from", "for", "with", "about")):
        new = fixed.get((s[i - 1].low, s[i].low)) or time(i)
        if new:
            return change(s, i, new, f"REPL:{s[i].low}")


def since_for(s, r):
    unit = {"years", "months", "weeks", "days", "hours", "minutes"}
    for i in places(s, r, lambda i: s[i].low in ("for", "since")):
        rest = [x.low for x in s[i + 1:i + 4]]
        if s[i].low == "for" and unit & set(rest) or s[i].low == "since" and s[i].tag == "IN" and rest and re.fullmatch(r"[12]\d{3}|\w+day", rest[0]):
            return change(s, i, "since" if s[i].low == "for" else "for", f"REPL:{s[i].low}")


def no_ing(s, r):  # I enjoy swim, she is work
    def test(i):
        if s[i].tag != "VBG" or not verb(s[i]) or not i:
            return False
        j = before(s, i)
        return s[j].low in BE or any(x.low in ("am", "is", "are") and x.head is s[i] for x in s[:i]) or s[i - 1].lemma in GERUND or s[i - 1].tag == "IN" or s[i - 1].low == "to"
    for i in places(s, r, test):
        return change(s, i, s[i].lemma, "FORM:ing")


def perfect(s, r):  # have went, has go
    def test(i):
        return s[i].tag == "VBN" and verb(s[i]) and s[before(s, i)].low in ("have", "has", "haven't", "hasn't", "had")
    for i in places(s, r, test):
        return change(s, i, r.choice([s[i].lemma, inflect(s[i].lemma, "VBD")]), "FORM:en")


def perfect_with_past(s, r):  # I have been to London last year
    if not PAST_TIME.search(" ".join(x.w for x in s)):
        return False
    for i in places(s, r, lambda i: i and s[i].tag == "VBD" and verb(s[i]) and s[i - 1].low in SUBJECT):
        have = "has" if s[i - 1].low in ("he", "she", "it") else "have"
        if s[i].low == "went" and r.random() < .6:
            change(s, i, "been", "REPL:went")
        else:
            part = inflect(s[i].lemma, "VBN")
            if part and part != s[i].low:
                change(s, i, part, "FORM:ed")
        return add(s, i, have)


def question_order(s, r):  # where you are from?
    if s[-1].w != "?":
        return False
    for i in places(s, r, lambda i: i + 2 < len(s) and s[i].low in AUX and s[i + 1].low in SUBJECT and s[i + 1].label == "KEEP"):
        a, b = s[i], s[i + 1]
        if i == 0:
            a.w, b.w = a.low, cap("X", b.w)
        s[i], s[i + 1] = b, a
        b.label = "SWAP"
        return True


def no_do(s, r):  # where you live? you like tea?
    if s[-1].w != "?":
        return False
    def test(i):
        return i + 2 < len(s) and s[i].low in ("do", "does", "did") and s[i].head in s[i + 2:] and s[i + 1].tag not in ("RB", "VB")
    for i in places(s, r, test):
        do, k = s[i].low, s.index(s[i].head)
        if s[k].tag == "VB" and verb(s[k]):
            if do == "did":
                change(s, k, inflect(s[k].lemma, "VBD"), "FORM:base")
            elif do == "does" and r.random() < .6:
                change(s, k, inflect(s[k].lemma, "VBZ"), "FORM:base")
        return remove(s, i, f"INS:{do}")


def negative(s, r):  # he don't, I no like
    swap = {"doesn't": ["don't", "don't", "not"], "don't": ["doesn't", "no", "not"], "hasn't": ["haven't"], "haven't": ["hasn't"],
            "has": ["have"], "have": ["has"], "does": ["do"], "do": ["does"]}

    def test(i):
        return s[i].low in swap and not (s[i].low in ("have", "do") and s[i].tag == "VB") and not (s[i].low == "don't" and i == 0)
    for i in places(s, r, test):
        right, wrong = s[i].low, r.choice(swap[s[i].low])
        if wrong in ("no", "not") and right == "doesn't" and i + 1 < len(s) and s[i + 1].tag == "VB" and verb(s[i + 1]) and r.random() < .5:
            change(s, i + 1, inflect(s[i + 1].lemma, "VBZ"), "FORM:base")  # he not works
        return change(s, i, wrong, f"REPL:{right}")


def pronoun(s, r):  # me like it, with he
    for i in places(s, r, lambda i: s[i].tag in ("PRP", "PRP$")):
        w = s[i].low
        for a, b in SUBJ_OBJ:
            if w == a and s[i].dep in ("nsubj", "nsubjpass") and r.random() < .6:
                return change(s, i, b, f"REPL:{a}")
            if w == b and s[i].tag == "PRP" and s[i].dep in ("dobj", "pobj", "dative"):
                return change(s, i, a, f"REPL:{b}")
        own = {"my": "me", "his": None, "their": "they", "our": "us", "your": "you", "her": "she", "its": "it's"}
        if s[i].tag == "PRP$" and own.get(w):
            return change(s, i, own[w], f"REPL:{w}")
    return False


def relative(s, r):  # the book who, the man which
    for i in places(s, r, lambda i: i and s[i].tag in ("WDT", "WP") and s[i].low in ("who", "which", "that") and s[i - 1].tag in ("NN", "NNS")):
        if s[i].low == "that" and s[i - 1].lemma in ("man", "woman", "people", "person", "boy", "girl", "friend", "doctor", "teacher", "child"):
            continue
        return change(s, i, "which" if s[i].low == "who" else "who", f"REPL:{s[i].low}")


def say_tell(s, r):  # he said me
    for i in places(s, r, lambda i: s[i].low in ("tell", "told") and i + 1 < len(s) and s[i + 1].tag == "PRP"):
        return change(s, i, {"tell": "say", "told": "said"}[s[i].low], f"REPL:{s[i].low}")


def make_do(s, r):  # do a mistake
    thing = {"mistake", "mistakes", "decision", "noise", "plan", "plans", "promise"}
    for i in places(s, r, lambda i: s[i].low in ("make", "made") and any(x.low in thing for x in s[i + 1:i + 4])):
        return change(s, i, {"make": "do", "made": "did"}[s[i].low], f"REPL:{s[i].low}")


def adverb(s, r):  # he speaks good, drive careful
    for i in places(s, r, lambda i: s[i].tag == "RB" and s[i].dep == "advmod" and i and (s[i].low == "well" and s[i - 1].w.isalpha() or s[i].low.endswith("ly"))):
        if s[i].low == "well":
            return change(s, i, "good", "REPL:well")
        if s[i].low in ("only", "really", "early", "probably", "finally", "usually", "nearly", "hardly", "simply", "family") or len(s[i].w) < 6 or s[i].low.endswith(("ily", "bly")):
            continue
        return change(s, i, s[i].low[:-2], "FORM:ly")


# --- A1 ---

def it_for_there(s, r):  # it is a bank near my house
    for i in places(s, r, lambda i: s[i].tag == "EX" and i + 1 < len(s) and s[i + 1].low in BE):
        if len(s) > 6 or s[i + 1].low in ("are", "were"):
            return change(s, i, "it", "REPL:there")


def no_it(s, r):  # is hot today
    if s[-1].w == "?":
        return False
    for i in places(s, r, lambda i: s[i].low == "it" and i + 2 < len(s) and s[i + 1].low in ("is", "was") and s[i + 2].tag in ("JJ", "VBG", "RB", "CD", "DT", "NN")):
        if i == 0 or s[i - 1].w in ",." or s[i - 1].tag in ("IN", "CC", "VBP", "VB"):
            return remove(s, i, "INS:it")


def some_any(s, r):  # I don't have some milk, there isn't no sugar
    def left(i):
        return " ".join(x.w for x in s[:i])
    for i in places(s, r, lambda i: s[i].low in ("some", "any") and s[i].tag == "DT"):
        negative = NOT.search(left(i))
        if s[i].low == "any" and negative:
            return change(s, i, r.choice(["some", "some", "no"]), "REPL:any")
        if s[i].low == "some" and not negative and s[-1].w != "?" and not re.search(r"\bif\b", left(i), re.I):
            return change(s, i, "any", "REPL:some")


def my_mine(s, r):  # this book is my
    for i in places(s, r, lambda i: s[i].low in OWN and (not i or s[i - 1].tag not in ("DT", "JJ", "PRP$"))):
        return change(s, i, OWN[s[i].low], f"REPL:{s[i].low}")


def this_these(s, r):  # this shoes, these is my keys
    swap = {"this": "these", "these": "this", "that": "those", "those": "that"}

    def test(i):
        if s[i].low not in swap or s[i].tag != "DT" or i + 1 >= len(s):
            return False
        n = s[i + 1]
        return n.tag in ("NN", "NNS") or n.low in BE or n.tag == "JJ" and i + 2 < len(s) and s[i + 2].tag in ("NN", "NNS")
    for i in places(s, r, test):
        return change(s, i, swap[s[i].low], f"REPL:{s[i].low}")


def no_own(s, r):  # my brother car
    for i in places(s, r, lambda i: s[i].tag == "NN$" and s[i].low.endswith("'s") and i + 1 < len(s) and s[i + 1].w.isalpha()):
        return change(s, i, s[i].w[:-2], "FORM:pos")


# --- A1, module 1: the present

def be_after_subject(s, r):  # where your brother is?
    if s[-1].w != "?":
        return False

    def subject(i):
        for j in range(i + 1, len(s) - 1):
            if s[j].dep in ("nsubj", "nsubjpass") and s[j].low not in SUBJECT and (s[j].head is s[i] or s[j].head is s[i].head):
                return j
        return -1

    def test(i):
        j = subject(i) if s[i].low in BE and i <= 3 else -1
        return j > 0 and s[j + 1].tag not in ("WP", "WDT", "CC", "POS") and s[j + 1].head is not s[j] and free(s, *range(i, j + 1))
    for i in places(s, r, test):
        j, be = subject(i), s[i]
        del s[i]
        if i == 0:
            s[0].w = cap("X", s[0].w)
        s[i].label = f"INS:{be.low}"
        s.insert(j, Item(be.low, "be", be.tag, "", None, "DEL"))
        return True


def not_first(s, r):  # I not am tired
    for i in places(s, r, lambda i: i and s[i].low in BE and i + 2 < len(s) and s[i + 1].low == "not" and s[i - 1].tag in ("PRP", "NN", "NNS", "NNP")):
        s[i], s[i + 1] = s[i + 1], s[i]
        s[i].label = "SWAP"
        if r.random() < .35:
            s[i].w = "no"  # no is old: first the place, then the word
        return True


def no_for_not(s, r):  # he is no old
    for i in places(s, r, lambda i: i and s[i].low == "not" and s[i - 1].low in BE and i + 1 < len(s) and s[i + 1].tag in ("JJ", "VBG", "IN", "PRP$", "RB")):
        return change(s, i, "no", "REPL:not")


def often_after(s, r):  # I go always to bed late
    for i in places(s, r, lambda i: s[i].low in OFTEN and i and i + 2 < len(s) and verb(s[i + 1]) and s[i + 1].tag in ("VBP", "VBZ", "VBD") and s[i + 2].w.isalpha()):
        if free(s, i, i + 1):
            s[i], s[i + 1] = s[i + 1], s[i]
            s[i].label = "SWAP"
            return True


def be_for_do(s, r):  # are you like football? I am not like tea
    routine = ROUTINE.search(text(s))

    def test(i):
        v = s[i].head
        return s[i].low in ("do", "does", "don't", "doesn't") and v in s[i + 1:] and v.tag == "VB" and verb(v) and i and "n't" in s[i].low \
            and (v.lemma in STATIVE or routine) or s[i].low in ("do", "does") and v in s[i + 2:] and s[-1].w == "?" and v.tag == "VB" and verb(v) and v.lemma in STATIVE
    for i in places(s, r, test):
        right, v = s[i].low, s[i].head
        who = s[i - 1] if "n't" in right else s[i + 1]
        be = "is" if right.startswith("does") else "am" if who.low == "i" else "are"
        if r.random() < .4:
            change(s, s.index(v), inflect(v.lemma, "VBG"), "FORM:base")
        if "n't" not in right:
            return change(s, i, be, f"REPL:{right}")
        if be == "am" or r.random() < .4:
            change(s, i, be, f"REPL:{right}")
            return add(s, i + 1, "not")
        return change(s, i, be + "n't", f"REPL:{right}")


def do_for_be(s, r):  # does she married? do you working? I don't watching
    def test(i):
        if s[i].low not in ("am", "is", "are", "isn't", "aren't") or i + 2 >= len(s):
            return False
        if s[-1].w == "?":
            return i <= 3 and s[i + 1].tag in ("PRP", "NNP") and s[i + 2].tag in ("VBG", "JJ", "VBN", "IN") and "n't" not in s[i].low
        n = s[i + 2] if s[i + 1].low == "not" else s[i + 1]
        return i and (s[i + 1].low == "not" or "n't" in s[i].low) and n.tag in ("VBG", "JJ")
    for i in places(s, r, test):
        right = s[i].low
        do = "does" if right.startswith("is") else "do"
        if s[-1].w == "?":
            return change(s, i, do, f"REPL:{right}")
        if "n't" in right:
            return change(s, i, do + "n't", f"REPL:{right}")
        return free(s, i, i + 1, i + 2) and change(s, i, do + "n't", f"REPL:{right}") and remove(s, i + 1, "INS:not")


def do_now(s, r):  # what do you do now?
    if s[-1].w != "?" or not NOW.search(text(s)):
        return False
    for i in places(s, r, lambda i: s[i].low in ("am", "is", "are") and s[i].head in s[i + 2:] and s[i].head.tag == "VBG" and free(s, s.index(s[i].head))):
        v, right = s[i].head, s[i].low
        return change(s, s.index(v), v.lemma, "FORM:ing") and change(s, i, "does" if right == "is" else "do", f"REPL:{right}")


def havent_a(s, r):  # she hasn't a bicycle
    for i in places(s, r, lambda i: s[i].low in ("don't", "doesn't") and i and i + 2 < len(s) and s[i + 1].low == "have" and s[i + 2].tag in ("DT", "NN", "NNS", "CD", "JJ")):
        if free(s, i, i + 1, i + 2):
            right = s[i].low
            return change(s, i, "hasn't" if right == "doesn't" else "haven't", f"REPL:{right}") and remove(s, i + 1, "INS:have")


def short_be(s, r):  # it raining now (it's)
    be = {"'m": "am", "'s": "is", "'re": "are"}

    def test(i):
        a, _, b = s[i].low.partition("'")
        return a in SUBJECT and "'" + b in be and i + 1 < len(s) and s[i + 1].tag in ("VBG", "JJ", "DT", "IN", "PRP$") and s[i + 1].w.isalpha()
    for i in places(s, r, test):
        if free(s, i, i + 1):
            a, _, b = s[i].w.partition("'")
            s[i].w, s[i + 1].label = a, "INS:" + be["'" + b.lower()]
            return True


def simple_for_now(s, r):  # it rains now
    if not NOW.search(" ".join(x.w for x in s)) or s[-1].w == "?":
        return False
    for i in places(s, r, lambda i: i > 1 and s[i].tag == "VBG" and verb(s[i]) and s[i - 1].low in ("am", "is", "are") and free(s, i - 1)):
        third = s[i - 1].low == "is"
        # Two things to do on one word: the verb gets -ing here, and "is" comes when the sentence is read again
        change(s, i, inflect(s[i].lemma, "VBZ") if third else s[i].lemma, "FORM:ing")
        del s[i - 1]
        return True


def ing_for_simple(s, r):  # I am understanding you, I am going to work every day, I'm having two sisters
    routine = re.search(r"\b(every (day|week|month|year|morning|evening|night)|on \w+days|twice a week|at weekends)\b", " ".join(x.w for x in s), re.I)

    def test(i):
        if not i or s[i].tag not in ("VBP", "VBZ") or not free(s, i, i - 1) or s[i - 1].tag not in ("PRP", "NN", "NNS", "NNP"):
            return False
        if s[i].lemma == "have":
            return s[i].dep == "ROOT" and i + 1 < len(s) and s[i + 1].tag in ("DT", "CD", "PRP$", "JJ") and not \
                {"breakfast", "lunch", "dinner", "supper", "party", "fun", "time", "shower", "bath", "drink", "look", "coffee"} & {x.low for x in s[i:i + 5]}
        return verb(s[i]) and (s[i].lemma in STATIVE or routine)

    def negative(i):
        return i > 1 and s[i].tag == "VB" and s[i].lemma in STATIVE - {"have"} and s[i - 1].low in ("don't", "doesn't") \
            and s[i - 2].tag in ("PRP", "NN", "NNS", "NNP") and free(s, i, i - 1)
    for i in places(s, r, lambda i: test(i) or negative(i)):
        neg = negative(i)
        who = s[i - 2 if neg else i - 1]
        third = s[i].tag == "VBZ" or neg and s[i - 1].low == "doesn't"
        be = "am" if who.low == "i" else "is" if third else "are"
        if s[i].lemma == "have":
            change(s, i, "having", f"REPL:{s[i].low}")
        elif not change(s, i, inflect(s[i].lemma, "VBG"), "FORM:s" if third and not neg else "FORM:base"):
            return False
        if neg:
            change(s, i - 1, be, f"REPL:{s[i - 1].low}")
            return add(s, i, "not")
        return add(s, i, be)


def ing_with_often(s, r):  # he is usually going to work by bus
    for i in places(s, r, lambda i: i > 1 and s[i - 1].low in ("usually", "often", "sometimes", "never") and s[i].tag in ("VBP", "VBZ") and verb(s[i])
                    and s[i - 2].tag in ("PRP", "NN", "NNS", "NNP") and free(s, i - 1, i - 2)):
        third = s[i].tag == "VBZ"
        be = "am" if s[i - 2].low == "i" else "is" if third else "are"
        return change(s, i, inflect(s[i].lemma, "VBG"), "FORM:s" if third else "FORM:base") and add(s, i if r.random() < .25 else i - 1, be)


def not_simple_now(s, r):  # he doesn't work now, he is on holiday
    if not NOW.search(text(s)) or s[-1].w == "?":
        return False
    for i in places(s, r, lambda i: i and s[i].low in ("isn't", "aren't") and i + 1 < len(s) and s[i + 1].tag == "VBG" and verb(s[i + 1]) and s[i + 1].lemma != "work" and free(s, i + 1)):  # "it doesn't work now" is right
        right = s[i].low
        return change(s, i + 1, s[i + 1].lemma, "FORM:ing") and change(s, i, "doesn't" if right == "isn't" else "don't", f"REPL:{right}")


# --- the same sentence with a word that says when: the collection has few of them

OTHER_TIME = re.compile(r"\b(now|moment|today|tonight|tomorrow|yesterday|soon|later|next|last|ago|this (week|month|year|morning|evening)|every|always|usually|often|never|"
                        r"sometimes|once|twice|when|while|if|until|since|before|after|already|still|just|ever|again|\w+days?|in \d+)\b", re.I)
NOT_DAILY = STATIVE | set("think see hear feel agree say look hold forget choose find lose stay stop".split())
SEEN = ["Look", "Listen", "Be careful", "Quiet", "Look"]


def with_time(s, r):
    """Puts "now" with something that is going on, "every day" with something that is done. → now, always or None."""
    if s[-1].w not in ".?" or len(s) > 11 or any(x.w in ",;:" for x in s) or OTHER_TIME.search(text(s)):
        return None
    root = next((x for x in s if x.dep == "ROOT"), None)
    if not root or not verb(root) or s[0].low == "why" and "n't" in s[1].low:  # why don't you come: an offer
        return None
    i = s.index(root)
    if root.tag == "VBG" and any(x.low in ("am", "is", "are", "isn't", "aren't") and x.head is root for x in s[:i]):
        if root.lemma == "go" and s[i + 1].low == "to" and s[i + 2:] and s[i + 2].tag == "VB":
            return None  # "going to buy" is about the future
        if s[-1].w == "." and s[0].low not in ("i", "we", "you") and r.random() < .35:
            s[:0] = [Item(x, x.lower(), "UH") for x in r.choice(SEEN).split()] + [Item("!", "!", ".")]
        else:
            s[-1:-1] = [Item(x, x, "RB") for x in r.choice(["now", "now", "at the moment", "right now"]).split()]
        return "now"
    if root.lemma not in ACTION - NOT_DAILY:
        return None
    asked = s[-1].w == "?"
    if root.tag in ("VBP", "VBZ") and not asked and i and s[i - 1].tag in ("PRP", "NN", "NNS", "NNP") or \
            root.tag == "VB" and any(x.low in ("do", "does", "don't", "doesn't") and x.head is root for x in s[1 if not asked else 0:i]):
        if root.tag != "VB" and r.random() < .5:
            s.insert(i, Item(r.choice(["usually", "usually", "often", "sometimes", "never"]), "usually", "RB"))
        else:
            s[-1:-1] = [Item(x, x, "RB") for x in r.choice(["every day", "every day", "every week", "every morning", "every evening", "on Sundays", "on Mondays", "twice a week", "at weekends"]).split()]
        return "always"
    return None


TENSE = {"now": {simple_for_now: 5, do_now: 5, not_simple_now: 4, no_ing: 2, no_be: 1, short_be: 1}, "always": {ing_for_simple: 5, ing_with_often: 5, be_for_do: 4, extra_be: 1, no_s: 1}}


def spoil_time(s, r, when):
    """One mistake of tense. Returns its name or None."""
    pool = dict(TENSE[when])
    while pool:
        f = r.choices(list(pool), list(pool.values()))[0]
        del pool[f]
        if f(s, r):
            return "8:" + f.__name__


# --- the other topics of A1

def there_for_it(s, r):  # there is late, there is far from here
    for i in places(s, r, lambda i: s[i].low == "it" and i + 2 < len(s) and s[i + 1].low in BE and s[i + 2].tag in ("JJ", "CD", "RB", "NNP", "VBG", "TO")):
        if i == 0 or s[i - 1].w in ",." or s[i - 1].tag in ("IN", "CC"):
            return change(s, i, "there", "REPL:it")


def a_best(s, r):  # a best student, best student
    for i in places(s, r, lambda i: s[i].low == "the" and i + 2 < len(s) and s[i + 1].tag in ("JJS", "RBS")):
        return change(s, i, "a", "REPL:the") if r.random() < .5 else remove(s, i, "INS:the")


BARE = set("school work home bed church university breakfast lunch dinner supper football tennis basketball chess".split())


def the_school(s, r):  # I go to the school by bus, we have the lunch at one
    def test(i):
        return i and s[i].low in BARE and s[i].tag in ("NN", "RB") and (s[i - 1].low in ("to", "at", "in", "after", "before") or s[i - 1].lemma in ("have", "eat", "play", "go", "cook")) \
            and (i + 1 >= len(s) or s[i + 1].tag not in ("NN", "NNS", "NN$"))
    for i in places(s, r, test):
        return add(s, i, "a" if s[i].low in ("breakfast", "lunch", "dinner", "supper") and r.random() < .6 else "the")


def no_the(s, r):  # close door, please
    for i in places(s, r, lambda i: s[i].low == "the" and s[i].tag == "DT" and i + 1 < len(s) and s[i + 1].tag == "NN" and s[i + 1].low not in UNCOUNTABLE | BARE):
        return remove(s, i, "INS:the")


def mine_book(s, r):  # this is mine book, yours car
    own = {"my": "mine", "your": "yours", "her": "hers", "our": "ours", "their": "theirs"}
    for i in places(s, r, lambda i: s[i].tag == "PRP$" and s[i].low in own):
        return change(s, i, own[s[i].low], f"REPL:{s[i].low}")


def she_parents(s, r):  # with she parents, what is you name
    own = {"my": ["me", "i"], "your": ["you"], "her": ["she"], "our": ["we", "us"], "their": ["they", "them"]}
    for i in places(s, r, lambda i: s[i].tag == "PRP$" and s[i].low in own and i + 1 < len(s) and s[i + 1].tag in ("NN", "NNS")):
        return change(s, i, r.choice(own[s[i].low]), f"REPL:{s[i].low}")


def these_book(s, r):  # I like these picture
    for i in places(s, r, lambda i: i and s[i].tag == "NNS" and s[i].lemma != s[i].low and s[i - 1].low in ("these", "those", "all", "some", "any", "many", "my", "his", "our")
                    and (s[i - 1].low in ("these", "those", "many") or i + 1 < len(s) and s[i + 1].low in ("are", "were", "have", "do"))):
        return change(s, i, s[i].lemma, "FORM:pl")


def there_number(s, r):  # there is five people, are there a bank
    swap = {"is": "are", "are": "is"}
    for i in places(s, r, lambda i: s[i].low in swap and (i and s[i - 1].tag == "EX" or i + 1 < len(s) and s[i + 1].tag == "EX")):
        return change(s, i, swap[s[i].low], f"REPL:{s[i].low}")


def never_is(s, r):  # Rauf never is late
    for i in places(s, r, lambda i: s[i].low in OFTEN and i > 1 and s[i - 1].low in ("am", "is", "are") and s[i - 2].tag in ("PRP", "NN", "NNS", "NNP") and free(s, i - 1)):
        s[i], s[i - 1] = s[i - 1], s[i]
        s[i - 1].label = "SWAP"
        return True


A1 = {never_is: 60, a_an: 4, no_article: 5, no_the: 2, extra_article: 4, a_best: 150, the_school: 150, it_for_there: 80, there_for_it: 80, no_it: 10, there_number: 80, no_be: 1,
      this_these: 25, these_book: 100, no_own: 12, my_mine: 150, mine_book: 5, she_parents: 4, some_any: 40, no_plural: 40, wrong_plural: 30, extra_plural: 8, many_much: 60}


def spoil_a1(s, r):
    """One mistake from the other topics of A1. Returns its name or None."""
    pool = dict(A1)
    while pool:
        f = r.choices(list(pool), list(pool.values()))[0]
        del pool[f]
        if f(s, r):
            return "A1:" + f.__name__


def does_has(s, r):  # does he has a car
    for i in places(s, r, lambda i: s[i].low == "have" and s[i].tag == "VB" and s[helper(s, i)].low in ("does", "doesn't", "did", "didn't")):
        return change(s, i, "has" if s[helper(s, i)].low.startswith("does") else "had", "REPL:have")


# How readily each is tried. Those that few sentences allow come first,
# otherwise the common ones would crowd them out.
MISTAKES = {no_s: 10, extra_s: 5, present_for_past: 40, regular_past: 4, after_helper: 4, be_number: 3, extra_be: 9, no_be: 7, a_an: 5,
            no_article: 5, extra_article: 6, no_plural: 40, wrong_plural: 12, extra_plural: 5, many_much: 60, more_taller: 40,
            than_from: 30, no_prep: 14, extra_prep: 6, wrong_prep: 50, since_for: 80, no_ing: 16, perfect: 20, perfect_with_past: 60,
            question_order: 8, no_do: 12, negative: 4, pronoun: 2, relative: 50, say_tell: 15, make_do: 80, adverb: 10,
            it_for_there: 25, no_it: 30, some_any: 25, my_mine: 120, this_these: 9, no_own: 8,
            be_after_subject: 25, not_first: 60, short_be: 6, simple_for_now: 150, ing_for_simple: 8, ing_with_often: 40, not_simple_now: 100, does_has: 40,
            no_for_not: 40, often_after: 25, be_for_do: 12, do_for_be: 14, do_now: 150, havent_a: 60}


def spoil(s, rnd, count):
    """Makes up to `count` mistakes. Returns their names."""
    names, pool = [], list(MISTAKES)
    while pool and len(names) < count:
        f = rnd.choices(pool, [MISTAKES[x] for x in pool])[0]
        pool.remove(f)
        if f(s, rnd):
            names.append(f.__name__)
    return names
