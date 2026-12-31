"""Labels → the corrected sentence, and the rule that each correction teaches."""
import re

from .tables import table
from .words import BE, DAYS, DO, MONTHS, OFTEN, OWN, PREPS, STATIVE, SUBJECT, VERBS, join, vowel_sound

_forms = None
LITTLE = {"just", "already", "never", "ever"}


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
            new = {"DEL": "", "INS": f"{x} {w}", "REPL": x, "FORM": form(w, x) if kind == "FORM" else ""}[kind]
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
        out = [x.lower() if k and x != "I" and k < 3 and x == words[0] and not x.isupper() and labels[0] != "KEEP" else x for k, x in enumerate(out)]
        out[0] = out[0][:1].upper() + out[0][1:]
    return out, one_move(words, notes)


def one_move(words, notes):
    """"Where your brother is?": the same word put in and taken out is one mistake, of order."""
    if words[-1:] != ["?"]:
        return notes
    for a in notes:
        for b in notes:
            be = b[1].lower()
            if be in BE and not b[2] and a[2].lower() == f"{be} {a[1]}".lower():
                moved = (a[0], " ".join(words[a[0]:b[0] + 1]), " ".join([be] + words[a[0]:b[0]]), "sual-sirasi")
                return [moved if n is a else n for n in notes if n is not b]
    return notes


def rule(words, i, label):
    """Which rule of rules/az.yaml explains this correction."""
    kind, _, x = label.partition(":")
    low = [w.lower() for w in words]
    w = low[i]
    left = low[max(0, i - 3):i]
    prev = low[i - 1] if i else ""
    nxt = low[i + 1] if i + 1 < len(low) else ""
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
