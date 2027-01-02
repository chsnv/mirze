"""Spelling of endings: siting → sitting, studyes → studies, dont → don't.

This is plain rule, so no model is needed. The table out/spell.json is made from the
verb forms and from how often each spelling is met in two million sentences:

python -m mirze.spell
"""
import bz2
import collections
import json
import pathlib
import re

from . import tables

FILE = pathlib.Path("out/spell.json")
SHORT = {"dont": "don't", "doesnt": "doesn't", "didnt": "didn't", "isnt": "isn't", "arent": "aren't", "wasnt": "wasn't",
         "werent": "weren't", "cant": "can't", "couldnt": "couldn't", "hasnt": "hasn't", "havent": "haven't", "im": "I'm",
         "haves": "has", "hes": "he's", "shes": "she's", "theyre": "they're", "youre": "you're", "ive": "I've", "thats": "that's", "whats": "what's", "wheres": "where's", "leaded": "led", "flied": "flew", "planed": "planned", "occured": "occurred", "ourself": "ourselves", "theirself": "themselves", "theirselves": "themselves", "themself": "themselves", "hisself": "himself", "meself": "myself", "youself": "yourself", "itsself": "itself", "digged": "dug", "brung": "brought", "brang": "brought", "doed": "did", "haved": "had", "halfs": "halves", "loafs": "loaves", "steald": "stole", "transfered": "transferred", "shinning": "shining",
         # short words, where guessing by letters is not safe
         "tomatos": "tomatoes", "potatos": "potatoes", "bu": "but", "teh": "the", "adn": "and", "wich": "which", "whit": "with", "scool": "school", "shool": "school", "famly": "family", "frend": "friend",
         "becouse": "because", "ussualy": "usually", "usualy": "usually", "togather": "together", "peple": "people", "evry": "every", "planing": "planning", "plaied": "played", "staied": "stayed", "enjoied": "enjoyed", "destroied": "destroyed", "shoping": "shopping"}
# heavyer → heavier, biger → bigger
for _a in "heavy easy happy busy early dirty noisy pretty lucky funny angry hungry healthy lazy tidy windy sunny cloudy friendly lovely ugly dry wealthy crazy tasty spicy salty juicy thirsty sleepy".split():
    SHORT.update({_a + "er": _a[:-1] + "ier", _a + "est": _a[:-1] + "iest"})
for _a in "big hot thin fat wet sad fit slim".split():
    SHORT.update({_a + "er": _a + _a[-1] + "er", _a + "est": _a + _a[-1] + "est"})
# Real words that look like a slip of another one
REAL = set("caned canning planing planed griping gripped robing robed barring baring barred bared stares starred staring starring "
           "scared scarred sloping slopping moping mopping coping copping pining pinning tubing dining dinning wining winning "
           "testes suites denis filing filling filed filled hoping hopping hoped hopped singeing swingeing dyeing studded marred "
           "finned tilling tiling tilled tiled pealing peeling wadding wading curing currying furred lopping loping sniping snipping "
           "striped stripped striping tapping taping tapped taped ratting rating matting mating batting bating canes".split())


ABOUT = re.compile(r"\b(i|it)(?:'m|'s| am| is| was)(?: not|n't)?(?: (?:very|so|too|really|still|always|quite|a bit))? ([a-z]+)")


def wrong_ways(verb, s, ed, en, ing):
    """The usual slips for each right form."""
    last, stem = verb[-1], verb[:-1]
    yield s, {verb + "s", verb + "es", stem + "ys", stem + "is"} if last == "y" else {verb + "s", verb + "es"}
    ings = {verb + "ing", verb + last + "ing"}
    if last in "ey":
        ings |= {stem + "ing", stem + stem[-1:] + "ing"}
    yield ing, ings
    if ed.endswith("ed"):
        eds = {verb + "ed", verb + "d", verb + last + "ed"}
        yield ed, eds | ({stem + stem[-1:] + "ed", stem + "ed"} if last in "ey" else set())
    if not ed.endswith("ed"):  # winned, runned
        yield ed, {verb + last + "ed"}
    double = re.sub(r"([bdfgklmnprt])\1(e[dn])$", r"\1\2", en)
    yield en, {double}


def build():
    count = collections.Counter()
    for line in bz2.open("data/eng.tsv.bz2", "rt", encoding="utf8"):
        count.update(re.findall(r"[a-z]+", line.split("\t")[-1].lower()))
    table = {}

    def put(wrong, right):
        # A spelling that people really use (hoping, travelling) is left alone
        if wrong != right and count[right] >= 5 and count[wrong] <= 2 and wrong not in REAL and count[wrong] * 25 < count[right]:
            table.setdefault(wrong, right)
    for verb, f in json.load(open("out/forms.json"))["verbs"].items():
        if count[verb] >= 15 and len(verb) > 1:
            for right, wrongs in wrong_ways(verb, *f):
                for w in wrongs:
                    put(w, right)
    for w in [w for w, n in count.items() if n >= 20]:
        if w.endswith("ies") and len(w) > 5:
            put(w[:-3] + "ys", w), put(w[:-3] + "yes", w)
        elif re.search(r"(ch|sh|x|ss)es$", w):
            put(w[:-2] + "s", w)
    # Words that are met without a capital: any other word at the start of a sentence is a name
    small, big, who = collections.Counter(), collections.Counter(), collections.defaultdict(collections.Counter)
    for line in bz2.open("data/eng.tsv.bz2", "rt", encoding="utf8"):
        text = line.rstrip("\n").split("\t")[-1]
        small.update(re.findall(r"\b[a-z]+\b", text))
        big.update(x.lower() for x in re.findall(r"\b[A-Z][a-z]+\b", text))
        for m in ABOUT.finditer(text.lower()):
            who[m[2]][m[1]] += 1
    pathlib.Path("out/small.json").write_text(json.dumps({w: n for w, n in small.items() if n >= 3 and big[w] < 20 * n}, separators=(",", ":")))
    # "raining" is said of "it", "tired" of "I": how often each word goes with "it"
    who = {w: round(n["it"] / (n["it"] + n["i"]), 3) for w, n in who.items() if n["it"] + n["i"] >= 20}
    pathlib.Path("out/who.json").write_text(json.dumps(who, separators=(",", ":")))
    FILE.write_text(json.dumps({**table, **SHORT}, separators=(",", ":")))
    print(len(table), "spellings")


def why(wrong, right):
    """The rule of rules/az.yaml for this slip."""
    if "'" in right:
        return "apostrof"
    if right.endswith("ies") or right.endswith("ied"):
        return "y-ies"
    if re.search(r"([a-z])\1(ing|ed|en)$", right) and len(wrong) < len(right):
        return "qosa-samit"
    if right.endswith("ing") and wrong.endswith("eing"):
        return "e-dusur"
    if right.endswith("es") and wrong == right[:-2] + "s":
        return "es-sonlugu"
    return "yazilis"


_table = _words = None


def near(w):
    """(spelling, how likely the slip) one step away: coffee for cofee, because for becuase."""
    abc = "abcdefghijklmnopqrstuvwxyz"
    for i in range(len(w)):
        rest = w[:i] + w[i + 1:]
        yield rest, 10 if i and w[i] == w[i - 1] else 1
        yield w[:i + 1] + w[i] + w[i + 1:], 10
        if i + 1 < len(w):
            yield w[:i] + w[i + 1] + w[i] + w[i + 2:], 10
        for c in abc:
            yield w[:i] + c + w[i + 1:], 5 if c in "aeiou" and w[i] in "aeiou" else 1
            yield w[:i] + c + w[i:], 2
    for c in abc:
        yield w + c, 2


def known_word(w, words=None):
    """The word that was meant, or None: only when one common word is clearly the nearest."""
    global _words
    if words is None:
        words = _words = _words or tables.table("small.json")
    if len(w) < 4 or w in words or not w.isalpha():
        return None
    for end in ("s", "es", "d", "ed", "ing", "er", "ers", "r", "ly", "ness", "able", "ish"):  # a rare form of a word that is known
        if w.endswith(end) and any(w[:-len(end)] + e in words for e in ("", "e", "y")) and len(w) - len(end) > 2:
            return None
    found = collections.Counter()
    ways, twice = list(near(w)), set()
    if len(w) > 6:  # tommorow: two slips, both of a doubled letter
        twice = {(x, 1) for y, p in ways if p == 10 for x, q in near(y) if q == 10}
        ways += twice
    for x, p in ways:
        if words.get(x, 0) >= 60 and (p >= 10 or p > 1 and len(w) > 5 or (x, 1) in twice):
            found[x] = max(found[x], words[x] * p)
    best = found.most_common(2)
    return best[0][0] if best and (len(best) == 1 or best[0][1] >= 6 * best[1][1]) else None


def spell(words):
    """→ (words, notes) with the endings put right."""
    global _table
    if _table is None:
        _table = {**tables.table("spell.json"), **SHORT}
        _table.pop("childrens", None)  # my childrens school: the grammar decides, children or children's
    out, notes = [], []
    for i, w in enumerate(words):
        new = _table.get(w.lower())
        if not new and w.islower():
            new = known_word(w.lower())
        if new and not (i and w[:1].isupper()):  # a name in the middle stays: Denis
            new = new[:1].upper() + new[1:] if w[:1].isupper() else new
            out.append(new)
            notes.append((i, w, new, why(w.lower(), new.lower())))
        else:
            out.append(w)
    return out, notes


if __name__ == "__main__":
    build()
