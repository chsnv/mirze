"""Module 8: there is / was / has been / will be, it is."""
import re

from .noise import BE, Item, cap, change, free, places, remove, text


def there_be(s, r):
    """(place of there, place of be): there is, is there."""
    out = [(i, j) for i in range(len(s)) if s[i].tag == "EX" and free(s, i) for j in (i + 1, i - 1) if 0 <= j < len(s) and s[j].low in BE and free(s, j)]
    r.shuffle(out)
    return out


def there_has(s, r):  # there has a bank, there have two cats
    for i, j in there_be(s, r):
        if j == i + 1 and s[-1].w != "?" and s[j].low in ("is", "are", "was", "were") and j + 1 < len(s) and s[j + 1].tag in ("DT", "CD", "JJ", "NN", "NNS"):
            w = s[j].low
            return change(s, j, {"is": "has", "are": "have"}.get(w, "had"), f"REPL:{w}")


def no_there(s, r):  # is a bank near here? are many people?
    for i, j in there_be(s, r):
        if j == i - 1 and s[-1].w == "?" and i + 1 < len(s) and s[i + 1].low in ("a", "an", "any", "many", "much", "enough", "two", "three") and s[i + 2].tag in ("NN", "NNS", "JJ"):
            return remove(s, i, "INS:there")


def there_no_be(s, r):  # there a cat in the garden
    for i, j in there_be(s, r):
        if j == i + 1 and s[-1].w != "?" and j + 1 < len(s) and s[j + 1].tag in ("DT", "CD", "JJ"):
            return remove(s, j, f"INS:{s[j].low}")


def there_order(s, r):  # how many people there are?
    if s[-1].w != "?":
        return False
    for i, j in there_be(s, r):
        if j == i - 1:
            a, b = s[j], s[i]
            if j == 0:
                a.w, b.w = a.low, cap("X", b.w)
            s[j], s[i] = b, a
            b.label = "SWAP"
            return True


def will_there(s, r):  # there will a party, there will is a party
    for i in places(s, r, lambda i: i > 1 and s[i].low == "be" and s[i - 1].low == "will" and s[i - 2].low == "there" and i + 1 < len(s)):
        if r.random() < .5:
            return remove(s, i, "INS:be")
        return change(s, i, "is", "REPL:be")


def there_been(s, r):  # there have been an accident, there is been
    for i in places(s, r, lambda i: i and i + 1 < len(s) and s[i].low in ("has", "have") and s[i - 1].low == "there" and s[i + 1].low == "been"):
        w = s[i].low
        return change(s, i, r.choice(["have", "is"] if w == "has" else ["has", "are"]), f"REPL:{w}")


def it_there(s, r):  # was it many people there? it was there an accident
    for i, j in there_be(s, r):
        if s[-1].w == "?" and j == i - 1 and s[i + 1].low in ("any", "much", "many", "enough", "some", "two", "three"):  # "is it a good restaurant?" is right
            return change(s, i, "it", "REPL:there")


def its(s, r, tags):
    return places(s, r, lambda i: s[i].low == "it" and i + 2 < len(s) and s[i + 1].low in ("is", "was") and s[i + 2].tag in tags and free(s, i + 1))


def is_easy(s, r):  # is easy to learn, is raining, was late
    if s[-1].w == "?":
        return False
    for i in its(s, r, ("JJ", "VBG", "RB")):
        if i == 0 or s[i - 1].w in ",." or s[i - 1].tag in ("IN", "CC"):
            return remove(s, i, "INS:it")


def it_has(s, r):  # it has cold today, it does hot
    for i in its(s, r, ("JJ",)):
        if s[i + 2].low in ("cold", "hot", "warm", "sunny", "windy", "late", "dark", "cloudy", "cool", "early"):
            w = s[i + 1].low
            return change(s, i + 1, r.choice(["has", "does", "makes"]) if w == "is" else r.choice(["had", "did"]), f"REPL:{w}")


def nice_see(s, r):  # it's nice see you, it is easy learn
    for i in places(s, r, lambda i: i > 1 and i + 1 < len(s) and s[i].low == "to" and s[i + 1].tag == "VB" and s[i - 1].tag == "JJ" and re.match(r"it('s| is| was|'ll be| will be)\b", text(s), re.I)):
        return remove(s, i, "INS:to")


def how_far(s, r):  # how far it is to the station?
    if s[-1].w != "?":
        return False
    for i in places(s, r, lambda i: i and i + 1 < len(s) and s[i].low in ("is", "was") and s[i + 1].low == "it" and free(s, i + 1)):
        a, b = s[i], s[i + 1]
        if i == 1 and s[0].w in ",.":
            continue
        s[i], s[i + 1] = b, a
        b.label = "SWAP"
        return True


MORE = re.compile(r"\bthere('s|'re)?\b.*\b(is|are|was|were|be|been)\b|\b(is|are|was|were) there\b|\bthere('ll| will| has| have)\b|^it('s| is| was) \w+( to \w+)?\b|\bhow \w+ is it\b", re.I)
WANTED = re.compile(r"\b(was|were|is|are) there\b|\bthere (will be|has been|have been)\b|\bhow far is it\b|^it('s| is| was) \w+ to \w+", re.I)
MISTAKES = {there_has: 14, no_there: 20, there_no_be: 10, there_order: 20, will_there: 40, there_been: 40, it_there: 14, is_easy: 10, it_has: 25, nice_see: 20, how_far: 25}
