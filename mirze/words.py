"""Words, and the edits that the model can ask for.

The model reads a sentence word by word and gives each word one label:
  KEEP        the word is right
  DEL         take the word out
  SWAP        change places with the next word
  FORM:x      another form of the same word (see FORMS)
  REPL:x      write x instead
  INS:x       write x before this word
The rule to explain is found from the label and the words around it (rules.py),
so the model itself stays small.
"""
import re

# Letters of any language: Gəncə, Şəki and Günel are words too
WORD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*(?:(?<=s)['’](?=\s+[a-z]))?|\d+(?:[.,:]\d+)*|[^\w\s]|_")
FORMS = ["base", "s", "ed", "en", "ing", "pl", "sg", "ly", "pos"]
BE = ["am", "is", "are", "was", "were"]
DO = ["do", "does", "did", "don't", "doesn't", "didn't"]
PREPS = "to at in on for of with about from by than since".split()
INSERT = ["a", "an", "the", "to", "at", "in", "on", "for", "of", "with", "about", "from",
          "am", "is", "are", "was", "were", "do", "does", "did", "it", "not", "have"]
OWN = {"mine": "my", "yours": "your", "hers": "her", "ours": "our", "theirs": "their"}
REPLACE = (["a", "an", "the"] + BE + DO + ["has", "have", "hasn't", "haven't", "isn't", "aren't", "wasn't", "weren't"]
           + PREPS + ["many", "much", "few", "little", "who", "which", "that", "well", "went",
                      "i", "me", "my", "you", "it", "he", "him", "she", "her", "we", "us", "our", "they", "them", "their",
                      "your", "its", "there", "make", "made", "say", "said", "tell", "told",
                      "not", "some", "any", "this", "these", "those", *OWN])
LABELS = (["KEEP", "DEL", "SWAP"] + [f"FORM:{f}" for f in FORMS]
          + [f"INS:{w}" for w in INSERT] + [f"REPL:{w}" for w in dict.fromkeys(REPLACE)]
          # new ones go to the end: a model that knows the others goes on from there
          + ["INS:has", "INS:been", "INS:ago", "REPL:been", "REPL:yet", "REPL:a lot of",
             "INS:by", "INS:being", "REPL:being", "INS:will", "REPL:will", "REPL:won't", "REPL:will be", "REPL:be able to", "INS:be", "REPL:already", "INS:very much", "FORM:er", "FORM:est",
             # modules 7, 8, 9
             "INS:there", "INS:can", "INS:could", "INS:must", "INS:should", "INS:would",
             "REPL:can", "REPL:can't", "REPL:could", "REPL:couldn't", "REPL:must", "REPL:mustn't", "REPL:should", "REPL:shouldn't", "REPL:would", "REPL:wouldn't",
             "REPL:might", "REPL:had to", "REPL:be", "REPL:let's", "REPL:too", "REPL:either", "REPL:so", "REPL:neither",
             # modules 10, 11, 12; TO:base is two things on one word: wants going → wants to go
             "TO:base", "REPL:what", "REPL:how", "REPL:whose", "REPL:if", "REPL:not to", "REPL:says",
             # modules 13, 14
             "REPL:his", "REPL:myself", "REPL:himself", "REPL:herself", "REPL:itself", "REPL:yourself", "REPL:yourselves", "REPL:ourselves", "REPL:themselves",
             "REPL:makes", "REPL:making", "REPL:doing", "REPL:done", "REPL:having", "REPL:had", "REPL:take", "REPL:takes", "REPL:took", "REPL:taking", "REPL:taken",
             # modules 16-21. END: the word goes to the end of its part of the sentence, END:to: with "to" before it. FORM:adj: the plain adjective (sadly, taller → sad, tall)
             "END", "END:to", "FORM:adj", "INS:one", "INS:as", "INS:who", "INS:up", "INS:after",
             "REPL:every", "REPL:all", "REPL:one", "REPL:ones", "REPL:no", "REPL:none", "REPL:nobody", "REPL:nothing", "REPL:somebody", "REPL:something", "REPL:somewhere",
             "REPL:anybody", "REPL:anything", "REPL:anywhere", "REPL:everybody", "REPL:everything", "REPL:as", "REPL:still", "REPL:because", "REPL:until", "REPL:during", "REPL:while",
             "REPL:before", "REPL:after", "REPL:next to", "REPL:off", "REPL:up", "REPL:turn on", "REPL:turn off", "REPL:turned on", "REPL:turned off", "INS:yet",
             "REPL:down", "REPL:away", "REPL:out", "REPL:through", "REPL:or", "REPL:but", "REPL:tells", "INS:out", "INS:down", "INS:away", "REPL:over", "INS:say", "INS:go",
             "INS:them", "INS:ones", "INS:he", "INS:she", "INS:they", "INS:you", "INS:we", "INS:that", "REPL:and", "REPL:have had", "REPL:has had",
             "INS:still", "REPL:get", "REPL:gets", "REPL:getting", "REPL:got",
             "REPL:each other", "INS:off", "INS:take", "INS:made", "INS:had",
             "REPL:across", "REPL:back", "INS:back", "INS:over", "REPL:round", "REPL:past", "REPL:into", "REPL:ask", "REPL:asked", "REPL:put", "REPL:throw", "REPL:between",
             "REPL:such", "REPL:nor", "REPL:fewer", "REPL:less", "REPL:shall", "REPL:puts",
             "REPL:died", "REPL:die", "REPL:dead", "REPL:quiet", "REPL:quite", "INS:usually", "INS:always", "INS:me", "INS:him", "INS:her", "INS:us", "REPL:there's"])

UNCOUNTABLE = set("""advice information water milk music homework money furniture luggage baggage bread
rice sugar salt coffee tea news traffic weather work knowledge research equipment progress help
butter cheese meat juice hair fun luck software electricity rain snow time""".split())
# These are said with a number in a café ("two coffees"), so "a coffee" is not taken for a mistake
SOMETIMES = set("coffee tea water juice time work hair cheese rain snow help".split())
# Nouns that do not take -s: the common ones, so that the table does not depend on luck
# Where lemminflect gives a rare form: past, third form
VERBS = {"get": ("got", "got"), "light": ("lit", "lit"), "wake": ("woke", "woken"), "quit": ("quit", "quit"), "weave": ("wove", "woven"),
         "redo": ("redid", "redone"), "lean": ("leaned", "leaned"), "smell": ("smelled", "smelled"), "spell": ("spelled", "spelled"), "spoil": ("spoiled", "spoiled")}
PLURALS = dict(zip(
    "man woman child person foot tooth mouse goose wife knife life leaf shelf half wolf thief gentleman policeman fisherman people sheep fish".split(),
    "men women children people feet teeth mice geese wives knives lives leaves shelves halves wolves thieves gentlemen policemen fishermen people sheep fish".split()))
DAYS = set("monday tuesday wednesday thursday friday saturday sunday".split())
MONTHS = set("january february march april june july august september october november december".split())
# Verbs of knowing, wanting and having: they do not take -ing
STATIVE = set("know want like need agree believe understand love hate own prefer remember mean belong seem have".split())
# Things people do, whose plain form is neither an adjective nor a usual noun after "is"
ACTION = set("""go come eat cook sleep read write speak listen learn study teach watch wear carry bring buy sell pay wash clean
live stay leave arrive wait sit stand run swim sing cry laugh smile think ask answer explain help play drive ride fly travel
build make take give send open close start finish begin stop use find lose win meet visit call get put drink smoke dance draw
paint repair fix grow hear see feel argue shout bark fight jump climb fall knock ring move talk tell say work rain snow
look try spend save earn hold follow enjoy agree shine boil bake wake forget choose prepare practise practice walk""".split())
OFTEN = set("always usually often sometimes never rarely seldom".split())
SUBJECT = set("i you he she it we they".split())


def split(text: str) -> list[str]:
    return WORD.findall(text.replace("’", "'"))


def join(words: list[str]) -> str:
    s = " ".join(words)
    s = re.sub(r"\s+([.,!?;:%)\]])", r"\1", s)
    s = re.sub(r"(\d) (st|nd|rd|th)\b", r"\1\2", s)  # the 15th century
    s = re.sub(r"\b(\d{3}0) s\b", r"\1s", s)  # the 1990s
    return re.sub(r"([(\[$£€])\s+", r"\1", s)


def as_typed(text: str, new: str) -> str:
    """Hyphens and quotation marks of the new sentence as they were in the text: "well - known" → "well-known"."""
    for a, b in re.findall(r"(\w+)-(?=(\w+))", text):
        new = new.replace(f"{a} - {b}", f"{a}-{b}")
    new = re.sub(r"(\w+) ?- ?in ?- ?(laws?)\b", r"\1-in-\2", new)
    if text[:1].isupper():  # every sentence begins with a capital letter, and so do the days
        new = re.sub(r"([.?!] )([a-z])", lambda m: m[1] + m[2].upper() if not re.search(r"\b\w\. $", new[:m.end(1)]) else m[0], new)
    new = re.sub(r"\b(" + "|".join(DAYS) + r")(s?)\b", lambda m: m[1].capitalize() + m[2], new)
    return re.sub(r'" ([^"]*?) "', r'"\1"', new)


def vowel_sound(w: str) -> bool:
    w = w.lower()
    if re.match(r"(hour|honest|honou?r|heir)", w):
        return True
    if re.match(r"(uni([^nm]|que)|use|usual|usef|euro|one\b|once|user|u-)", w):
        return False
    return w[:1] in "aeiou" or w[:2] in ("8", "11", "18")
