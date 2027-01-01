"""Seven mistakes that a learner's own hundred sentences showed: can to swim, don't to run, let's to go, I am born,
in the table, tomorrow is going to rain, we have much homework."""
import re

from .noise import MODAL, NOT, Item, change, free, places, text
from .fix import compare
from .words import UNCOUNTABLE, vowel_sound

WEATHER = re.compile(r"\bit(?:'s| is|'ll| will) (?:going to |probably )?(?:rain|snow|raining|snowing)\b", re.I)
TIMES = ["Tomorrow", "Tomorrow", "Tomorrow", "Tonight", "Today", "This evening", "Next week", "On Sunday", "On Friday", "In the evening"]
SURFACE = set("table desk floor wall sofa shelf chair bench plate roof carpet".split())
HAVING = set("have need drink spend want eat earn make buy get do save take use".split())
MUCH = re.compile(r"\b(have|has|had|need|needs|needed|drinks?|drank|spends?|spent|wants?|eats?|ate|earns?|makes?|made|got|do|does|did) much (?!of\b|more\b|less\b|better\b|to\b|in\b|for\b|about\b|the\b|as\b)[a-z]+", re.I)
COUNT = set("two three four five six seven eight nine ten eleven twelve twenty thirty many several".split())


def says_much(t):
    """"We had much snow": found in the collection, but not what a beginner should learn."""
    return bool(MUCH.search(t)) and not NOT.search(t) and not t.endswith("?") and not re.search(r"\b(so|too|very|how|as|if|hardly|that) much\b", t, re.I)


def put(s, i, w):
    s.insert(i, Item(w, w, "", "", -1, "DEL"))
    return True


def put_to(s, i):
    return put(s, i, "to")


def we_teacher(s, r):  # we are a teacher, they are doctor
    for i in places(s, r, lambda i: s[i].tag == "NNS" and s[i].dep == "attr" and 1 < i < 4 and s[i - 1].low in ("are", "were", "not", "aren't") and (s[0].low in ("we", "they") or s[0].tag == "NNS" or s[1].tag == "NNS")):
        one = s[i].lemma
        if one != s[i].low and change(s, i, one, "FORM:pl"):
            return put(s, i, "an" if vowel_sound(one) else "a") if r.random() < .6 else True


def have_years(s, r):  # I have 15 years old
    for i in places(s, r, lambda i: s[i].low in ("am", "is", "are", "was", "were") and [x.low for x in s[i + 2:i + 4]] in (["years", "old"], ["year", "old"])):
        w, who = s[i].low, s[i - 1].low if i else s[i + 1].low
        return change(s, i, "had" if w[0] == "w" else "has" if w == "is" else "have", f"REPL:{w}")


def more_tall(s, r):  # more tall than me, the most tall
    for i in places(s, r, lambda i: s[i].tag in ("JJR", "JJS") and s[i].low.endswith(("er", "est", "better", "worse", "best", "worst")) and s[i].low not in ("other", "rather", "best")):
        adj, best = {"better": "good", "worse": "bad", "worst": "bad"}.get(s[i].low, s[i].lemma), s[i].tag == "JJS"
        if i == 0 or adj == s[i].low or adj.endswith("er") and not adj.endswith("ever") or compare(adj, best) != s[i].low or adj in ("eld", "det", "for", "inn", "low" if best else ""):
            continue
        return change(s, i, adj, "FORM:est" if best else "FORM:er") and put(s, i, "most" if best else "more")


def very_like(s, r):  # I very like chocolate
    for i in places(s, r, lambda i: s[i].low == "very" and i > 2 and i == len(s) - 3 and s[i + 1].low == "much" and s[-1].w in ".!" and free(s, i, i + 1, i + 2)):
        k = 0 if NOT.search(text(s)) else next((k for k in range(1, i) if s[k].lemma in ("like", "love", "enjoy", "want", "miss", "hate") and s[k].tag in ("VBP", "VBZ", "VBD") and s[k - 1].low not in ("n't", "not")), 0)
        if k and free(s, k):
            del s[i:i + 2]
            s[-1].label = "INS:very much"
            return put(s, k, "very")


def a_two(s, r):  # she has a two sisters
    def test(i):
        if s[i].low not in COUNT or i and (s[i - 1].tag in ("DT", "PRP$", "CD", "POS", "JJ", "WDT") or s[i - 1].low in ("how", "so", "too", "very", "as", "not", "about", "than", "these", "those", "a", "an")):
            return False
        j = i + 2 if i + 2 < len(s) and s[i + 1].tag == "JJ" else i + 1
        return j + 1 < len(s) and s[j].tag == "NNS" and s[j + 1].tag not in ("NN", "NNS", "NNP", "JJ", "HYPH", "POS")
    for i in places(s, r, test):
        if i == 0:
            s[0].w = s[0].low
            return put(s, 0, "A")
        return put(s, i, "an" if vowel_sound(s[i].w) else "a")


def can_to(s, r):  # she can to swim, must I to go?
    if r.random() < .5:  # there are very many such sentences
        return False
    for i in places(s, r, lambda i: s[i].tag == "VB" and s[i].low.isalpha() and i and free(s, i)):
        for k in range(max(0, i - 3), i):
            if s[k].low in MODAL and s[k].head is s[i] and (k == i - 1 or all(x.tag in ("PRP", "NN", "NNP", "NNS", "RB", "DT", "PRP$") for x in s[k + 1:i])) and not (k > 1 and s[k - 2].low in ("what", "all", "everything")):
                return put_to(s, i)


def dont_to(s, r):  # don't to run here; I don't to like it
    for i in places(s, r, lambda i: i and s[i].tag in ("VB", "VBP") and s[i].low.isalpha() and s[i - 1].low in ("don't", "doesn't", "didn't") and free(s, i)):
        if i == 1 or r.random() < .35:
            return put_to(s, i)


def lets_to(s, r):  # let's to go home
    for i in places(s, r, lambda i: i and s[i].tag in ("VB", "VBP") and s[i].low.isalpha() and s[i - 1].low == "let's" and free(s, i)):
        return put_to(s, i)


def am_born(s, r):  # I am born in May
    for i in places(s, r, lambda i: s[i].low in ("was", "were") and i and i + 1 < len(s) and "born" in (s[i + 1].low, *(x.low for x in s[i + 2:i + 4])) and not {"babies", "children", "people", "animals", "kittens", "puppies"} & {x.low for x in s}):
        near = [x.low for x in s[max(0, i - 1):i + 2]]
        return change(s, i, "are" if s[i].low == "were" else "am" if "i" in near else "is", f"REPL:{s[i].low}")


def in_table(s, r):  # put it in the table
    for i in places(s, r, lambda i: i and s[i].low == "on" and i + 2 < len(s) and s[i + 1].low in ("the", "my", "your", "his", "her", "our", "their", "this", "that") and s[i + 2].low in SURFACE):
        if s[i + 2].low in ("chair", "sofa") and re.search(r"\b(sit|sits|sat|sitting|sleep|sleeps|slept|sleeping|fell|asleep)\b", text(s), re.I):
            continue  # one can sit in a chair
        return change(s, i, "in", "REPL:on")


def tomorrow_rains(s, r):  # tomorrow is going to rain
    m = WEATHER.match(text(s))
    if not m or s[0].label != "KEEP" or len(s) > 11 or any(x.w in ",;" for x in s):
        return False
    last = [x.low for x in s[-2:-1]]
    if last and last[0] in ("tomorrow", "tonight", "today") and s[-1].w in ".!":
        when = [s.pop(-2).w.capitalize()]
    elif re.search(r"\b(tomorrow|tonight|today|yesterday|now|soon|week|evening|morning|night|\w+day|until|before|when|if)\b", text(s), re.I):
        return False
    else:
        when = r.choice(TIMES).split()
    w = s[0].low
    if w == "it":
        del s[0]
    else:
        s[0].w = {"it's": "is", "it'll": "will"}[w]
    s[0].label = "INS:it"
    s[:0] = [Item(x, x.lower()) for x in when]
    return True


def much_homework(s, r):  # we have much homework
    t = text(s)
    if NOT.search(t) or s[-1].w == "?":
        return False
    for i in places(s, r, lambda i: 1 < i + 1 < len(s) - 3 and s[i].low == "a" and s[i + 1].low == "lot" and s[i + 2].low == "of" and s[i + 3].low in UNCOUNTABLE and s[i - 1].lemma in HAVING and free(s, i, i + 1, i + 2, i + 3)):
        del s[i + 1:i + 3]
        return change(s, i, "much", "REPL:a lot of")


MORE = re.compile(r"^let's\b|\bborn\b|\bon (the|my|your|his|her|our|their|this|that) (table|desk|floor|wall|sofa|shelf|chair|bench|plate|roof|carpet)\b|^it('s| is|'ll| will) (going to )?(rain|snow)|\ba lot of (" + "|".join(sorted(UNCOUNTABLE)) + r")\b|^(we|they) (are|were) \w+s\b|\b(am|is|are|was) \w+ years old\b|\b\w+(er|est) (than|in)\b|\b(like|love|enjoy)s? .* very much\b", re.I)
# also right sentences that look like the mistakes above
WANTED = re.compile(MORE.pattern + r"|\b(is|are) born\b|\b(sit|sits|sat|sitting) in (the|a|my|his|her) (chair|armchair|sofa)\b|\b(was|were) (opening|buying|selling|closing|leaving|paying) |\ban? (two|three|four|five|six|seven|eight|nine|ten)\b", re.I)


def times(t):
    """How many times a sentence is used: only about 170 speak of rain or snow in this way."""
    return 14 if WEATHER.match(t) else 10 if re.match(r"(we|they) (are|were) (not )?\w+s\b", t, re.I) else 6 if re.search(r"\b(like|love|enjoy)s? .* very much\b", t) else 3 if MORE.search(t) else 1


MISTAKES = {can_to: 10, dont_to: 10, lets_to: 40, am_born: 60, in_table: 30, tomorrow_rains: 90, much_homework: 60,
            we_teacher: 60, have_years: 60, more_tall: 30, very_like: 90, a_two: 12}
