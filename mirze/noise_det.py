"""Module 16: this and these, one, some and any, nobody and nothing, every and all, both, a lot of, few and little."""
import re

from .noise import add, change, free, inflect, places, remove, text, verb
from .noise_perfect import done

TIME = set("day week month year morning evening night weekend afternoon".split())
NO = {"nobody", "nothing", "none", "neither", "no-one"}
SOME = {"somebody": "anybody", "someone": "anybody", "something": "anything", "somewhere": "anywhere"}
ANY = {"anybody": "somebody", "anyone": "somebody", "anything": "something", "anywhere": "somewhere"}
NEGATIVE = re.compile(r"\b(not|never|no|nobody|nothing|without|hardly|if|\w+n't)\b", re.I)


def take(s, i, label):
    """Word i goes, the next one (also a full stop) is told to put it back."""
    if i == 0 or not free(s, i, i + 1):
        return False
    s[i + 1].label = label
    del s[i]
    return True


def all_days(s, r):  # he works all days
    for i in places(s, r, lambda i: s[i].low == "every" and i + 1 < len(s) and s[i + 1].low in TIME and free(s, i + 1)):
        change(s, i, "all", "REPL:every")
        return change(s, i + 1, s[i + 1].low + "s", "FORM:sg")


def every_people(s, r):  # every people know it
    for i in places(s, r, lambda i: s[i].low in ("everybody", "everyone") and i + 1 < len(s)):
        change(s, i, "every", "REPL:everybody")
        if i + 1 < len(s) and s[i + 1].tag == "VBZ" and verb(s[i + 1]) and r.random() < .5:
            change(s, i + 1, s[i + 1].lemma, "FORM:s")
        return add(s, i + 1, "people")


def nobody_didnt(s, r):  # nobody didn't come; nothing isn't wrong
    for i in places(s, r, lambda i: s[i].low in NO and i + 1 < len(s)):
        k = i + 3 if i + 3 < len(s) and s[i + 1].low == "of" else i + 1
        v = s[k]
        if v.tag in ("VBD", "VBZ") and verb(v) and free(s, k):
            return change(s, k, v.lemma, "FORM:ed" if v.tag == "VBD" else "FORM:s") and add(s, k, "didn't" if v.tag == "VBD" else "doesn't")
        if v.low in ("is", "was", "can", "could", "has", "will"):
            return change(s, k, {"can": "can't", "will": "won't"}.get(v.low, v.low + "n't"), f"REPL:{v.low}")


def some_body(s, r):  # I saw anybody; I didn't see somebody / nobody
    no = NEGATIVE.search(text(s))
    for i in places(s, r, lambda i: s[i].low in SOME or s[i].low in ANY):
        w = s[i].low
        if w in SOME and not no and s[-1].w != "?" and not re.search(r"\b(can|could|may|might|would|must|should|will|like|than)\b", text(s), re.I):
            return change(s, i, SOME[w], f"REPL:{w.replace('someone', 'somebody')}")
        if w in ANY and i and NEGATIVE.search(" ".join(x.w for x in s[:i])) and "if" not in {x.low for x in s[:i]}:
            return change(s, i, {"anything": "nothing", "anywhere": "nowhere"}.get(w, "nobody") if r.random() < .5 else ANY[w], f"REPL:{w.replace('anyone', 'anybody')}")


def no_one(s, r):  # I want the blue
    for i in places(s, r, lambda i: i > 1 and s[i].low in ("one", "ones") and s[i - 1].tag in ("JJ", "JJR", "JJS") and i + 1 < len(s) and s[i + 1].tag in (".", ",", "IN", "CC") and s[i].low == "one"):
        return take(s, i, "INS:one")


def one_ones(s, r):  # these one, the red one (shoes)
    for i in places(s, r, lambda i: i and s[i].low in ("ones", "one") and s[i].tag in ("NNS", "NN", "CD", "PRP")):
        near = {x.low for x in s[max(0, i - 3):i]}
        if s[i].low == "ones" and (near & {"these", "those"} or any(x.tag == "NNS" for x in s[:i])):
            return change(s, i, "one", "REPL:ones")
        if s[i].low == "one" and near & {"this", "that", "a", "which"} and s[i - 1].tag in ("JJ", "DT", "WDT"):
            return change(s, i, "ones", "REPL:one")


def most_of(s, r):  # most of people, the most people
    for i in places(s, r, lambda i: s[i].low in ("most", "some", "many") and i + 1 < len(s) and s[i + 1].tag == "NNS" and s[i].head is s[i + 1]):
        if s[i].low == "most" and r.random() < .4:
            if i == 0:
                s[0].w = "most"
                return add(s, 0, "The")
            return add(s, i, "the")
        return add(s, i + 1, "of")
    for i in places(s, r, lambda i: s[i].low in ("most", "some", "all", "many", "none") and i + 3 < len(s) and s[i + 1].low == "of" and s[i + 2].low == "the" and s[i + 3].tag in ("NNS", "NN")):
        return remove(s, i + 2, "INS:the")


def both_them(s, r):  # both them, some us
    for i in places(s, r, lambda i: s[i].low in ("both", "all", "some", "most", "none", "neither", "either", "many", "one") and i + 2 < len(s) and s[i + 1].low == "of" and s[i + 2].low in ("them", "us", "you", "these", "those", "my", "the")):
        if s[i].low == "none" and r.random() < .6:
            return change(s, i, r.choice(["no", "nobody", "any"]), "REPL:none")
        if s[i].low in ("both", "all") and s[i + 2].low in ("my", "the", "these", "those"):
            return False  # right without "of" too
        return remove(s, i + 1, "INS:of")


def the_both(s, r):  # the both are nice
    for i in places(s, r, lambda i: s[i].low == "both" and (i == 0 or s[i - 1].tag not in ("DT", "PRP$"))):
        if i == 0:
            s[0].w = "both"
            return add(s, 0, "The")
        return add(s, i, "the")


def a_lot_friends(s, r):  # a lot friends, lot of friends, a lots of
    for i in places(s, r, lambda i: s[i].low == "a" and i + 3 < len(s) and s[i + 1].low == "lot" and s[i + 2].low == "of"):
        if r.random() < .6:
            return free(s, i + 2, i + 3) and remove(s, i + 2, "INS:of")
        return remove(s, i, "INS:a")
    for i in places(s, r, lambda i: s[i].low == "lots" and i and i + 1 < len(s) and s[i + 1].low == "of"):
        return add(s, i, "a")


def few_little(s, r):  # few milk, a little friends
    for i in places(s, r, lambda i: s[i].low in ("few", "little") and i + 1 < len(s) and s[i + 1].tag in ("NN", "NNS") and s[i].head is s[i + 1]):
        if s[i].low == "few" and s[i + 1].tag == "NNS" or s[i].low == "little" and s[i + 1].tag == "NN" and i and (s[i - 1].low == "a" and s[i + 1].low in ("water", "money", "time", "milk", "sugar", "salt", "help", "bread", "coffee", "tea", "rest", "sleep", "patience", "luck") or s[i - 1].tag not in ("DT", "PRP$", "JJ")):
            return change(s, i, "little" if s[i].low == "few" else "few", f"REPL:{s[i].low}")


def have_no(s, r):  # I have not money
    for i in places(s, r, lambda i: i and s[i].low == "no" and s[i - 1].lemma in ("have", "be") and i + 1 < len(s) and s[i + 1].tag in ("NN", "NNS", "JJ")):
        return change(s, i, "not", "REPL:no")
    for i in places(s, r, lambda i: i and s[i].low == "none" and s[i - 1].lemma == "have" and i + 1 < len(s) and s[i + 1].w in ".,"):
        return change(s, i, r.choice(["no", "any"]), "REPL:none")


def anybody_phoned(s, r):  # did anybody phoned?
    for i in places(s, r, lambda i: i + 2 < len(s) and s[i].low in ("did", "does") and s[i + 1].low in (*SOME, *ANY, "everybody", "everyone") and s[i + 2].tag == "VB" and verb(s[i + 2])):
        return change(s, i + 2, inflect(s[i + 2].lemma, "VBD" if s[i].low == "did" else "VBZ"), "FORM:base")


MORE = re.compile(r"\b(nobody|nothing|none|neither|everybody|everyone|somebody|someone|something|somewhere|anybody|anyone|anywhere|both|lots?)\b|\bevery (day|week|month|year|morning|evening|night)\b|\b(new|old|red|blue|green|black|white|big|small|other|these|those|this|that|good|better|cheaper|which) ones?\b|^most \w+s\b|\b(few|little) \w+", re.I)
WANTED = re.compile(r"\b(none|neither|both|nobody|somewhere|anywhere|anybody|somebody)\b|\b(these|those|new|old|red|blue|green|black|white|big|small|cheaper) ones?\b|^most \w+s\b|\bevery (week|month|year|evening|night)\b|\b(few|have no) \w+", re.I)
MISTAKES = {all_days: 10, every_people: 14, nobody_didnt: 16, some_body: 14, no_one: 25, one_ones: 20, most_of: 20, both_them: 16, the_both: 8, a_lot_friends: 14, few_little: 8, have_no: 12, anybody_phoned: 40}
