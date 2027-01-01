"""Module 20: at, on, in; until, since, for; before, during, while; to, in, at; under, next to, by, with; afraid of, look at."""
import re

from .noise import add, change, free, inflect, places, remove, text, verb
from .noise_det import take
from .words import DAYS, MONTHS

AFTER = {("afraid", "of"): "from", ("good", "at"): "in", ("bad", "at"): "in", ("interested", "in"): "with", ("married", "to"): "with", ("different", "from"): "than", ("full", "of"): "with", ("tired", "of"): "from",
         ("sorry", "about"): "of", ("sorry", "for"): "of", ("proud", "of"): "with", ("famous", "for"): "with", ("nice", "to"): "with", ("kind", "to"): "with", ("angry", "with"): "from", ("fond", "of"): "from", ("sure", "of"): "from",
         ("look", "at"): "to", ("looked", "at"): "to", ("looking", "at"): "to", ("looks", "at"): "to", ("thank", "for"): "about", ("depends", "on"): "from", ("depend", "on"): "from", ("think", "about"): "for", ("talk", "about"): "for",
         ("belongs", "to"): "for", ("belong", "to"): "for", ("listen", "to"): "at", ("laugh", "at"): "on", ("laughed", "at"): "on", ("think", "of"): "for", ("made", "of"): "from", ("spend", "on"): "for", ("wait", "for"): "to"}
AT = {"bus", "station", "airport", "party", "door", "top", "bottom", "end", "traffic", "crossroads", "concert", "reception", "table", "university", "beginning"}
IN = {"bed", "hospital", "kitchen", "garden", "park", "world", "sky", "street", "room", "middle", "newspaper", "pocket", "bag", "box", "house", "mirror", "picture", "north", "south", "car", "city", "town", "forest", "country"}
ON = {"wall", "floor", "table", "ceiling", "roof", "way", "left", "right", "phone", "shelf", "desk", "plate", "farm", "island", "beach", "coast", "ground", "internet", "radio", "television", "tv", "bus", "train", "plane"}


def of_time(s, r):  # at Monday, in the weekend, on April, in 8 o'clock, at the morning
    def other(i):
        a, b = (s[k].low if k < len(s) else "" for k in (i + 1, i + 2))
        w = s[i].low
        if w == "on" and (a in DAYS or a.rstrip("s") in DAYS or b in DAYS):
            return r.choice(["in", "at"])
        if w == "at" and (a in ("night", "noon", "midnight", "christmas") or b in ("weekend", "moment", "end") or a == "weekends" or b in ("o'clock", ".", "in") and a.isdigit() or re.match(r"\d+[:.]\d\d", a)):
            return r.choice(["in", "in", "on"])
        if w == "in" and (a in MONTHS or re.fullmatch(r"[12]\d{3}", a) or a == "the" and b in ("morning", "evening", "afternoon", "summer", "winter", "spring") or a in ("summer", "winter", "spring", "autumn")):
            return r.choice(["on", "at"])
    for i in places(s, r, lambda i: s[i].low in ("at", "on", "in") and other(i)):
        return change(s, i, other(i), f"REPL:{s[i].low}")


def through_it(s, r):  # we walked between the forest
    for i in places(s, r, lambda i: i and s[i].low == "through" and s[i + 1].tag in ("DT", "PRP$")):
        return change(s, i, "between", "REPL:through")


def of_place(s, r):  # in the bus stop, at Baku, on the kitchen, in home
    def noun(i):
        n = s[i + 1:i + 4]
        return next((x.low for x in n if x.tag in ("NN", "NNS", "NNP")), "")
    for i in places(s, r, lambda i: i and i + 2 < len(s) and s[i].low in ("in", "at", "on") and s[i].tag == "IN" and s[i - 1].lemma not in ("look", "believe", "depend", "good", "laugh")):
        w, n = s[i].low, noun(i)
        if w == "at" and (n in AT or s[i + 1].low in ("home", "school", "work")):
            return change(s, i, r.choice(["in", "in", "on"]), "REPL:at")
        if w == "in" and (n in IN or s[i + 1].tag == "NNP" and s[i + 1].low not in MONTHS):
            return change(s, i, r.choice(["on", "at"]), "REPL:in")
        if w == "on" and n in ON:
            return change(s, i, "in", "REPL:on")


def go_in(s, r):  # she went in Italy, he goes at school, I've been at Rome
    for i in places(s, r, lambda i: i and s[i].low == "to" and i + 1 < len(s) and s[i + 1].tag in ("DT", "NNP", "NN", "PRP$") and s[i - 1].lemma in ("go", "come", "walk", "drive", "travel", "fly", "return", "be", "move", "run", "welcome", "trip")):
        return change(s, i, r.choice(["in", "at", "in"]), "REPL:to")
    for i in places(s, r, lambda i: i and s[i].low in ("in", "at") and s[i - 1].lemma == "arrive"):
        return change(s, i, "to", f"REPL:{s[i].low}")
    for i in places(s, r, lambda i: i and s[i].low == "into"):
        return False


def until_by(s, r):  # we waited by ten o'clock, wait to I come
    for i in places(s, r, lambda i: i and i + 1 < len(s) and s[i].low in ("until", "till")):
        clause = s[i + 1].tag in ("PRP", "NNP")
        return change(s, i, "to" if clause else r.choice(["by", "to", "since"]), "REPL:until")


def during_while(s, r):  # while the film, during I was there, during three years
    for i in places(s, r, lambda i: s[i].low in ("during", "while", "for") and i + 2 < len(s)):
        w, nxt = s[i].low, s[i + 1]
        if w == "during":
            return change(s, i, "while", "REPL:during")
        if w == "while" and s[i].tag == "IN" and nxt.tag in ("PRP", "NNP", "PRP$"):
            return change(s, i, "during", "REPL:while")
        if w == "for" and {"years", "months", "weeks", "days", "hours", "minutes", "year", "week"} & {x.low for x in s[i + 1:i + 4]} and i and "since" not in text(s).lower():
            return change(s, i, "during", "REPL:for")


def before_go(s, r):  # before go to bed, after eat
    for i in places(s, r, lambda i: i + 1 < len(s) and s[i].low in ("before", "after", "without", "by") and s[i + 1].tag == "VBG" and verb(s[i + 1])):
        return change(s, i + 1, s[i + 1].lemma, "FORM:ing")


def next_bank(s, r):  # next the bank, in front the house, under of the table
    for i in places(s, r, lambda i: i + 2 < len(s) and s[i].low == "next" and s[i + 1].low == "to"):
        return remove(s, i + 1, "INS:to")
    for i in places(s, r, lambda i: i + 3 < len(s) and s[i].low == "in" and s[i + 1].low == "front" and s[i + 2].low == "of"):
        return remove(s, i + 2, "INS:of") if r.random() < .7 else change(s, i, "on", "REPL:in") if i else False
    for i in places(s, r, lambda i: i and i + 2 < len(s) and s[i].low in ("under", "behind", "opposite", "between", "above", "inside", "below") and s[i].tag == "IN" and s[i + 1].tag in ("DT", "PRP$", "PRP", "NNP")):
        return add(s, i + 1, "of" if s[i].low != "opposite" else r.choice(["of", "from"]))


def with_bus(s, r):  # by a knife, with bus
    for i in places(s, r, lambda i: i and i + 1 < len(s) and s[i].low == "by" and s[i + 1].low in ("bus", "car", "train", "plane", "bike", "taxi", "boat", "bicycle", "phone", "email", "subway")):
        return change(s, i, r.choice(["with", "with", "on"]), "REPL:by")
    for i in places(s, r, lambda i: i and i + 2 < len(s) and s[i].low == "with" and s[i + 1].low in ("a", "my", "his", "her", "the") and s[i + 2].low in ("knife", "pen", "key", "spoon", "fork", "pencil", "hammer", "hand", "hands", "brush", "towel", "camera")):
        return change(s, i, "by", "REPL:with")


def afraid_from(s, r):  # afraid from dogs, look to this, it depends from you
    for i in places(s, r, lambda i: i and (s[i - 1].low, s[i].low) in AFTER):
        return change(s, i, AFTER[s[i - 1].low, s[i].low], f"REPL:{s[i].low}")


def home_to(s, r):  # listen me; look this; thank you your help
    for i in places(s, r, lambda i: i and i + 1 < len(s) and s[i].low in ("at", "to", "for", "about") and s[i].tag == "IN" and (s[i - 1].lemma in ("look", "listen", "wait", "ask", "belong", "laugh", "search") or i > 1 and s[i - 2].lemma in ("thank", "ask"))
                    and s[i + 1].tag in ("DT", "PRP", "PRP$", "NNP")):
        return remove(s, i, f"INS:{s[i].low}")


MORE = re.compile(r"\b(until|through the|till|during|while|next to|in front of|under|behind|opposite|between|above|by (bus|car|train|plane|bike|taxi|phone)|with (a|my|his|her|the) (knife|pen|key|spoon)|at (the )?(weekend|night|home|work|school|station|airport|bus stop|door|party|end|moment)|(on|in) (\w+day|the \w+)|at \d+)\b|\b(afraid|good|bad|interested|married|different|full|tired|sorry|proud|famous|angry|look\w*|depends?|thank|listen|wait|laugh\w*|arrive[ds]?) (you )?(of|at|in|to|from|with|about|for|on)\b|\b(before|after) \w+ing\b", re.I)
WANTED = re.compile(r"\b(until|during|while|next to|in front of|behind|opposite|between|under the|by (bus|train|plane|bike|taxi)|with (a|my|his|her|the) (knife|pen|key|spoon)|at (the )?(weekend|night|station|airport|bus stop|party|moment)|on \w+day|in (january|march|april|june|july|august|september|october|november|december))\b|\b(afraid of|good at|bad at|interested in|married to|different from|full of|tired of|sorry (about|for)|proud of|famous for|looked at|look at|depends on|arrived (in|at))\b|\b(before|after) \w+ing\b", re.I)
MISTAKES = {of_time: 14, through_it: 12, of_place: 9, go_in: 9, until_by: 18, during_while: 20, before_go: 16, next_bank: 22, with_bus: 20, afraid_from: 16, home_to: 9}
