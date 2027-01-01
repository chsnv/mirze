"""Module 13: go shopping, go home, go on holiday; do the shopping, make a mistake, have breakfast, have a dream, take a photo."""
import re

from .noise import add, change, free, places, text

FORMS = {"do": ("do", "does", "did", "doing", "done"), "make": ("make", "makes", "made", "making", "made"), "have": ("have", "has", "had", "having", "had"),
         "take": ("take", "takes", "took", "taking", "taken"), "give": ("give", "gives", "gave", "giving", "given"), "see": ("see", "sees", "saw", "seeing", "seen")}
TAGS = {"VB": 0, "VBP": 0, "VBZ": 1, "VBD": 2, "VBG": 3, "VBN": 4}
ACT = set("shopping swimming fishing skiing dancing jogging hiking camping running sailing skating climbing riding bowling surfing".split())
# right verb: {thing: wrong verbs}. "Make breakfast", "take a shower" and "make a party" can be right, so they are not here
THINGS = {
    "do": dict.fromkeys("homework shopping housework dishes laundry ironing cooking exercise exercises favor favour job course best research business gardening".split(), ["make"]),
    "make": dict.fromkeys("mistake mistakes noise call calls appointment bed coffee tea cake decision decisions promise promises mess money friends list difference progress effort speech sandwich sandwiches".split(), ["do"]),
    "have": dict.fromkeys("party parties time fun chat rest conversation argument baby".split(), ["do"]) | dict.fromkeys(["breakfast", "lunch", "dinner", "supper"], ["do"]) | dict.fromkeys(["shower", "bath"], ["do", "make"])
    | dict.fromkeys(["dream", "dreams", "nightmare"], ["see", "see", "do"]),
    "take": dict.fromkeys("photo photos picture pictures photograph photographs".split(), ["do", "make"]) | dict.fromkeys(["exam", "exams", "test"], ["make"])}


def other_verb(s, r):  # I made my homework, he did a mistake, I saw a dream, we did a party
    def test(i):
        if s[i].lemma not in THINGS or s[i].tag not in TAGS or s[i].low not in FORMS[s[i].lemma]:
            return False
        return thing(i) is not None

    def thing(i):
        for x in s[i + 1:i + 5]:
            if x.head is s[i] and x.dep == "dobj" and x.low in THINGS[s[i].lemma]:
                return x.low
    for i in places(s, r, test):
        k, n = s[i].lemma, FORMS[s[i].lemma].index(s[i].low) if s[i].tag != "VBN" else 4
        what = thing(i)
        if what in ("time", "best", "job") and (k, what) != ("have", "time") and s[i + 1].low not in ("your", "my", "his", "her", "our", "their", "a"):
            continue
        if what == "time" and not re.search(r"\b(good|great|nice|wonderful|lovely|bad|hard|terrible|fantastic|amazing) time\b", text(s), re.I):
            continue
        return change(s, i, FORMS[r.choice(THINGS[k][what])][n], f"REPL:{s[i].low}")


def go_to_shopping(s, r):  # we go to shopping, for shopping
    for i in places(s, r, lambda i: i and s[i].low in ACT and s[i - 1].lemma == "go"):
        return add(s, i, r.choice(["to", "to", "for"]))


def go_to_home(s, r):  # I went to home; come to here
    for i in places(s, r, lambda i: i and s[i].low in ("home", "here", "there", "abroad", "downtown") and s[i - 1].lemma in ("go", "come", "get", "walk", "drive", "return", "arrive") and s[i - 1].tag[0] == "V"):
        if i + 1 < len(s) and s[i + 1].tag in ("NN", "NNS", "VBZ", "VBP", "EX"):
            continue
        return add(s, i, "to")


def go_for(s, r):  # go to a walk, go for holiday
    for i in places(s, r, lambda i: i and i + 1 < len(s) and s[i].low in ("for", "on") and s[i - 1].lemma == "go"):
        rest = [x.low for x in s[i + 1:i + 4]]
        if s[i].low == "for" and {"walk", "swim", "run", "drink", "ride", "drive", "meal"} & set(rest):
            return change(s, i, "to", "REPL:for")
        if s[i].low == "on" and {"holiday", "vacation", "trip", "diet", "strike", "picnic", "tour"} & set(rest):
            return change(s, i, r.choice(["to", "for"]) if rest[0] != "a" else "to", "REPL:on")


def get_on(s, r):  # get in the bus, get to the train
    for i in places(s, r, lambda i: i and i + 2 < len(s) and s[i].low == "on" and s[i - 1].lemma in ("get", "be", "go") and s[i + 1].low in ("the", "a", "my", "this") and s[i + 2].low in ("bus", "train", "plane")):
        return change(s, i, "in" if s[i - 1].lemma != "get" or r.random() < .7 else "to", "REPL:on")


MORE = re.compile(r"\b(go|goes|went|going|gone) (shopping|swimming|fishing|skiing|dancing|jogging|hiking|camping|sailing|skating)\b|\b(go|goes|went|going) (for a|on a|on holiday|on vacation)\b|\b(do|does|did|doing|done|make|makes|made|making) (\w+ )?(\w+ )?(homework|shopping|housework|dishes|laundry|favor|favour|exercises?|noise|calls?|bed|coffee|tea|cake|friends|money|decisions?|promises?|mess|progress|effort|speech)\b|\b(have|has|had|having) (a |an )?(\w+ )?(breakfast|lunch|dinner|party|fun|shower|bath|rest|chat|dream|argument|conversation|good time|great time)\b|\b(take|takes|took|taking|taken) (\w+ )?(photos?|pictures?|exams?|test)\b", re.I)
WANTED = MORE
MISTAKES = {other_verb: 30, go_to_shopping: 20, go_to_home: 8, go_for: 25, get_on: 20}
