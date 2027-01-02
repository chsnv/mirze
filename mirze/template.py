"""Sentences that Mirzə makes itself, from the patterns in lessons/sablon.txt: the right answer is always known.

python -m mirze.template            how many of them does the model itself correct? (new words only)
"""
import functools
import itertools
import pathlib
import random
import re
import sys
import zlib

from .check import long_form
from .fix import compare, fix, form, forms, regular
from .words import LABELS, OWN, split

FILE = pathlib.Path("lessons/sablon.txt")
WHO = "i you we they he she Leyla Murad Nigar Emin my_brother my_sister my_uncle my_parents the_children my_friends".replace("_", "\0").split()
WHO = [w.replace("\0", " ") for w in WHO]
MANY = {"i", "you", "we", "they", "my parents", "the children", "my friends"}
DO = """play football, play chess, read a book, cook dinner, clean the kitchen, wash the car, write a letter, drink tea, eat an apple, watch TV,
go to the park, visit the museum, buy bread, make a cake, do the housework, speak to the doctor, draw a picture, drive to work, sing a song,
swim in the sea, take the bus, help the neighbours, study English, open the window, call a friend, sell fruit, teach music, wear a blue coat,
learn new words, listen to music, paint the door, pay the bill, carry the box, catch the train, find a job, give a present, grow vegetables, meet a friend, ride a bike, run fast,
see the doctor, sleep well, spend money, tell a story, travel by train, wait for the bus, walk to school, work at home, break a glass, bring a cake, choose a present, feed the cat, fly to Turkey, sit here, win the match, build a house"""
DO = [tuple(x.strip().split(" ", 1)) for x in DO.replace("\n", " ").split(",")]
# thing, verb; "-": would also be right with "from" or without "be" (stolen from my uncle, the window has broken)
MADE = [("the house", "build", ""), ("the kitchen", "clean", ""), ("the letter", "write", ""), ("the cake", "make", ""), ("the bridge", "repair", ""), ("the door", "paint", ""),
        ("the rooms", "clean", ""), ("the walls", "paint", ""), ("the cars", "wash", ""), ("the songs", "write", ""), ("the houses", "build", ""), ("the picture", "draw", ""),
        ("the film", "make", ""), ("the shirts", "wash", ""), ("the offices", "clean", ""), ("the money", "find", ""), ("the book", "write", ""), ("the plates", "wash", ""),
        ("the meat", "eat", ""), ("the tickets", "buy", ""), ("the keys", "find", ""), ("the message", "send", "-"), ("the shop", "close", "-"), ("the dinner", "cook", "-"),
        ("the window", "break", "-"), ("the bike", "steal", "-"), ("the tickets", "sell", "-"), ("the glasses", "break", "-"), ("the letters", "send", "-"), ("the photos", "take", "-")]
FREE = {"every": ["every day", "every week", "every Sunday"], "past": ["yesterday", "last week", "two days ago"], "soon": ["tomorrow", "next week", "next Monday"],
        "M": ["can", "should", "must"], "G": ["a bank", "a park", "a school", "an old cinema"], "Gs": ["two banks", "many shops", "some trees"], "W": ["near my house", "in this street", "in our town"],
        "Ev": ["a party", "a concert", "a meeting", "a football match"], "J": ["cold", "hot", "windy", "sunny", "dark"], "E": ["easy", "hard", "good", "nice"], "far": ["the station", "the airport", "the school", "the hospital", "the bank"],
        "Dw": ["the shopping", "the housework", "the cooking", "the ironing"], "Mk": ["a mistake", "a cake", "a phone call", "a decision", "a noise"], "Hv": ["a party", "a rest", "a good time", "dinner"],
        "Act": ["shopping", "swimming", "fishing", "dancing", "skiing", "running"], "Gm": ["football", "tennis", "chess", "basketball", "volleyball"], "By": ["bus", "train", "car", "taxi"], "Job": ["a doctor", "a teacher", "a nurse", "an engineer", "an artist"],
        "Kn": ["know", "remember", "believe", "understand"], "An": ["Cows", "Bees", "Cats", "Birds"], "Jc": ["taxi driver", "bus driver", "shop assistant", "football player", "music teacher", "police officer"],
        "Made": ["These cars", "Shoes", "Many things", "Phones"], "Fg": ["be late", "forget", "tell anybody", "lose it"], "Mk1": ["make", "sell", "produce", "repair"],
        "Need": ["The bag is heavy.", "It is cold here.", "Somebody is at the door.", "You look tired."], "Help": ["help you", "do it", "do something", "do it for you"],
        "Ntr": ["train", "bus", "plane", "boat"], "Shw": ["film", "match", "concert", "lesson"],
        "City": ["Baku", "Ganja", "Georgia", "Turkey"], "Kino": ["cinema", "theatre", "doctor", "airport"], "Unc": ["money", "furniture", "information", "water"],
        "Nn": ["car", "bag", "book", "phone", "house", "bike", "coat", "room", "computer", "garden", "lamp"], "Nns": ["books", "shoes", "chairs", "pens", "cups", "pictures", "tables", "bags"], "Aj": ["tall", "old", "young", "strong", "fast", "rich", "clever"], "Lg": ["expensive", "beautiful", "interesting", "comfortable", "popular"],
        "Col": ["red", "black", "white", "blue", "new", "small", "beautiful"], "Sd": ["sad", "happy", "angry"], "Ck": ["shoes", "gloves", "boots", "glasses", "trousers", "socks"], "Lt": ["the light", "the TV", "the radio", "the computer"], "Ld": ["bought", "found", "sold"],
        "years": ["five years", "ten years", "a long time"], "year": ["2010", "2015", "Monday"], "food": ["coffee", "fish", "apples", "cheese", "tea", "football"], "A": ["my uncle", "Leyla", "the students", "the neighbours", "his mother", "our teacher"]}


# More words for the same gaps, for the lessons only: with few words it learns the sentence and not the rule
MORE = {"every": "every morning, every evening, every summer, every month, every Friday, every weekend", "past": "last month, last year, last night, three years ago, last Monday, an hour ago",
        "soon": "tomorrow morning, next month, next year, next Friday", "far": "the cinema, the park, the museum, the office, the market, the library, the hotel, the restaurant",
        "J": "warm, cloudy, foggy, cool", "E": "difficult, dangerous, bad, useful", "G": "a hospital, a supermarket, a restaurant, a hotel, a library, a post office", "Gs": "two parks, three hotels, many trees, two cafés, many houses",
        "W": "near here, in this town, near the station, in the centre, in our village", "Ev": "a wedding, a show, a lesson, a birthday party", "Shw": "play, show, game, story, programme", "Unc": "milk, bread, rice, sugar, time, homework, luggage, advice",
        "Ntr": "taxi, tram, car", "Job": "a driver, a cook, a farmer, a singer, a pilot, a waiter, a dentist, an actor, a student, a manager, a lawyer, an architect",
        "Act": "climbing, sailing, camping, cycling", "Gm": "hockey, rugby, golf, handball, badminton", "Col": "green, yellow, grey, brown, big, cheap, long, old", "Sd": "tired, hungry, ill, bored, busy, worried, thirsty, sick", "Aj": "short, kind, brave, slow, quiet, big, small, poor",
        "City": "London, Rome, Paris, Tbilisi, Istanbul, Spain, Italy, Canada, Japan, Sumgait, Madrid, Russia", "years": "three years, six months, two weeks, many years, ten days", "year": "2018, 1999, Friday, Sunday, May, January", "Ck": "jeans, sandals, earrings, sunglasses",
        "Nn": "watch, key, hat, shirt, dress, table, chair, cup, knife, camera, map, ticket, box, letter, picture, flat, boat, ball, guitar, suitcase, wallet, newspaper, bottle, sofa, bed, fridge, jacket, jumper, skirt, present, photo, shop, kitchen, ring, pen, plate, toy, clock, dog, cat, horse",
        "Nns": "keys, boxes, watches, knives, photos, flowers, letters, shirts, tickets, potatoes, apples, cakes, sandwiches, dishes, toys, stamps, computers, phones, bikes, clocks, birds, dogs, hats, coats, houses, plates, newspapers",
        "A": "my cousin, your boss, the doctor, her friends, his father, our neighbours, my parents, the children, your sister, the manager, her husband"}
MORE = {k: v.split(", ") for k, v in MORE.items()}
PEOPLE = {"she": "Aysel, Aylin, Sevda, Sara, Anna, Mary, her mother, your sister, his wife, the girl, my aunt, my grandmother, her daughter, the woman, your teacher's wife".split(", ")[:-1],
          "he": "Ali, Kamran, Orkhan, Tom, John, your brother, her husband, the boy, my father, his son, the man, my grandfather, our uncle".split(", "),
          "they": "your cousins, the students, our neighbours, his sons, her parents, the boys, the girls, your friends, the teachers, my brothers".split(", ")}
FOOD = {"coffee": "milk, water, juice, lemonade", "tea": "milk, water, juice, lemonade", "fish": "meat, pizza, rice, chicken, soup", "cheese": "bread, chocolate, butter, fruit", "apples": "bananas, eggs, oranges, tomatoes", "football": "tennis, hockey, music, chess"}
THINGS = {"read": "the newspaper, a letter, the menu, a story", "cook": "the meat, lunch, some soup", "clean": "the bathroom, the car, the windows", "write": "a book, an email, a poem", "drink": "coffee, water, milk, orange juice",
          "eat": "an egg, a sandwich, fish, breakfast", "watch": "a film, the match, the news", "buy": "a ticket, new shoes, some milk, a car", "make": "coffee, a sandwich, dinner", "open": "the door, the box, the shop",
          "sell": "flowers, old books, the house", "learn": "French, a new song", "listen": "to the radio, to the teacher", "wear": "a hat, jeans, glasses", "carry": "the bags, a heavy box", "find": "the key, a flat, a hotel",
          "meet": "a neighbour, the new teacher", "ride": "a horse", "play": "tennis, the guitar, cards, computer games", "go": "to the cinema, to school, to the shop, to bed early", "wash": "the dishes, the clothes", "speak": "to the manager, English",
          "draw": "a horse, a house", "drive": "to the airport, a bus", "help": "the children, an old man", "study": "history, maths, French", "call": "the police, a taxi, the doctor", "teach": "English, history", "paint": "the kitchen, the wall",
          "pay": "for the tickets", "take": "the train, a photo", "tell": "the truth, a joke", "wait": "for the train, for a friend", "work": "in a bank, in an office", "walk": "home, in the park", "travel": "by plane, to Italy",
          "sleep": "on the sofa", "win": "the game", "build": "a school", "bring": "some food, the keys", "break": "a cup, the window", "give": "a party", "visit": "an old friend, the town"}
THINGS = {k: v.split(", ") for k, v in THINGS.items()}


def wider(r, words):
    """The same gaps with other words, now and then."""
    out = dict(words)
    for gap, more in MORE.items():
        if gap in out and r.random() < .7:
            out[gap] = r.choice(more)
    if "food" in out and r.random() < .7:
        out["food"] = r.choice(FOOD[out["food"]].split(", "))
    if "Job" in out:
        out["Jb"] = out["Job"].split(" ", 1)[1]
    if "Aj" in out:
        out |= {"Ajr": compare(out["Aj"], False), "Ajt": compare(out["Aj"], True)}
    if "Sd" in out:
        out["Sdl"] = form(out["Sd"], "ly")
    if words.get("V") in THINGS and r.random() < .6:
        out["O"] = r.choice(THINGS[words["V"]])
    old = words.get("S")
    if old and " " in old or old and old[0].isupper():
        kind = "they" if old in MANY else words["p"]
        if r.random() < .7:
            new = r.choice(PEOPLE[kind])
            for gap in ("S", "S2", "S3", "Sp", "my", "mine", "him"):
                out[gap] = out[gap].replace(old, new)
    return out


MADE_OF = {"Aj": ("Ajr", "Ajt"), "Lg": ("Lgx",), "Sd": ("Sdl",), "Lt": ("lt",), "An": ("Eat", "Ving", "Fo"), "Mk1": ("Mk3",)}  # gaps that are made of another one


@functools.cache
def patterns():
    """→ [(module, rule, wrong, [right])]"""
    rows = [l.strip().split("|") for l in FILE.read_text(encoding="utf8").split("\n") if l.strip() and l[0] != "#"]
    return [(int(m), rule, wrong, right.split(";")) for m, rule, wrong, right in rows]


def untouched():
    """→ [(module, sentence)]: right ones that it used to spoil."""
    rows = [l.strip().split("|") for l in FILE.with_name("duz.txt").read_text(encoding="utf8").split("\n") if l.strip() and l[0] != "#"]
    return [(int(m), t) for m, t in rows]


def agree(who, many):
    """am / was / do / have that fit, and those that do not."""
    i = who == "i"
    right = {"am": "am" if i else "are" if many else "is", "was": "were" if many and not i else "was", "do": "do" if many else "does", "have": "have" if many else "has"}
    wrong = {"am!": "is" if many else "are", "was!": "was" if right["was"] == "were" else "were", "have!": "has" if many else "have"}
    right |= {"like": "like" if many else "likes", "getx": "get" if many else "gets", "livex": "live" if many else "lives", "wantx": "want" if many else "wants"}
    return right | wrong


def reply(who, many):
    """"Is Leyla tired? Yes, she is." → the words of the answer: {he} {ham} {hdo}; {p}: the person in "…, isn't she?"."""
    p = who if who in ("i", "you", "we", "they", "he", "she") else "they" if many else "she" if who in ("Leyla", "Nigar", "my sister") else "he"
    h = {"i": "you", "you": "i"}.get(p, p)
    out = {"h" + k: w for k, w in agree(h, h not in ("he", "she")).items() if k[-1] != "!"}
    return out | {"him": {"i": "me", "he": "him", "she": "her", "we": "us", "they": "them"}.get(who, who), "he": h, "p": p, "hlike": "likes" if h in ("he", "she") else "like"}


def own(who):
    """my, mine, myself for this person; for a name my = mine = Leyla's. {selfx}: as learners say it."""
    h = reply(who, who in MANY)["p"]
    my = {"i": "my", "you": "your", "we": "our", "they": "their", "he": "his", "she": "her"}
    mine = {"i": "mine", "you": "yours", "we": "ours", "they": "theirs", "he": "his", "she": "hers"}
    himself = {"i": "myself", "you": "yourself", "we": "ourselves", "they": "themselves", "he": "himself", "she": "herself"}[h]
    bad = {"i": "meself", "you": "youself", "we": "ourself", "they": "theirselves", "he": "hisself", "she": "sheself"}[h]
    name = who + ("'" if who in MANY and who[-1] == "s" else "'s")  # my friends' coats
    return {"my": my.get(who, name), "mine": mine.get(who, name), "self": himself, "selfx": bad, "obj": {"i": "me", "you": "you", "we": "us", "they": "them", "he": "him", "she": "her"}[h]}


def verb(v, many, x):
    s, past, done, ing = ("does", "did", "done", "doing") if v == "do" else forms()["verbs"][v]
    out = {x: v, x + "s": s, x + "x": v if many else s, x + "d": past, x + "n": done, x + "g": ing}
    if past not in (regular(v)[1], v) and v != "do":
        out[x + "bad"] = regular(v)[1]
    return out


def put(pattern, words):
    t = re.sub(r"\{([^}]+)\}", lambda m: words[m[1]], pattern)
    t = re.sub(r"\bi\b", "I", t)
    return re.sub(r"(^|[.?!] )([a-z])", lambda m: m[1] + m[2].upper(), t)


def fillings(pattern):
    """Every way to fill the gaps of one pattern."""
    gaps = set(re.findall(r"\{([^}]+)\}", " ".join([pattern[2], *pattern[3]])))
    who = [w for w in WHO if "S3" not in gaps or w not in MANY] if gaps & {"S", "S3"} else WHO[1:] if "S2" in gaps else ["i", "you", "we", "they", "he", "she"] if "p" in gaps else WHO if gaps & {"my", "mine", "him", "self"} else [w for w in WHO if w in MANY] if "Sp" in gaps else [None]
    known = forms()["verbs"].keys() | {"do"}  # a small trial table lacks some
    do = [d for d in DO if d[0] in known] if any(g[0] in "VO" for g in gaps) else [None]
    made = [m for m in MADE if m[1] in known and ("T-" not in gaps or not m[2])] if any(g[0] in "TP" for g in gaps) else [None]
    names = [g for g in FREE if g in gaps or gaps & set(MADE_OF.get(g, ())) or g == "M" and "Mn" in gaps or g == "Job" and "Jb" in gaps]
    for w, d, m, free in itertools.product(who, do, made, itertools.product(*(FREE[n] for n in names))):
        words = dict(zip(names, free))
        if "Job" in words:
            words["Jb"] = words["Job"].split(" ", 1)[1]
        if "Aj" in words:
            words |= {"Ajr": compare(words["Aj"], False), "Ajt": compare(words["Aj"], True)}
        if "Lg" in words:
            words["Lgx"] = words["Lg"] + ("er" if words["Lg"][-1] != "e" else "r")
        if "Sd" in words:
            words["Sdl"] = form(words["Sd"], "ly")
        if "An" in words:
            eat = {"Cows": ("eat", "grass"), "Bees": ("make", "honey"), "Cats": ("drink", "milk"), "Birds": ("eat", "insects")}[words["An"]]
            words |= {"Eat": eat[0], "Ving": form(eat[0], "ing"), "Fo": eat[1]}
        if "Mk1" in words:
            words["Mk3"] = form(words["Mk1"], "en")
        if "Lt" in words:
            words["lt"] = words["Lt"]
        if "M" in words:
            words["Mn"] = {"can": "can't", "must": "mustn't", "should": "shouldn't"}[words["M"]]
        if w:
            words |= {"S": w, "S2": w, "S3": w, "Sp": w} | agree(w, w in MANY) | reply(w, w in MANY) | own(w)
            if re.search(r"\{S[23p]?\}", pattern[3][0]):  # my friends took off their coats; but Nigar room → Nigar's room
                words |= {k: own(words["p"])[k] for k in ("my", "mine")}
        if d:
            words |= verb(d[0], w in MANY, "V") | {"O": d[1]}
        if m:
            many = m[0].endswith("s")
            words |= {"T": m[0], "T-": m[0]} | {"T" + k: x for k, x in agree(m[0], many).items()} | verb(m[1], many, "P")
        if gaps <= set(words):
            yield words


def key(t, s="is"):
    """The sentence without capitals, marks and short forms."""
    t = re.sub(r"s'(?= \w)", "s_", t)  # my parents' car is not my parents car
    t = " ".join(long_form(split(t))).lower().replace("won't", "will not").replace("can't", "can not").replace("n't", " not")
    for short, full in (("'m", " am"), ("'re", " are"), ("'ve", " have"), ("'ll", " will"), ("'s", " " + s)):
        t = re.sub(short + r"\b", full, t)
    return " ".join(re.sub(r"[^\w ]", " ", t).split())


def same(t, answers):
    """Is it one of the answers? "He's" may be he is or he has."""
    return bool({key(t), key(t, "has")} & set(map(key, answers)))


TO_ONESELF = re.compile(r"\b(?:I (?:have )?\w+ (?:to )?me|We (?:have )?\w+ (?:to )?us)\b", re.I)  # "I told me that …" is no sentence


def make(pattern, words):
    """→ (module, rule, wrong sentence, [right ones]) or None when nothing went wrong ("he cut" → "he cut")."""
    module, rule, wrong, right = pattern
    a, b = put(wrong, words), [put(x, words) for x in right]
    if TO_ONESELF.search(b[0]):
        return None
    return None if key(a) in map(key, b) else (module, rule, a, b)


def every(module=None):
    for p in patterns():
        if module in (None, p[0]):
            yield from filter(None, (make(p, w) for w in fillings(p)))


def kept_back(sentence):
    """One sentence in six is never taught, so that the test has something new to ask."""
    return zlib.crc32(sentence.encode()) % 6 == 0


HELP = {"have", "has", "had", "do", "does", "did"}


DET = set("""a an the this that these those my your his her our their two three four five six many some any few both all other another every each no of most""".split())
LIKE_OLD = {"old", "new", "big", "small", "nice", "good", "blue", "black", "red", "white", "beautiful", "young", "clever", "expensive"}


def is_noun(b, j, many):
    """Two books, not "he books": the ending of a noun has a label of its own, as in the other examples."""
    if many and j and b[j - 1].lower() in ("that", "this", "a", "an", "every", "each", "another"):
        return False  # a shop that sells books
    low = [x.lower() for x in b[max(0, j - 2):j]]
    if many and "one of the " in " ".join(b[:j]).lower() and low and (low[-1][-3:] == "est" or low[0] == "most"):
        return True  # one of the best students, one of the most important days
    return bool(low) and (low[-1] in DET or low[-1] in LIKE_OLD and low[0] not in ("am", "is", "are", "was", "were"))


FORMS_OF = {"be": ("is", "are", "am", "was", "were"), "have": ("has", "had")}


def shifted(a, out):
    """Right at the end, but by moving every word one place on: makes from milk → is / made / from milk. Nobody can learn that."""
    low = [w.lower() for w in a]
    him = {"i": "me", "he": "him", "she": "her", "we": "us", "they": "them", "you": "you"}
    for i in range(len(a) - 1):
        new = out[i][5:] if out[i][:5] == "REPL:" else None
        if new and (low[i] == "that" and out[i + 1][:5] == "REPL:" and new in (low[i + 1], him.get(low[i + 1])) or out[i + 1] == "DEL" and new in FORMS_OF.get(low[i + 1], (low[i + 1], *map(lambda x: form(low[i + 1], x), ("ed", "s")))) and form(low[i], "base") != form(low[i + 1], "base")):
            return i  # that[you] you[to] take → that goes, take gets to; would[had] have[] → would goes, have → had
        if out[i][:5] == "REPL:" and (out[i + 1] == f"INS:{low[i]}" or out[i + 1] == "DEL" and out[i][5:] in forms()["verbs"] and out[i][5:] not in ("do", "have", "be") and form(low[i + 1], "base") == out[i][5:]):
            return i
    return None


def labels(wrong, right, passive=False):
    """The work of the model for this pair, found by trying: labels with fix(wrong, labels) == right, or None."""
    a, b = split(wrong), split(right)
    banned = set()

    @functools.cache
    def go(i, j):
        if i == len(a):
            return () if j == len(b) else None
        low, best = a[i].lower(), None
        ways = []
        if j < len(b) and low == b[j].lower():
            ways.append(("KEEP", 1, 1))
            if low in ("have", "has") and j + 1 < len(b) and b[j + 1].lower() == "had":  # I have this car for two years → have had
                ways.append((f"REPL:{low} had", 1, 2))
        if i + 1 < len(a) and j + 1 < len(b) and low == b[j + 1].lower() and a[i + 1].lower() == b[j].lower():
            ways.append(("SWAP", 2, 2))
        if j + 1 < len(b) and (low == b[j + 1].lower() or b[j].lower() in ("will", "would") and form_is(a[i], "base", b[j + 1]) and low in forms()["base"]) and f"INS:{b[j].lower()}" in LABELS:
            ways.append((f"INS:{b[j].lower()}", 1, 2))
        if j + 1 < len(b) and b[j].lower() == "to" and low != b[j + 1].lower() and form_is(a[i], "base", b[j + 1]):
            ways.append(("TO:base", 1, 2))
        if j < len(b) and low != b[j].lower():
            helped = {*HELP, "am", "is", "are", "was", "were", "be", "been", "being"} & {re.sub("n't$", "", x.lower()) for x in b[max(0, j - 4):j]}
            if (low in HELP or low in ("am", "is", "are", "was", "were", "be", "been", "being") or low in OWN or low in OWN.values()) and f"REPL:{b[j].lower()}" in LABELS:  # has for have is another word, not a form, as in the other examples
                ways.append((f"REPL:{b[j].lower()}", 1, 1))
            for x in ("base", "s", "ing", "pos", *(("en", "ed") if helped or passive else ("ed", "en"))):
                if f"FORM:{x}" in LABELS and form_is(a[i], x, b[j]) and not (x in ("s", "base") and is_noun(b, j, x == "s")):
                    ways.append((f"FORM:{x}", 1, 1))
            for x in ("pl", "sg"):
                if is_noun(b, j, x == "pl") and form_is(a[i], x, b[j]):
                    ways.append((f"FORM:{x}", 1, 1))
            if low.endswith("'s") and form_is(a[i], "sg", b[j]):
                ways.append(("FORM:sg", 1, 1))
            for x in ("adj", "ly", "er", "est"):
                if form_is(a[i], x, b[j]):
                    ways.append((f"FORM:{x}", 1, 1))
                elif x in ("er", "est") and j + 1 < len(b) and form_is(a[i], x, " ".join(b[j:j + 2])):  # expensiver → more expensive
                    ways.append((f"FORM:{x}", 1, 2))
            next_word = i + 1 < len(a) and low in ("to", "do", "does", "did") and any(form_is(a[i + 1], x, b[j]) for x in ("ing", "ed", "s"))  # "to take" → "taking": "to" goes, "take" changes
            if f"REPL:{b[j].lower()}" in LABELS and not next_word:
                ways.append((f"REPL:{b[j].lower()}", 1, 1))
            for n in (2, 3):  # "had to", "be able to"
                if j + n <= len(b) and f"REPL:{' '.join(b[j:j + n]).lower()}" in LABELS:
                    ways.append((f"REPL:{' '.join(b[j:j + n]).lower()}", 1, n))
        ways.append(("DEL", 1, 0))
        for name, n, m in ways:
            rest = go(i + n, j + m) if (i, name) not in banned else None
            if rest is not None:
                got = (name,) + ("KEEP",) * (n - 1) + rest
                cost = sum(x != "KEEP" for x in got)
                if best is None or cost < best[0]:
                    best = (cost, got)
        return best and best[1]

    out = go(0, 0)
    while out and (i := shifted(a, out)) is not None:  # the next best way without it
        banned.add((i, out[i]))
        go.cache_clear()
        out = go(0, 0)
    if (out is None or sum(x != "KEEP" for x in out) > 1) and "very much" not in wrong:  # or words that go to the end?
        for name in ("END", "END:to"):
            for i in range(len(a) - 2):
                for n in (4, 3, 2, 1):  # every morning: both words go to the end, as in the other lessons
                    way = ["KEEP"] * i + [name] * n + ["KEEP"] * (len(a) - i - n)
                    if len(way) == len(a) and [w.lower() for w in fix(a, way)[0]] == [w.lower() for w in b]:
                        return way
    if out and "REPL:be" in out and sum(x != "KEEP" for x in out) > 2:
        out = None  # will make for → will be made for: not every word one place on
    if out and [w.lower() for w in fix(a, list(out))[0]] == [w.lower() for w in b]:
        return list(out)
    both = [m for m in re.finditer(r"\b(?:(am|is|are|was|were|being|been|be) (?=sent\b|found\b|\w+(?:ing|ed)\b|sold\b|spoken\b|grown\b|eaten\b|made\b|written\b|kept\b|built\b|taught\b)|(have|has) (?=known\b))", right)]
    both = [m for m in both if not re.match(r"going to be ", right[m.end():])] or both  # is going to repair → is going to be repaired: "be" comes later, "is" stays
    if both:  # two things on one word: the ending first; of two places the one with less to do: it is getting late, it get dark
        found = [labels(wrong, right[:m.start()] + right[m.end():], not re.match(r"\w+ing\b", right[m.end():])) for m in both]
        return min((x for x in found if x), key=lambda x: sum(y != "KEEP" for y in x), default=None)
    for m in re.finditer(r"\b(?:have|has) (\w+)", right):  # lives here since three year → has lives → has lived
        for w in a:
            if w.lower() != m[1].lower() and form_is(w, "en", m[1]) and (found := labels(wrong, right[:m.start(1)] + w + right[m.end(1):])):
                return found
    return None


ONE = {"he", "she", "leyla", "murad", "nigar", "emin", "brother", "sister", "uncle", "father", "mother"}
TURNED = {"is": "are", "are": "is", "was": "were", "were": "was", "has": "have", "doesn't": "don't", "hasn't": "haven't", "my": "me", "our": "us", "their": "they", "his": "he"}
ON, AT = {"sunday", "monday", "saturday", "friday", "wednesday"}, {"five", "six", "seven", "eight", "nine", "ten"}


def worse(words, names, r):
    """One more mistake in a place that the first one left alone; learners seldom make only one."""
    low, ways = [w.lower() for w in words], []
    for i, (w, x) in enumerate(zip(low, names)):
        before, after = low[i - 1] if i else "", low[i + 1] if i + 1 < len(low) else ""
        if x != "KEEP" or i + 1 == len(low) or not i and w not in TURNED:
            continue
        if w in ("a", "an") and names[i + 1] == "KEEP" and after not in ("lot", "few", "little", "long"):
            ways.append((i, None, f"INS:{w}"))
        elif w in TURNED and f"REPL:{w}" in LABELS and not (w in ("is", "are", "was", "were") and "you" in (before, after)):
            ways.append((i, TURNED[w], f"REPL:{w}"))
        elif w in ("on", "at") and after in (ON if w == "on" else AT):
            ways.append((i, r.choice(["in", "at"] if w == "on" else ["in", "on"]), f"REPL:{w}"))
        elif before in ONE and (base := forms()["base"].get(w)) and base != w and form(base, "s") == w and w not in ("is", "has", "does"):
            ways.append((i, base, "FORM:s"))
        elif before in ("didn't", "doesn't", "don't") and w in forms()["verbs"]:
            ways.append((i, form(w, "ed" if before == "didn't" else "s"), "FORM:base"))
    if not ways:
        return None
    i, new, x = r.choice(ways)
    if new is None:
        return words[:i] + words[i + 1:], names[:i] + [x] + names[i + 2:]
    return None if new == low[i] else (words[:i] + [new] + words[i + 1:], names[:i] + [x] + names[i + 1:])


def joined(a, b, r):
    """Two sentences in one, each with its own mistake."""
    (w, x), (v, y) = a, b
    if w[-1] != "." or x[-1] != "KEEP" or len(w) + len(v) > 24:
        return None
    link = ["."] if v[-1] == "?" else r.choice([["."], ["and"], [",", "and"], [",", "but"], [","]])
    return w[:-1] + link + v, x[:-1] + ["KEEP"] * len(link) + y


def lessons(r, count):
    """→ (words, labels) for the training, as many from each pattern: the wrong sentence and now and then the right one,
    and for every third one the same with one more mistake, or together with another sentence."""
    seen = []
    for row in single(r, count):
        yield row
        if any(x != "KEEP" for x in row[1]) and r.random() < .35:
            more = worse(*row, r)
            if more and r.random() < .3:
                more = worse(*more, r) or more
            if more:
                yield more
                row = more
        if seen and r.random() < .3:
            both = joined(row, r.choice(seen), r) if r.random() < .5 else joined(r.choice(seen), row, r)
            if both:
                yield both
        if len(seen) < 3000:
            seen.append(row)
        else:
            seen[r.randrange(3000)] = row
        if r.random() < .2 and (long := longer(row, r)):
            yield long


BEFORE = ["I think", "I know", "I am sure", "You know that", "Sorry , but", "Well ,", "As you know ,"]
AFTER = [", but it is not a problem", ", but that is OK", ", and I am happy about it", ", so everybody is happy", ", and it is very important for us", ", I think"]


def longer(row, r):
    """The same mistake in a longer sentence: I think she go to school every day."""
    w, x = row
    low = [t.lower() for t in w]
    if len(w) > 11 or low[-1] != "." or "." in low[:-1] or "," in low or not (low[0] in ("i", "you", "he", "she", "we", "they", "my", "there", "his", "her", "our", "their") or w[0] in ("Leyla", "Murad", "Nigar", "Emin", "Ali", "Aysel", "Tom", "Sara")):
        return None
    if r.random() < .6:
        more = r.choice(BEFORE).split()
        return more + [w[0] if w[0] == "I" or w[0] not in ("You", "He", "She", "We", "They", "My", "There", "His", "Her", "Our", "Their") else low[0]] + w[1:], ["KEEP"] * len(more) + x
    more = r.choice(AFTER).split()
    return w[:-1] + more + w[-1:], x[:-1] + ["KEEP"] * len(more) + x[-1:]


# The further a module is from 89 of 90, the more lessons it gets (measured on fresh sentences with the model of ders-19)
WEIGHT = {**dict.fromkeys((9, 10, 11, 18, 20), 2.1), **dict.fromkeys((4, 14, 15, 16, 17, 21), 1.9), **dict.fromkeys((2, 3, 13), 1.7), **dict.fromkeys((1, 5, 6, 8, 12, 19, 22), 1.5)}


def single(r, count):
    total = sum(WEIGHT.get(p[0], 1) for p in patterns())
    yield from left_alone(r, min(round(count / total), 120))
    for p in patterns():
        rows = [(w, x) for w in fillings(p) for x in [make(p, w)] if x]
        rows = [(w, x) for w, x in rows if len(rows) < 12 or not kept_back(x[2])]  # of a handful none can be spared
        r.shuffle(rows)
        each = round(count * WEIGHT.get(p[0], 1) / total)
        rows = rows[:each] * max(1, min(each, 60) // max(1, len(rows)))  # a pattern with few words in it would be lost among millions
        for words, (_, _, wrong, right) in rows:
            if r.random() < .7:
                other = make(p, wider(r, words))
                if other and not kept_back(other[2]):
                    _, _, wrong, right = other
            found = labels(wrong, right[0])
            if found:
                yield split(wrong), found
            for good in right[1:] + right[:r.random() < .5]:  # the second right answers are what it doubts most
                yield split(good), ["KEEP"] * len(split(good))


def left_alone(r, each):
    """The right sentences of lessons/duz.txt, with other words each time; nothing in them is to be changed."""
    for module, text in untouched():
        rows = [w for w in fillings((module, "", text, [text])) if not kept_back(put(text, w))] or [next(fillings((module, "", text, [text])))]
        for _ in range(each):
            w = r.choice(rows)
            w = split(put(text, wider(r, w) if r.random() < .7 else w))
            yield w, ["KEEP"] * len(w)


def form_is(w, x, want):
    from .fix import form
    return form(w, x).lower() == want.lower()


def test(folder="out", count=2400, seed=1, part=0, parts=1, teacher=None):
    """→ {module: [corrected, asked, right ones left alone, right ones]}, [what went wrong]"""
    from .check import Teacher
    t, r = teacher or Teacher(folder, keep=2.), random.Random(seed)
    table, wrong = {}, []
    for p in patterns():
        rows = [x for x in (make(p, w) for w in fillings(p)) if x]
        rows = [x for x in rows if len(rows) >= 12 and kept_back(x[2])]
        r.shuffle(rows)
        for module, rule, a, b in rows[:max(1, count // len(patterns()))][part::parts]:
            n = table.setdefault(module, [0, 0, 0, 0])
            out = t.check(a)[0]
            ok = same(out, b) or bool(t.other) and same(t.other[0], b)
            n[0], n[1] = n[0] + ok, n[1] + 1
            left = t.check(b[0])
            fine = not left[1]
            n[2], n[3] = n[2] + fine, n[3] + 1
            if not ok:
                wrong.append((p[2], a, out, b[0]))
            if not fine:
                wrong.append(("DÜZGÜN: " + p[3][0], b[0], left[0], b[0]))
    return table, wrong


if __name__ == "__main__":
    table, wrong = test(*(sys.argv[1:2] or ["out"]))
    for m, (a, b, c, d) in sorted(table.items()):
        print(f"Modul {m}: səhvlərdən {a}/{b} düzəldi, düzgünlərdən {c}/{d} toxunulmadı")
