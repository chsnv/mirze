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

WORD = re.compile(r"[A-Za-z]+(?:['’][A-Za-z]+)*|\d+(?:[.,:]\d+)*|[^\w\s]")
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
          + [f"INS:{w}" for w in INSERT] + [f"REPL:{w}" for w in dict.fromkeys(REPLACE)])

UNCOUNTABLE = set("""advice information water milk music homework money furniture luggage baggage bread
rice sugar salt coffee tea news traffic weather work knowledge research equipment progress help
butter cheese meat juice hair fun luck software electricity rain snow time""".split())
# These are said with a number in a café ("two coffees"), so "a coffee" is not taken for a mistake
SOMETIMES = set("coffee tea water juice time work hair cheese rain snow help".split())
# Nouns that do not take -s: the common ones, so that the table does not depend on luck
PLURALS = dict(zip(
    "man woman child person foot tooth mouse goose wife knife life leaf shelf half wolf thief gentleman policeman fisherman people sheep fish".split(),
    "men women children people feet teeth mice geese wives knives lives leaves shelves halves wolves thieves gentlemen policemen fishermen people sheep fish".split()))
DAYS = set("monday tuesday wednesday thursday friday saturday sunday".split())
MONTHS = set("january february march april june july august september october november december".split())
# Verbs of knowing, wanting and having: they do not take -ing
STATIVE = set("know want like need agree believe understand love hate own prefer remember mean belong seem have".split())
OFTEN = set("always usually often sometimes never rarely seldom".split())
SUBJECT = set("i you he she it we they".split())


def split(text: str) -> list[str]:
    return WORD.findall(text.replace("’", "'"))


def join(words: list[str]) -> str:
    s = " ".join(words)
    s = re.sub(r"\s+([.,!?;:%)\]])", r"\1", s)
    return re.sub(r"([(\[$£€])\s+", r"\1", s)


def vowel_sound(w: str) -> bool:
    w = w.lower()
    if re.match(r"(hour|honest|honou?r|heir)", w):
        return True
    if re.match(r"(uni([^nm]|que)|use|usual|usef|euro|one\b|once|user|u-)", w):
        return False
    return w[:1] in "aeiou" or w[:2] in ("8", "11", "18")
