"""Module 14: I cut myself, by himself, a friend of mine, his name is, hers."""
import re

from .noise import add, change, free, places, text

SELF = {"myself": ["me", "meself"], "himself": ["hisself"], "herself": ["sheself"], "itself": ["itsself"], "yourself": ["youself"],
        "yourselves": ["yourselfs"], "ourselves": ["ourself", "ourselfs", "us"], "themselves": ["theirselves", "themselfs", "theirself"]}
SUBJ = {"myself": "i", "ourselves": "we"}
OWN = {"mine": ["me", "my"], "yours": ["you", "your"], "his": ["him", "he"], "hers": ["her", "she"], "ours": ["us", "our"], "theirs": ["them", "their"]}


def self_form(s, r):  # he did it hisself; I cut me
    for i in places(s, r, lambda i: s[i].low in SELF and i):
        w, low = s[i].low, {x.low for x in s[:i]}
        new = SELF[w][0] if w == "myself" and "i" in low and s[i].dep == "dobj" else r.choice(SELF[w])
        if new in ("me", "us"):
            if SUBJ[w] not in low or s[i].dep != "dobj":  # "he looked at me" would be right
                new = "ourself" if w == "ourselves" else "meself"
        return change(s, i, new, f"REPL:{w}")


def feel_myself(s, r):  # I feel myself good
    for i in places(s, r, lambda i: i and s[i].lemma == "feel" and s[i].tag[0] == "V" and i + 1 < len(s) and s[i + 1].tag == "JJ" and free(s, i + 1)):
        for x in reversed(s[:i]):
            if x.low in ("i", "he", "she", "we", "they", "you"):
                return add(s, i + 1, {"i": "myself", "he": "himself", "she": "herself", "we": "ourselves", "they": "themselves", "you": "yourself"}[x.low])


def friend_of(s, r):  # a friend of me, of my
    for i in places(s, r, lambda i: s[i].low in OWN and i > 1 and s[i - 1].low == "of" and (i + 1 == len(s) or s[i + 1].tag not in ("NN", "NNS", "JJ", "NN$", "NNP"))):
        return change(s, i, r.choice(OWN[s[i].low]), f"REPL:{s[i].low}")


def own_s(s, r):  # is this your's? it is mines
    for i in places(s, r, lambda i: s[i].low in ("yours", "hers", "ours", "theirs", "mine") and i):
        return change(s, i, {"mine": "mines"}.get(s[i].low, s[i].low[:-1] + "'s"), f"REPL:{s[i].low}")


def he_name(s, r):  # he name is Tom; he's car is red
    if r.random() < .8:  # there are very many such sentences
        return False
    for i in places(s, r, lambda i: s[i].low == "his" and s[i].tag == "PRP$" and i + 1 < len(s) and s[i + 1].tag in ("NN", "NNS", "JJ")):
        return change(s, i, r.choice(["he", "he's", "him"]), "REPL:his")


def there_their(s, r):  # they lost there keys
    for i in places(s, r, lambda i: s[i].low == "their"):
        return change(s, i, "there", "REPL:their")


MORE = re.compile(r"\bI \w+ myself\b|\b(yourselves|ourselves|itself|themselves)\b|\bof (mine|yours|his|hers|ours|theirs)\b|\b(feel|feels|felt|feeling) (good|bad|well|better|tired|sick|ill|happy|sad|lonely|great)\b|\b(hers|ours|theirs|yours)\b", re.I)
WANTED = re.compile(r"\b(yourselves|ourselves|itself|themselves)\b|\bof (mine|yours|his|hers|ours|theirs)\b|\b(feel|feels|felt|feeling) (good|bad|well|better|tired|sick|ill|happy|sad|lonely|great)\b|\b(hers|ours|theirs)\b", re.I)
MISTAKES = {self_form: 20, feel_myself: 25, friend_of: 25, own_s: 12, he_name: 6, there_their: 14}
