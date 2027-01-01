"""Now or always? "She is comes" can be put right in two ways: "She is coming" and "She comes".

The model finds that something is wrong there; this file chooses the tense:
  1. by the time word of the sentence (now → is coming, every day → comes),
  2. else by the topic of the lesson,
  3. else both answers are right and both are shown.
"""
import re

from .fix import forms
from .words import ACTION, OFTEN, STATIVE, SUBJECT

NOW, ALWAYS = "now", "always"
SAYS_NOW = re.compile(r"\b(now|at the moment|at present|currently|today|tonight|tomorrow|this (week|month|year|morning|afternoon|evening))\b|^(look|listen|be quiet|quiet)\b", re.I)
SAYS_ALWAYS = re.compile(r"\b(every|always|usually|often|sometimes|never|rarely|seldom|normally|generally|(once|twice|times) an? \w+|on (mon|tues|wednes|thurs|fri|satur|sun)days|at (the )?weekends?|very well|fluently)\b", re.I)
SAYS_PAST = re.compile(r"\b(yesterday|ago|last (night|week|month|year|summer|winter))\b", re.I)
TOPICS = {3: NOW, 4: NOW, 5: ALWAYS, 6: ALWAYS, 7: ALWAYS}  # the topics of module 1
# The verb table is made by a machine and holds a few words that are no verbs in a learner's sentence
NOT_VERBS = set("""yours hers ours theirs mine my your his her its our their a an the this that these those no some any all both each here there
in on at to of for with from about by up down out off over very so too as if and or but than well just still back
i you he she it we they me him us them who what where when why how one two ill right open free clean dry cool warm
busy tired late early home near like""".split()) | OFTEN
PEOPLE = set("sister brother father mother friend friends son daughter uncle aunt parents children teacher doctor wife husband".split())
RULE = {NOW: "zaman-indi", ALWAYS: "zaman-adet"}


# What the model says when it is about now or always
TENSE = {"FORM:ing", "FORM:s", "FORM:base", "DEL", "TO:base", "SWAP", *(f"REPL:{x}" for x in ("do", "does", "don't", "doesn't", "am", "is", "are", "isn't", "aren't")), *(f"INS:{x}" for x in ("am", "is", "are", "not", "do", "does"))}


def time_of(text):
    """What the sentence itself says. A routine word is the stronger one: "he always works now"."""
    return ALWAYS if SAYS_ALWAYS.search(text) else NOW if SAYS_NOW.search(text) else None


def doubtful(words, labels):
    """(be, not or None, verb) where be stands with a verb that has no -ing, and the model is not content."""
    from .grammar import COLOUR, subject  # that file needs this one
    low, known = [w.lower() for w in words], forms()
    for i, w in enumerate(low):
        be = w.removesuffix("n't")
        if be not in ("am", "is", "are"):
            continue
        j, no = i + 1, None
        s = subject(words, low, j) if words[-1] == "?" and i <= 3 and j < len(low) else None
        question = bool(s)
        j += s[0] if s else 0
        while j < len(low) and (low[j] == "not" or low[j] in OFTEN):
            no = j if low[j] == "not" else no
            j += 1
        if j >= len(low):
            continue
        v = low[j]
        base = v if v in known["verbs"] else known["base"].get(v)
        if v in NOT_VERBS or v in COLOUR or base in (None, "be", "have", "do") or v not in (base, known["verbs"].get(base, [""])[0]):
            continue
        if v == known["verbs"].get(base, ["", "", ""])[2] and base not in ("come", "become", "run"):
            continue  # "the books are read every day" is right
        before = low[i - 1] if i else ""
        if labels[i] == "SWAP" and (before.endswith(("'s", "s'")) or before in ("my", "your", "his", "her", "our", "their", "ours", "yours", "theirs", "hers")):
            continue  # my father's is name Emin, our are chairs popular: a thing, not a verb
        named = i and any((s := subject(words, low, k)) and k + s[0] == i for k in range(i))
        sure = be == "is" and named and v != base and base in ACTION or base in ACTION and (question or before in SUBJECT - {"it"} or before in PEOPLE)  # they are eat, she is not drink
        said = {labels[k] for k in range(i, j + 1)} - {"KEEP"}
        if not said <= TENSE:
            continue  # the model sees something else there: is that Kamran's bike? trains are faster
        if sure or said:
            yield i, no, j, base, question


def choose(words, labels, when):
    """The labels that give the tense `when` at each doubtful place."""
    out = list(labels)
    for i, no, j, base, question in doubtful(words, labels):
        be = words[i].lower().removesuffix("n't")
        third = be == "is"
        if when == NOW and base not in STATIVE:
            out[i:j + 1] = ["KEEP"] * (j + 1 - i)
            out[j] = "FORM:ing"
            continue
        out[i:j + 1] = ["KEEP"] * (j + 1 - i)
        do = "does" if third else "do"
        if question:
            out[i], out[j] = f"REPL:{do}", "FORM:base"
        elif no or words[i].lower().endswith("n't"):
            out[i], out[j] = f"REPL:{do}n't", "FORM:base"
            if no:
                out[no] = "DEL"
        else:
            out[i], out[j] = "DEL", "FORM:s" if third else "FORM:base"
    return out
