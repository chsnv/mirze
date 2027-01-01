"""Labels → the corrected sentence, and the rule that each correction teaches."""
import re

from .tables import table
from .words import BE, DAYS, DO, MONTHS, OFTEN, OWN, PREPS, STATIVE, SUBJECT, VERBS, join, vowel_sound

_forms = None
_small = None
LITTLE = {"just", "already", "never", "ever"}
MOVES = {*BE, "do", "does", "did", "have", "has", "will", "can", "could", "must", "should", "would"}
MODAL = {"can", "could", "must", "should", "might", "would"}


def forms():
    global _forms
    if _forms is None:
        _forms = table("forms.json")
        for v, (past, third) in VERBS.items():
            if v in _forms["verbs"]:
                s, _, _, ing = _forms["verbs"][v]
                _forms["verbs"][v] = [s, past, third, ing]
                for x in (past, third):
                    if x != v:
                        _forms["base"].setdefault(x, v)
    return _forms


def plural(w):
    if w in ("people", "peoples"):
        return "people"
    if w in forms()["plurals"]:
        return forms()["plurals"][w]
    if re.search(r"[^aeiou]y$", w):
        return w[:-1] + "ies"
    return w + ("es" if re.search(r"(s|x|z|ch|sh)$", w) else "s")


def singular(w):
    if w == "people":
        return "person"
    for one, many in forms()["plurals"].items():
        if w in (many, one + "s", many + "s"):
            return one
    if w.endswith("ies") and len(w) > 4 and w not in ("movies", "cookies", "zombies"):
        return w[:-3] + "y"
    if re.search(r"(ss|x|z|ch|sh)es$", w):
        return w[:-2]
    return w[:-1] if w.endswith("s") and not w.endswith("ss") else w


# These three are not in the table of verbs
HELPING = {"do": ("does", "did", "done", "doing"), "have": ("has", "had", "had", "having"), "be": ("is", "was", "been", "being")}
HELPING_BASE = {x: b for b, f in HELPING.items() for x in (b, *f)}


def compare(w, best):
    """tall → taller, the tallest"""
    if w in ("good", "bad", "far"):
        return {"good": ("better", "best"), "bad": ("worse", "worst"), "far": ("further", "furthest")}[w][best]
    if re.search(r"[^aeiou]y$", w):
        w = w[:-1] + "i"
    elif re.search(r"[^aeiou][aeiou][^aeiouwxy]$", w) and len(w) < 5:
        w += w[-1]
    return w + ("est" if best else "er")[w.endswith("e"):]


def form(word, kind):
    w = word.lower()
    if kind in ("er", "est"):
        return compare(w, kind == "est")
    if kind == "pos":
        return word + "'s"
    if kind == "pl":
        return "people" if w == "peoples" else plural(singular(w))
    if kind == "sg":
        return singular(w)
    if kind == "ly":
        return w[:-1] + "ily" if w.endswith("y") else w + "ly"
    if w in HELPING_BASE:
        b = HELPING_BASE[w]
        return b if kind == "base" else HELPING[b][["s", "ed", "en", "ing"].index(kind)]
    known = forms()
    base = w if w in known["verbs"] else known["base"].get(w) or unknown_base(w) if kind == "base" else known["base"].get(w, w)
    if kind in ("ed", "en") and base not in known["verbs"] and w.endswith("ed"):
        base = unknown_base(w)  # "arised": the ending is there already
    if kind == "base":
        return base
    f = forms()["verbs"].get(base)
    n = ["s", "ed", "en", "ing"].index(kind)
    return f[n] if f else regular(base)[n]


def regular(w):
    """A verb that is not in the table: the ordinary endings."""
    if re.search(r"[^aeiou]y$", w):
        return w[:-1] + "ies", w[:-1] + "ied", w[:-1] + "ied", w + "ing"
    if w.endswith("e"):
        return w + "s", w + "d", w + "d", (w if w.endswith("ee") else w[:-1]) + "ing"
    return w + ("es" if re.search(r"(s|x|z|ch|sh|o)$", w) else "s"), w + "ed", w + "ed", w + "ing"


def unknown_base(w):
    """The same the other way: takes the ending off a verb that is not in the table."""
    for end, new in (("ies", "y"), ("ied", "y"), ("sses", "ss"), ("ches", "ch"), ("shes", "sh"), ("xes", "x"),
                     ("ing", ""), ("ed", ""), ("s", "")):
        if w.endswith(end) and len(w) - len(end) > 2 and not w.endswith("ss"):
            stem = w[:-len(end)] + new
            return stem if stem in forms()["verbs"] or stem + "e" not in forms()["verbs"] else stem + "e"
    return w


def small(words):
    """May the first word lose its capital when another one goes before it? Tom and the United States keep theirs."""
    global _small
    if _small is None:
        try:
            _small = set(table("small.json"))
        except FileNotFoundError:  # it is made after the lessons, with the model
            _small = ()
    return (not _small or words[0].lower() in _small) and not (len(words) > 1 and words[1][:1].isupper() and words[1] != "I" and words[1].lower() not in ("i'm", "i've", "i'll", "i'd"))


def fix(words, labels):
    """→ (corrected words, [(place, wrong, right, rule)])"""
    out, notes, i = [], [], 0
    while i < len(words):
        w, l = words[i], labels[i]
        kind, _, x = l.partition(":")
        if kind == "KEEP":
            out.append(w)
        elif kind == "SWAP" and i + 1 < len(words):
            out += [words[i + 1], w]
            notes.append((i, f"{w} {words[i + 1]}", f"{words[i + 1]} {w}", "not-yeri" if w.lower() in ("not", "no") else "zerf-yeri" if words[i + 1].lower() in OFTEN | LITTLE or w.lower() in LITTLE else "sual-sirasi"))
            i += 1
        elif kind != "SWAP":
            new = {"DEL": "", "INS": f"{x} {w}", "REPL": x, "FORM": form(w, x) if kind == "FORM" else "", "TO": "to " + form(w, "base") if kind == "TO" else ""}[kind]
            if new.lower() != w.lower():
                out += new.split()
                why = rule(words, i, l)
                after = words[i + 1].lower() if i + 1 < len(words) else ""
                if kind == "DEL" and w.lower() in BE + ["not"] and after.endswith("ing") and labels[i + 1] != "KEEP":
                    stative = after == "having" or forms()["base"].get(after) in STATIVE
                    why = "hal-felleri" if stative else "indiki-sade"
                notes.append((i, w, new, why))
            else:
                out.append(w)
        else:
            out.append(w)
        i += 1
    out = ["I" if x == "i" else x for x in out]
    if out and words[0][:1].isupper():
        out = [x.lower() if k and x != "I" and k < 3 and x == words[0] and not x.isupper() and labels[0] != "KEEP" and small(words) else x for k, x in enumerate(out)]
        out[0] = out[0][:1].upper() + out[0][1:]
    return out, one_move(words, notes)


def one_move(words, notes):
    """"Where your brother is?": the same word put in and taken out is one mistake, of order."""
    low = [w.lower() for w in words]
    so = bool({"so", "neither", "nor"} & set(low))
    if words[-1:] != ["?"] and not so:
        return notes
    for a in notes:
        for b in notes:
            be = b[1].lower()
            if be in MOVES and not b[2] and a[2].lower() == f"{be} {a[1]}".lower():
                moved = (a[0], " ".join(words[a[0]:b[0] + 1]), " ".join([be] + words[a[0]:b[0]]), "sual-sirasi" if words[-1] == "?" else "so-neither")
                return [moved if n is a else n for n in notes if n is not b]
    return notes


def wave3(low, i, kind, x):
    """Modules 7, 8, 9: the rule, or None."""
    w, prev, nxt = low[i], low[i - 1] if i else "", low[i + 1] if i + 1 < len(low) else ""
    bare = {"can't": "can"}.get(x, x.removesuffix("n't"))
    helpers = set(BE) | {"do", "does", "did", "have", "has", "can", "will"}
    if kind == "REPL":
        if low[-1:] == ["?"] and len(low) > 5 and low[-4] == "," and i == len(low) - 3:
            return "sual-sonlugu"
        if x in ("too", "either"):
            return "too-either"
        if x in ("so", "neither") or prev in ("so", "neither", "nor") and x in helpers:
            return "so-neither"
        if i > 2 and low[i - 2] == "," and low[i - 3] in ("yes", "no") and low[i + 1:i + 2] in ([], ["."], ["!"], ["not"]):
            return "qisa-cavab"
        if x == "had to" or x in ("don't", "doesn't", "didn't") and w in ("haven't", "hasn't", "hadn't") and nxt == "to":
            return "have-to"
        if x in ("could", "couldn't") and w in ("can", "can't"):
            return "could"
        if bare in MODAL:
            return "modal-do" if w.removesuffix("n't") in ("do", "does", "did") else "modaldan-sonra"
        if x == "let's" or x == "don't" and i == 0 and low[-1:] != ["?"] or x == "not" and prev == "let's":
            return "emr"
        if x == "be" and "there" in low[:i]:
            return "there-it"
    if kind == "INS":
        if x == "have" and w == "to" or x == "to" and prev in ("have", "has", "had"):
            return "have-to"
        if x in MODAL:
            return "sual-sirasi"
        if x == "to" and prev == "like" and any(y == "would" or y.endswith("'d") for y in low[:i]):
            return "would-like"
        if x == "to" and prev == "used":
            return "used-to"
        if x == "to" and i > 1 and (low[0] == "it's" or low[:1] == ["it"] and low[1] in ("is", "was", "will")) and i < 6:
            return "it-to"
        if x == "there" or x == "be" and "there" in low[:i]:
            return "there-it"
    if kind == "DEL" and w in MODAL and ({"do", "does", "don't", "doesn't", "didn't"} & set(low[max(0, i - 3):i])):
        return "modal-do"
    if kind == "DEL" and w == "be" and {"will", "won't"} & set(low[max(0, i - 3):i]):
        return "gelecek-will"
    if kind == "SWAP" and prev in ("so", "neither", "nor"):
        return "so-neither"
    if kind == "FORM" and (w == "use" and x == "ed" and nxt == "to" or low[max(0, i - 2):i] == ["used", "to"]) or kind == "DEL" and w in BE and nxt == "used":
        return "used-to"
    if prev == "let's" and (kind == "FORM" or kind == "DEL" and w == "to") or kind == "DEL" and w == "to" and low[:i] == ["don't"]:
        return "emr"
    return None


ASKING = {"know", "knows", "knew", "remember", "wonder", "sure", "idea", "understand", "see"}
QUESTION = {"where", "what", "why", "who", "when", "how", "which", "if", "whether"}
OBJECT = {"me", "him", "her", "us", "them", "you"}


def wave4(low, i, kind, x):
    """Modules 10, 11, 12: the rule, or None."""
    w, prev, nxt = low[i], low[i - 1] if i else "", low[i + 1] if i + 1 < len(low) else ""
    asks = low[-1:] == ["?"]
    told = next((k for k in range(i - 1, -1, -1) if low[k] in ("told", "tell", "asked", "ask", "want", "wants", "wanted", "advised", "let", "lets", "made", "make", "makes", "tells", "asks")), None)
    if inside(low, i) and (kind == "SWAP" or kind == "INS" and x in MOVES or kind == "DEL" and w in MOVES | {"that"} or kind == "REPL" and x == "if" or kind == "FORM" and {"do", "does", "did"} & set(low[max(0, i - 4):i])):
        return "dolayi-sual"
    if "how" in low[:1] and low[1:2] == ["long"] or any(y in ("take", "takes", "took") for y in low) and "it" in low[:3] + [x]:
        if kind == "DEL" and w in ("time", "to") or x == "it" or x == "to" and w == "for" or x == "base" and low[i - 1] == "for":
            return "it-takes"
    if x in ("what", "how") and kind == "REPL":
        return "what-how"
    if asks and i == len(low) - 1 and kind == "INS":
        return "sual-onsoz"
    if asks and low[0] in ("who", "what") and i in (1, 2) and (kind == "DEL" and w in ("do", "does", "did") or kind == "FORM" and (i == 1 or low[1] in ("do", "does", "did"))):
        return "who-sual"
    if x == "not to" or x == "to" and prev == "not":
        return "not-to"
    if kind == "DEL" and w == "to" and prev in {"told", "tell", "asked", "said"} or kind == "REPL" and x in ("say", "said", "says", "tell", "told"):
        return "say-tell"
    if told is not None and i - told <= 4:
        if low[told] in ("let", "lets", "made", "make", "makes"):
            if kind == "DEL" and w == "to" or kind == "FORM" and x == "base":
                return "let-make"
        elif kind == "TO" and i > told + 1 or x == "to" and kind == "INS" and i > told + 1 or kind == "DEL" and w == "that" and low[told].startswith("want") or low[told].startswith("want") and i - told <= 2 and x in OBJECT:
            return "isteyirem-ki"
    if kind == "TO" or kind == "INS" and x == "to" and prev in ("want", "wants", "wanted", "decided", "hope", "hopes", "hoped", "promised", "learn", "learned", "plan", "planned", "forgot", "refused", "offered", "need", "needs", "expect"):
        return "to-feli"
    if kind == "FORM" and x == "ing" and prev in ("to", "without", "at", "in", "of", "about", "before", "after", "for") or kind == "DEL" and w == "to" and prev in ("enjoy", "enjoyed", "enjoys", "finish", "finished", "mind", "suggest", "suggested", "avoid", "keep", "without", "at", "in", "of", "about"):
        return "ing-forma"
    if x == "to" and w == "for" or kind == "DEL" and w == "for" and nxt == "to" or kind == "FORM" and x == "base" and prev == "for":
        return "meqsed"
    if kind == "REPL" and {"said", "told"} & set(low[:i]) and (w, x) in {("is", "was"), ("are", "were"), ("am", "was"), ("will", "would"), ("can", "could"), ("can't", "couldn't"), ("won't", "wouldn't")}:
        return "basqasinin-sozu"
    return None


HAVING = {"breakfast", "lunch", "dinner", "supper", "shower", "bath", "party", "rest", "chat", "time", "fun", "dream", "nightmare", "conversation", "argument", "baby"}


def wave5(low, i, kind, x):
    """Modules 13, 14, 15: the rule, or None."""
    w, prev, nxt = low[i], low[i - 1] if i else "", low[i + 1] if i + 1 < len(low) else ""
    went = prev in ("go", "goes", "went", "going", "gone", "get", "got", "gets", "come", "came", "walk", "walked")
    if kind == "REPL":
        if x in ("do", "does", "did", "doing", "done") and w in ("make", "makes", "made", "making"):
            return "do-sey"
        if x in ("have", "has", "had", "having") and (w in ("do", "does", "did", "doing", "done", "see", "sees", "saw") or w[:2] in ("ma", "ta", "to")) and HAVING & set(low[i + 1:i + 5]):
            return "have-sey"
        if x in ("take", "takes", "took", "taking", "taken"):
            return "take-photo"
        if x in ("make", "makes", "made", "making") and w in ("do", "does", "did", "doing", "done"):
            return "make-do"
        if x.endswith(("self", "selves")):
            return "ozum"
        if x in ("for", "on") and went and w in ("to", "for", "on"):
            return "go-for"
        if x in ("a", "an") and w == "in":
            return "a-per"
    if kind == "DEL":
        if w in ("to", "for") and went and (nxt in ("home", "here", "there") or nxt.endswith("ing")):
            return "go-home"
        if w.endswith(("self", "selves")) and prev in ("feel", "feels", "felt", "feeling"):
            return "feel"
    return None


def inside(low, i):
    """Is word i in a question that stands inside another sentence: I don't know where ...?"""
    for k in range(i, 0, -1):
        if low[k] in QUESTION or low[k] == "that" and low[k + 1:k + 2] and low[k + 1] in QUESTION:
            return low[k - 1] in ASKING or k > 1 and low[k - 2] in ("tell", "told", "ask", "asked", "show") and low[k - 1] in OBJECT or low[k - 1] == "that"
    return low[i] in ("do", "does", "did") and low[i - 1] in ASKING or low[i] == "that" and low[i + 1:i + 2] and low[i + 1] in QUESTION


def rule(words, i, label):
    """Which rule of rules/az.yaml explains this correction."""
    kind, _, x = label.partition(":")
    low = [w.lower() for w in words]
    w = low[i]
    left = low[max(0, i - 3):i]
    prev = low[i - 1] if i else ""
    nxt = low[i + 1] if i + 1 < len(low) else ""
    new = wave5(low, i, kind, x) or wave4(low, i, kind, x) or wave3(low, i, kind, x)
    if new:
        return new
    be = set(BE) | {"isn't", "aren't", "wasn't", "weren't"}
    if x in DO and w in be or x in be and w in DO or kind == "DEL" and w == "not" or x == "not" and kind == "INS":
        return "be-do"
    if x == "not":
        return "no-not"
    if kind == "DEL" and w == "to" and prev in ("don't", "doesn't", "didn't"):
        return "do-dan-sonra"
    if kind == "DEL" and w == "to" and set(left) & {*"can could will would shall should may might must can't couldn't won't wouldn't shouldn't".split(), "let's"}:
        return "modaldan-sonra"
    if x in ("was", "were") and nxt == "born":
        return "kecmis-zaman"
    third = nxt in forms()["base"] and any(f[2] == nxt for f in [forms()["verbs"][forms()["base"][nxt]]])
    is_third = w in forms()["base"] and forms()["verbs"][forms()["base"][w]][2] == w
    if x == "by":
        return "passiv-by"
    if x == "being" or kind == "REPL" and x in BE and w in ("did", "do", "does", "has", "have", "didn't") and third or kind == "INS" and x in BE and is_third:
        return "passiv"
    if kind == "FORM" and x == "en" and set(left[-2:]) & {*BE, "being", "been", "isn't", "aren't", "wasn't", "weren't"} and not set(left) & {"have", "has"} - ({"have", "has"} if "been" in left else set()):
        return "passiv"
    if x in BE and w in ("have", "has", "had") and ("years" in low or "year" in low) and "old" in low:
        return "yas"
    if x in ("er", "est"):
        return "artiq-more"
    if x == "very much" or kind == "DEL" and w == "very":
        return "soz-sirasi"
    if x in ("will", "won't", "will be", "be able to"):
        return "gelecek-will"
    if (w == "going" or nxt == "going" or low[i + 2:i + 3] == ["going"]) and "to" in low[i:i + 4] or prev == "going" and x == "to" or low[max(0, i - 2):i] == ["going", "to"]:
        return "going-to"
    if x == "a lot of":
        return "a-lot-of"
    if x == "been" or x in ("has", "have") and kind == "INS" and (w == "been" or "since" in low or w in LITTLE):
        return "perfect-forma"
    if x == "ago":
        return "since-for"
    if x == "yet":
        return "zerf-yeri"
    if kind == "INS" and x == "have" or x in DO and w in ("hasn't", "haven't"):
        return "have-inkar"
    if x == "have" and w in ("has", "had") and set(low[:i]) & set(DO):
        return "do-dan-sonra"
    if kind == "FORM":
        if x == "base":
            if set(left) & set(DO) or low[-1] == "?" and w.endswith("s"):
                return "do-dan-sonra"
            if "to" in left[-2:]:
                return "to-dan-sonra"
            if set(left) & set("can could will would should must may might can't couldn't won't wouldn't shouldn't".split()):
                return "modaldan-sonra"
            return "s-artiq" if w.endswith("s") else "indiki-sade"
        return {"s": "he-she-it-s", "ed": "kecmis-zaman", "en": "perfect-forma", "pl": "cem", "sg": "tek", "ly": "zerf", "pos": "yiyelik-s",
                "ing": "indiki-davam" if set(left) & set(BE) or "now" in low else "ing-forma"}[x]
    if kind == "DEL":
        if w in BE:
            return "artiq-be"
        if w in ("a", "an", "the"):
            return "artiq-artikl"
        if w in ("more", "most"):
            return "artiq-more"
        if w in ("have", "has"):
            return "perfect-ve-vaxt"
        return "artiq-onsoz"
    if kind == "INS" and x == "it":
        return "it-lazim"
    if kind == "INS":
        return ("artikl-lazim" if x in ("a", "an", "the") else "be-lazim" if x in BE else "sual-do" if x in DO else "onsoz-lazim")
    if x in ("a", "an") and w in ("a", "an"):
        return "a-an"
    if x in ("many", "much", "few", "little"):
        return "many-much"
    if x == "than":
        return "than"
    if x == "went":
        return "perfect-ve-vaxt"
    if x in ("since", "for") and w in ("since", "for"):
        return "since-for"
    if x in BE or x in ("isn't", "aren't", "wasn't", "weren't"):
        return "be-uygunluq"
    if x in DO:
        return "do-uygunluq"
    if x in ("has", "have", "hasn't", "haven't"):
        return "have-has"
    if x in SUBJECT and "'" in w:
        return "artiq-be"
    if x in ("has", "have") and w == "having":
        return "hal-felleri"
    if x == "there" and w == "it":
        return "there-it"
    if x in ("some", "any"):
        return "some-any"
    if x in OWN:
        return "my-mine"
    if w in ("this", "these", "those", "that") and x in ("this", "these", "those", "that"):
        return "this-these"
    if x in ("who", "which", "that"):
        return "who-which"
    if x in ("say", "said", "tell", "told"):
        return "say-tell"
    if x in ("make", "made"):
        return "make-do"
    if x == "well":
        return "zerf"
    if x in PREPS:
        return "vaxt-onsozu" if nxt in DAYS | MONTHS or re.match(r"\d", nxt) or nxt in ("night", "noon", "the") and w in ("in", "on", "at") else "onsoz"
    return "evezlik"


def show(words):
    return join(words)
