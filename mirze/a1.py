"""Rules for the other topics of A1: a / an / the, there is / it is, this / these, my / mine / 's, some / any, countable or not.

The same form as in grammar.py. Only patterns that are nearly always a mistake.
"""
import json
import re

from .tables import table
from .fix import forms
from .grammar import (ONE, is_name, ADJ, HELPERS, I_BE, KIND, LOOKS, MEALS, NOW_BE, OWNER, PERSON, START, WH, _small_words, base_of, is_base, plural_noun, subject)
from .tricky import END, JOBS, SPORTS
from .when import SAYS_ALWAYS
from .words import ACTION, DAYS, OFTEN, vowel_sound

NUMBERS = set("one two three four five six seven eight nine ten eleven twelve twenty".split())
SOME = NUMBERS | {"a", "an", "many", "some", "lots", "no", "several"}
PLACE = {"in", "on", "at", "near", "under", "behind", "between", "next", "opposite", "here", "there", "around"}
AIR = set("cold hot warm sunny windy cloudy rainy foggy dark late early far raining snowing".split())
# Things that a person has, and words for the family
THING = set("""book books bag bags car cars house houses flat phone phones pen pens room rooms name job dog cat coat jacket hat shoes shirt dress computer
laptop bike bicycle key keys umbrella watch glasses desk chair table parents children family wife husband birthday garden bedroom kitchen garage office school class lesson city
country food money hair eyes hands friends pencil notebook camera ball toys clothes letter address number tea coffee homework""".split()) | PERSON
MINE_OF = {"my": "mine", "your": "yours", "her": "hers", "our": "ours", "their": "theirs", "me": "mine", "you": "yours", "him": "his", "us": "ours", "them": "theirs"}
MY_OF = {"i": "my", "me": "my", "mine": "my", "you": "your", "yours": "your", "he": "his", "she": "her", "hers": "her", "we": "our", "ours": "our", "they": "their", "theirs": "their",
         "her's": "her", "our's": "our", "your's": "your", "their's": "their", "yours'": "your"}
NOT_COUNTED = set("advice information music homework money furniture luggage baggage bread equipment weather traffic news software electricity luck".split())
BEST = set("best worst biggest smallest tallest oldest youngest longest shortest largest highest cheapest fastest richest nicest hottest coldest".split())
LANDS = set("azerbaijan turkey georgia russia iran germany france italy spain england london baku paris istanbul ganja ankara moscow europe asia".split())
FAMILY = set("brother sister mother father wife husband son daughter parents".split())
GOOD = set("nice good beautiful great lovely lovely popular famous big small new old bad cheap expensive very wonderful quiet".split())


def article(w, low, q):
    n = len(low)
    for i in range(n - 1):
        x, nxt, then = low[i], low[i + 1], low[i + 2] if i + 2 < n else "."
        if x in ("a", "an") and nxt != "and" and not (i and w[i] == "A") and len(nxt) > 2 and nxt.isalpha() and nxt.isascii() and not w[i + 1].isupper() and nxt in _small_words() and nxt[0] != "h":
            right = "an" if vowel_sound(nxt) else "a"
            if x != right and not re.match(r"(uni|una|us|ur|ut|uk|ub|eu|ew)", nxt):
                return i, i + 1, [right], "a-an"
        if x == "a" and nxt in ("hour", "honest") or x == "an" and re.match(r"(uni(form|versity|on|t)|euro|use)", nxt):
            return i, i + 1, ["an" if x == "a" else "a"], "a-an"
        if x == "at" and nxt == "the" and (then in NUMBERS or then.isdigit()) and (i + 3 >= n or low[i + 3] in END | {"o'clock"}):
            return i + 1, i + 2, [], "artiq-artikl"
        if x == "at" and nxt == "the" and then in ("home", "night") and (i + 3 >= n or low[i + 3] in END | {"now", "today", "and", "but", "because"}):
            return i + 1, i + 2, [], "artiq-artikl"
        if x == "to" and nxt == "the" and then == "bed" and i and low[i - 1] in ("go", "goes", "going", "went", "gone") and (i + 3 >= n or low[i + 3] in END | {"at", "early", "late", "now", "and"}):
            return i + 1, i + 2, [], "artiq-artikl"
        if x in ("have", "has", "having", "had", "eat") and nxt in ("a", "the") and then in ("breakfast", "lunch", "dinner") and (i + 3 >= n or low[i + 3] in END | {"at", "with", "every", "in", "now", "and"}):
            return i + 1, i + 2, [], "artiq-artikl"
        if x == "to" and nxt == "the" and then == "work" and i and low[i - 1] in ("go", "goes", "going", "went", "come", "comes") and (i + 3 >= n or low[i + 3] in END | {"by", "at", "every", "on", "with", "and"}):
            return i + 1, i + 2, [], "artiq-artikl"
        if x == "a" and nxt in ("capital", "end", "beginning", "top") and then == "of" and i and low[i - 1] in ("is", "at", "what's", "it's") and (nxt != "capital" or w[i + 3][:1].isupper()):
            return i, i + 1, ["the"], "artikl-lazim"
        if x == "the" and nxt in LANDS and w[i + 1][:1].isupper() and then in END | NOW_BE | {"has", "in", "and", "last", "every", "for", "with"}:
            return i, i + 1, [], "artiq-artikl"
        if x == "to" and nxt == "the" and then == "school" and i and low[i - 1] in ("go", "goes", "going", "went") and i + 3 < n and low[i + 3] in ("by", "every"):
            return i + 1, i + 2, [], "artiq-artikl"
        if (x in ("off", "on") and i and low[i - 1] in ("turn", "switch") and nxt in ("light", "tv", "radio", "computer") or x in ("open", "close") and i < 3 and nxt in ("door", "window")) and then in END:
            return i + 1, i + 1, ["the"], "artikl-lazim"
        if x == "a" and nxt == "most" and then.isalpha() and "in" in low[i + 4:]:
            return i, i + 1, ["the"], "artikl-lazim"
        if x in ("the", "a", "an") and nxt in OWNER - {"her"}:
            return i, i + 1, [], "artiq-artikl"
        if x == "in" and nxt in ("morning", "afternoon", "evening") and then in END | {"and", "but", "i", "we", "he", "she"}:
            return i + 1, i + 1, ["the"], "artikl-lazim"
        if x in ("a", "an") and nxt in BEST and then.isalpha() and then not in ("friend", "friends", "seller", "man", "practice") and {"in", "of", "ever"} & set(low[i + 3:]):
            return i, i + 1, ["the"], "artikl-lazim"
        if x in NOW_BE and nxt in BEST and then.isalpha() and then not in forms()["base"] and then not in PLACE | END | {"friends", "of", "for", "when", "if", "to", "known", "served", "with", "and", "as"} and {"in", "of"} & set(low[i + 3:]):
            return i + 1, i + 1, ["the"], "artikl-lazim"
        if nxt in JOBS - {"cook"} and (x != "not" or i and low[i - 1] in NOW_BE) and then in END | {"in", "at", "and", "but", "because"}:
            s = subject(w, low, i) if q and i else None
            one_ = x in ("is", "am", "isn't", "not", "'m") or x.partition("'")[0] in I_BE and x.endswith(("'s", "'m")) or low[:1] == ["are"] and low[1] == "you" and i == 1 or low[:1] in (["is"], ["am"]) and i >= 1 and q and x in PERSON | {"he", "she"}
            if one_ and "or" not in low:
                return i + 1, i + 1, ["an" if vowel_sound(nxt) else "a"], "artikl-lazim"


def there_it(w, low, q):
    n = len(low)
    if q and low[0] in ("is", "are") and low[1] in ("a", "an", "any", "many") and low[2] != "of":
        k = next((k for k in range(3, n) if low[k] in PLACE), 0)
        if k and k <= 5 and n - 1 - k <= 4 and (low[k] in ("here", "there") or low[k + 1] in START or low[k + 1:k + 2] in (["here"], ["front"]) or w[k + 1][:1].isupper()) and not any(x in forms()["base"] or x == "possible" for x in low[2:k]) and not {"a", "an", "or", "than"} & set(low[k:]) and not set(low[2:k]) & (ADJ - KIND) - {"old", "young"} and not any(x in HELPERS | NOW_BE for x in low[2:k]):
            return 1, 1, ["there"], "there-it"
    if not q and low[0] == "has" and low[1] in SOME and {"in", "near", "on", "under", "behind"} & set(low[3:6]) and not any(x in I_BE for x in low[1:4]):
        return 0, 1, ["there", "is" if low[1] in ("a", "an", "one") else "are"], "there-it"  # has a big tree in front of our house
    if q and low[:2] == ["it", "is"] and low[2] in ("a", "an") and low[-2] in ("here", "near") and n <= 9:
        return 0, 2, ["is", "there"], "there-it"  # it is a hospital near here?
    if not q and low[0] in ("in", "on", "near", "at"):
        i = next((i for i in range(2, min(6, n - 2)) if low[i:i + 2] == ["there", "not"] and low[i + 2] in ("a", "an", "any", "many")), 0)
        if i:
            return i + 1, i + 1, ["is" if low[i + 2] in ("a", "an") else "are"], "be-lazim"
    if low[0] in ("there", "there's"):
        k = 1 + (low[0] == "there" and low[1] == "is")
        k += low[k] in ("very", "so", "too", "quite", "really") and low[k + 1] in AIR
        if low[k] in AIR | DAYS and low[k + 1] in END | PLACE | {"today", "now", "outside", "from", "to", "this", "again", "tonight"} or low[k + 1] == "o'clock":
            return 0, 1 + (k > 1 and low[1] == "is"), ["it", "is"], "there-it"
        if low[0] == "there" and low[1] == "not" and low[2] in ("a", "an", "any", "many", "enough"):
            return 1, 2, ["is" if low[2] in ("a", "an") else "are" if low[2] == "many" or plural_noun(low[3]) else "is", "not"], "be-lazim"
        if low[1] == "is" and low[2] in NUMBERS - {"one"} and plural_noun(low[3]):
            return 1, 2, ["are"], "be-uygunluq"
        if low[1] in ("have", "has") and low[2] in SOME:
            return 1, 2, ["is" if low[2] in ("a", "an", "one") else "are"], "there-it"
        if q and low[1] in NOW_BE and not {",", ".", "and", ":", "-"} & set(low):
            return 0, 2, [low[1], "there"], "sual-sirasi"
        if low[1] in NOW_BE and low[2] in GOOD | {"important", "difficult", "easy", "hard", "possible", "impossible", "dangerous", "interesting"} and low[3] == "to":
            return 0, 2, ["it", "is"], "there-it"
    if low[:4] == ["how", "far", "there", "is"] or low[:4] == ["how", "far", "is", "there"]:
        return 2, 4, ["is", "it"], "it-lazim"
    if low[:4] == ["what", "time", "is", "there"] and low[4] in ("?", "now"):
        return 3, 4, ["it"], "it-lazim"
    if q and low[0] in ("has", "have") and low[1] in ("a", "an", "any") and {"in", "near", "here", "on"} & set(low[3:6]) and not {"been", "got", "ever"} & set(low) and not any(x in forms()["base"] for x in low[3:]):
        return 0, 1, ["is" if low[1] in ("a", "an") else "are", "there"], "there-it"
    if q and low[0] == "how" and low[1] in ("many", "much") and not {"do", "does", "did", "you"} & set(low[:5]):
        for i in range(3, min(5, n - 1)):
            if low[i] == "there" and low[i + 1] in NOW_BE:
                return i, i + 2, [low[i + 1], "there"], "sual-sirasi"
    if not q and "there" not in low and low[0] in ("in", "on", "near", "under", "behind") and low[1] in OWNER | {"the", "this"} and "opinion" not in low[:4]:
        for i in range(3, min(6, n - 2)):
            if low[i] in ("is", "are", "has", "have") and low[i + 1] in SOME | {"any"} and not any(x in HELPERS | END | I_BE.keys() for x in low[2:i]) and (low[i] in NOW_BE or low[i + 1] != "to"):
                be = low[i] if low[i] in NOW_BE else "is" if low[i + 1] in ("a", "an", "one") else "are"
                return i, i + 1, ["there", be], "there-it"


SMALL = {}


def one_and_many(x):
    """A noun that has a usual plural: picture, cake."""
    from .fix import plural
    if not SMALL:
        SMALL.update(table("small.json"))
    return None if not x.isalpha() or x in ("yourself", "morning", "evening", "afternoon", "night", "up", "day") or x in forms()["verbs"] and x not in THING | {"picture", "cake", "film", "question", "sandwich"} or plural_noun(x) or x in ADJ | LOOKS | KIND | HELPERS | OFTEN | SPORTS | PLACE else plural(x) if SMALL.get(plural(x), 0) >= 30 else None


def this_these(w, low, q):
    n, one = len(low), {"these": "this", "those": "that"}
    if q and low[0] in ("is", "are") and low[1] in ("these", "those", "this", "that") and low[2] in OWNER and low[4] == "?":
        many = plural_noun(low[3])
        be, th = ("are", {"this": "these", "that": "those"}.get(low[1], low[1])) if many else ("is", one.get(low[1], low[1]))
        if low[:2] != [be, th] and (many or not low[3].endswith("s")):
            return 0, 2, [be, th], "this-these"
    for i in range(n - 1):
        if low[i] == "this" and low[i + 1] in ("jeans", "trousers", "glasses", "shorts", "scissors", "clothes", "shoes", "boots", "gloves", "socks", "children"):
            return i, i + 1, ["these"], "this-these"
    for i in range(n - 2):
        if low[i] in one and (many := one_and_many(low[i + 1])):
            if low[i + 2] in ("is", "isn't", "was", "wasn't", "has", "doesn't"):
                return i, i + 1, [one[low[i]]], "this-these"
            if i and low[i + 2] in END | {"very", "in", "on", "at", "and", "but", "because", "for", "from"} and (is_base(low[i - 1]) or low[i - 1] in ("like", "of", "for", "with", "at", "in", "on", "want", "buy")) \
                    and low[i + 1] not in ("two", "way", "present", "one", "last", "first", "past", "kind", "kinds"):
                return i + 1, i + 2, [many], "cem"


def whose_is_it(w, low, q):
    n = len(low)
    for i in range(n - 1):
        if low[i] in ("nobody", "nothing") and low[i + 1] == "not":
            return i + 1, i + 2, [], "no-not"
        if low[i] in OWNER and low[i + 1] == "hairs" and low[i + 2] == "are":
            return i + 1, i + 3, ["hair", "is"], "tek"
        if i and low[i] == "never" and low[i + 1] in NOW_BE and i + 2 < n and low[i + 2] not in END and (s := subject(w, low, 0)) and s[0] == i and not q:
            return i, i + 2, [low[i + 1], "never"], "zerf-yeri"
    for i in range(n - 1):
        x, nxt = low[i], low[i + 1]
        if x == "the" and low[i + 2:i + 3] == ["of"] and i + 4 < n and (nxt == "name" and low[i + 3] in OWNER and low[i + 4] in PERSON and low[i + 5:i + 6] and low[i + 5] in NOW_BE or nxt in THING and low[i + 3] in OWNER and low[i + 4].removesuffix("'s") in PERSON and low[i + 4].endswith("'s") and (i + 5 == n or low[i + 5] in END | NOW_BE)):
            return i, i + 5, [low[i + 3], low[i + 4].removesuffix("'s") + "'s", nxt], "yiyelik-s"  # the name of my wife is Anna, the bag of my brother's
        if x == "the" and nxt in THING | {"lamp"} and low[i + 2:i + 3] == ["of"] and i + 4 <= n and is_name(w[i + 3]) and low[i + 4:i + 5] in (["?"], ["."]) and low[i - 1:i] in (["this"], ["that"], ["is"]) and w[i + 3] not in ("English", "London", "God"):
            return i, i + 4, [w[i + 3] + "'s", nxt], "yiyelik-s"
        if x == "the" and nxt in THING - {"name", "birthday", "children", "family", "city", "country", "school", "class", "eyes", "hands"} - PERSON - {"parents", "friends", "wife", "husband"} \
                and low[i + 2:i + 3] == ["of"] and i + 5 <= n and low[i + 3] in OWNER and low[i + 4] in PERSON | {"parents", "friends"} and (i + 5 == n or low[i + 5] in END | NOW_BE | {"was", "were", "in", "on", "and"}):
            return i, i + 5, [low[i + 3], low[i + 4] + ("'" if low[i + 4].endswith("s") and low[i + 4] != "boss" else "'s"), nxt], "yiyelik-s"
        if x == "the" and nxt in THING - {"boss"} and low[i + 2:i + 3] == ["of"] and i + 3 < n and low[i + 3] in ("i", "me", "you", "he", "him", "she", "her", "we", "us", "they", "them") and (i + 4 == n or low[i + 4] in END | NOW_BE):
            return i, i + 4, [{"him": "his", "her": "her", "us": "our", "them": "their"}.get(low[i + 3]) or MY_OF[low[i + 3]], nxt], "my-mine"
        if x.endswith("s's") and plural_noun(x[:-2]) and x[:-3] in PERSON | {"parent", "neighbour", "friend"}:
            return i, i + 1, [x[:-1]], "yiyelik-s"
        if is_name(w[i]) and nxt in ("car", "house", "mother", "father", "brother", "sister", "room", "wife", "husband", "parents", "bag", "job", "dog", "cat") and not re.search(r"(an|ese|ish|ic|im|yle|ch)$", x) and (i + 2 == n or low[i + 2] in NOW_BE | END) and (not i or low[i - 1] in NOW_BE | {"with", "in", "to", "at", "from", "of", "like", "love", "know", "see"}):
            return i, i + 1, [w[i] + "'s"], "yiyelik-s"
        if x in ("mine", "yours", "hers", "ours", "theirs", "her's", "our's", "your's", "their's") and (nxt in THING or nxt in KIND | GOOD - {"very"} and i + 2 < n and low[i + 2] in THING) and nxt not in ("watch", "name"):
            return i, i + 1, [MY_OF[x]], "my-mine"
        if x in ("her's", "our's", "your's", "their's"):
            return i, i + 1, [MINE_OF[MY_OF[x]]], "my-mine"
        if x in ("you", "she", "he", "they", "we", "i") and i and not (low[i - 1] == "of" and i > 1 and low[i - 2] in NUMBERS | {"both", "all", "some", "most", "any", "none", "many", "each"}) and (nxt == "name" and low[i - 1] in ("is", "'s", "what's") or nxt in THING - {"name", "watch", "book", "phone", "dress", "house", "number", "address", "hands", "eyes", "table", "coat", "water", "food"} \
                and low[i - 1] in ("with", "in", "of", "from", "at", "near", "love", "loves", "like", "likes", "is", "are")) and not (q and low[i - 1] in NOW_BE and nxt != "name"):
            return i, i + 1, [MY_OF[x]], "my-mine"
        if x in ("him", "them", "us", "he", "they", "we") and nxt in FAMILY and i and (low[i - 1] in ("like", "know", "love", "see", "with", "is", "are", "of", "for", "to") or low[i - 1] == "and" and i > 1 and low[i - 2] in I_BE and x == low[i - 2]):
            return i, i + 1, [{"him": "his", "them": "their", "us": "our"}.get(x) or MY_OF[x]], "my-mine"
        if q and x in ("they", "we", "you") and nxt in ("names", "name") and low[i - 1] in NOW_BE and i:
            return i, i + 1, [MY_OF[x]], "my-mine"
        if x in ("friend", "friends") and nxt == "of" and i and not {"make", "made", "making"} & set(low) and low[i + 2] in ("me", "you", "him", "her", "us", "them") and low[i - 1] in SOME | {"good", "old", "best", "close"} and (i + 3 == n or low[i + 3] in END):
            return i + 2, i + 3, [MINE_OF[low[i + 2]]], "my-mine"
        if x in ("my", "your", "her", "our", "their") and nxt in END and i:
            thing = set(low[:i]) & THING
            if low[i - 1] in NOW_BE | {"isn't", "aren't"} and (x != "her" or thing) or q and low[0] in ("is", "are") and low[i - 1] in THING and low[1] in START:
                return i, i + 1, [MINE_OF[x]], "my-mine"


ANY = {"nobody": "anybody", "nothing": "anything", "nowhere": "anywhere"}
ANY_OF_SOME = {"something": "anything", "somebody": "anybody", "someone": "anyone", "somewhere": "anywhere"}


def nothing_twice(w, low, q):  # I didn't see nobody, I don't want something
    if low[0] in ("nobody", "nothing") and low[1] in ("doesn't", "don't") and is_base(low[2]) or low[0] in ("nobody", "nothing") and low[1] in ("doesn't", "don't") and low[2] in ("like", "have"):
        return 1, 3, ["has" if low[2] == "have" else forms()["verbs"][low[2]][0]], "some-any"
    if q and "some" in low and (low[0] in ("have", "has") and "got" in low or low[0] in ("do", "does") and "have" in low):
        i = low.index("some")
        if low[i - 1] in ("got", "have") and low[i + 1].endswith("s") and low[i + 1][:-1] in PERSON or low[i + 1] == "children":
            return i, i + 1, ["any"], "some-any"
    for i in range(1, len(low) - 1):
        if low[i] in ANY and low[i - 2:i] == ["not", "doing"]:
            return i, i + 1, [ANY[low[i]]], "some-any"
        if low[i] in ANY:
            got = low[i - 1] in ("got", "been") and low[i - 2] not in ("ain't",)
            if low[i - 1] in ("pretend", "believe") or low[i - 1] not in forms()["verbs"] and low[i - 1] not in forms()["base"] and not got and low[i - 1] not in ("isn't", "aren't", "wasn't"):
                continue
            for k in range(max(0, i - 2), i):
                if (low[k].endswith("n't") or low[k] == "never") and not END & set(low[k:i]) and not {"but", "that", "know", "think", "if", "because", "say"} & set(low[k + 2:i]) and low[i + 1] not in ("but",):
                    return i, i + 1, [ANY[low[i]]], "some-any"
        if low[i] in ("somebody", "someone") and low[i - 2:i] in (["don't", "know"], ["doesn't", "know"]) and low[i + 1] in END | {"here", "there", "in"} and "if" not in low:
            return i, i + 1, [ANY_OF_SOME[low[i]]], "some-any"
        if low[i] in ANY_OF_SOME and low[i + 1] in END and not q and low[i - 1] in ("want", "need", "have", "see", "buy", "hear", "eat") and low[i - 2] in ("don't", "doesn't", "didn't") and "if" not in low and "when" not in low:
            return i, i + 1, [ANY_OF_SOME[low[i]]], "some-any"


def not_counted(w, low, q):  # a good advice, informations
    for i, x in enumerate(low[:-1]):
        if x in NUMBERS - {"one"} and low[i + 2] in END | PLACE - {"next", "around"} | {"and", "but"} and low[i + 1] not in ("times", "fish", "sheep", "per", "anyway", "euro", "hundred", "thousand", "million", "billion", "dozen", "fifteen", "thirty", "forty", "fifty", "twenty", "ten", "five") and len(low[i + 1]) > 2 and ((many := one_and_many(low[i + 1])) or low[i + 1] in ("bus", "person")):
            return i + 1, i + 2, [many or {"bus": "buses", "person": "people"}[low[i + 1]]], "cem"
        if low[i:i + 4] == ["a", "lot", "of", "works"]:
            return i + 3, i + 4, ["work"], "tek"
        if x == "much" and (low[i + 1] in ("people", "children", "friends", "books") or low[i + 1][-1:] == "s" and low[i + 1][:-1] in THING | {"apple", "egg", "student", "day", "language", "question", "word", "flower", "country", "mistake", "shop"}) and low[i + 1] not in ("glasses",) and (not i or low[i - 1] not in ("as", "very", "pretty", "that")):
            return i, i + 1, ["many"], "many-much"
        if x == "many" and low[i + 1] in NOT_COUNTED | {"time", "water", "work", "help", "milk", "rice", "sugar", "salt"} - {"bread"} and low[i + 2] in END | {"do", "does", "in", "on", "for", "today", "is", "have", "at"} and low[i - 1] != "the":
            return i, i + 1, ["much"], "many-much"
        if x.endswith("s") and x[:-1] in NOT_COUNTED - {"new", "bread"} and x != "news":
            return i, i + 1, [x[:-1]], "tek"
        if x in ("a", "an"):
            if low[i + 1] == "little" or i and low[i - 1] == "lot":
                continue  # a little money is right
            k = i + 1 + (low[i + 1] in KIND | GOOD | {"useful", "important"})
            if low[k] in NOT_COUNTED and low[k + 1:k + 2] and low[k + 1] in END | {"about", "for", "from", "on", "to", "today", "and"}:
                return i, i + 1, [], "artiq-artikl"


def now_or_always(w, low, q):
    text = " ".join(low)
    s = subject(w, low, 0)
    known = forms()["verbs"]
    if q:  # what are you usually having for breakfast?
        k = 1 if low[0] in WH else 0
        s = subject(w, low, k + 1) if low[k] in NOW_BE else None
        j = k + 1 + s[0] if s else 0
        if s and low[j] in ("usually", "often", "normally") and (b := "have" if low[j + 1] == "having" else base_of(low[j + 1], 3)):
            return k, j + 2, ["does" if s[1] == "is" else "do", *w[k + 1:j], low[j], b], "zaman-adet"
        s = subject(w, low, k + 1) if low[k] in ("do", "does") else None
        j = k + 1 + s[0] if s else 0
        if s and not SAYS_ALWAYS.search(text) and (low[j] == "enjoy" and low[j + 1] in ("the", "this", "your") and low[j + 2] in ("party", "film", "meal", "concert", "game", "food", "music", "trip")
                                                   or k and low[j] in ("wear", "carry", "drive", "cook", "eat") and "today" in low[j:]):
            return k, j + 1, [s[1], *w[k + 1:j], known[low[j]][3]], "zaman-indi"
        return None
    if s and (low[s[0]:s[0] + 2] == [s[1], "not"] or low[s[0]] in ("isn't", "aren't")):
        j = s[0] + 1 + (low[s[0] + 1] == "not")
        if low[j] in ("usually", "often", "normally") and (b := "have" if low[j + 1] == "having" else base_of(low[j + 1], 3)):
            return s[0], j + 2, ["doesn't" if s[1] == "is" else "don't", low[j], b], "zaman-adet"
    for i in (0, 1):  # I'm not often watching TV
        who, _, be = low[0].partition("'")
        if not i and who in I_BE and be in ("m", "s", "re") and low[1] == "not" and low[2] in ("usually", "often", "normally") and (b := base_of(low[3], 3)):
            return 0, 4, [who, "doesn't" if I_BE[who] == "is" else "don't", low[2], b], "zaman-adet"
    if s and low[s[0]] == s[1] and low[s[0] + 1] == "always" and (b := base_of(low[s[0] + 2], 3)) in ("eat", "drink", "read", "go", "wash", "get", "watch") and re.search(r"\b(in the (morning|evening|afternoon)|at (night|\w+ o'clock))\b", text):
        return s[0], s[0] + 3, ["always", known[b][0] if s[1] == "is" else b], "zaman-adet"
    if s and low[s[0]] == s[1] and low[s[0] + 1] == "speaking" and low[s[0] + 3:s[0] + 4] == ["languages"] and "now" not in low:
        return s[0], s[0] + 2, ["speaks" if s[1] == "is" else "speak"], "zaman-adet"
    if re.search(r"\bevery (\w+ )?(minutes?|hours?)\b", text) and not re.search(r"\b(now|today|this|these days|at the moment)\b", text):
        for i in range(1, len(low) - 3):
            if low[i] in ("is", "are") and (b := base_of(low[i + 1], 3)) in ACTION and low[i + 1] not in ("getting", "growing"):
                return i, i + 2, [known[b][0] if low[i] == "is" else b], "zaman-adet"
    if s and low[s[0]] in ("don't", "doesn't") and low[s[0] + 1] in ("work", "study", "cook", "drive", "wear", "travel", "play", "stay") and re.search(r"\b(today|this week|this month)\b", text) and "because" in low and not SAYS_ALWAYS.search(text) and "if" not in low:
        return s[0], s[0] + 2, [*(["am", "not"] if s[1] == "am" else [s[1] + "n't"]), known[low[s[0] + 1]][3]], "zaman-indi"
    if s and low[s[0]] in NOW_BE and low[s[0] + 1] in ("always", "usually", "often") and low[s[0] + 2] == "having" and (MEALS | {"coffee", "tea"}) & set(low[s[0] + 3:]) and re.search(r"\b(after|before|at|with|in the|for)\b", text):
        return s[0], s[0] + 3, [low[s[0] + 1], "has" if s[1] == "is" else "have"], "zaman-adet"
    m = re.match(r"the (earth|moon|planets|sun) (is|are) (moving|going|turning|rising|setting|travelling) (round|around|in the (east|west))\b", text)
    if m and "now" not in low:
        b = base_of(m[3], 3)
        return 2, 4, [forms()["verbs"][b][0] if m[2] == "is" else b], "zaman-adet"
    if s and re.search(r"\bthis (week|month) \.", text) and low[s[0]] in {v if s[1] != "is" else forms()["verbs"][v][0] for v in ("stay", "live", "travel", "visit", "learn", "build", "paint", "study", "write")} \
            and not set(OFTEN) & set(low):
        b = low[s[0]] if s[1] != "is" else base_of(low[s[0]], 0)
        return s[0], s[0] + 1, [s[1], forms()["verbs"][b][3]], "zaman-indi"


A1 = [article, there_it, this_these, whose_is_it, nothing_twice, not_counted, now_or_always]
