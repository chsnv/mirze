"""Module 5: be, have and do in all the tenses; regular and irregular verbs."""
import re

from .noise import DID, change, free, inflect, places, text, verb
from .noise_perfect import done

HAVE = {"have", "has", "haven't", "hasn't"}


def putted(s, r):  # she cutted her finger; wented, camed
    for i in places(s, r, lambda i: s[i].tag in ("VBD", "VBN") and verb(s[i]) and not s[i].low.endswith("ed")):
        w, l, label = s[i].low, s[i].lemma, "FORM:ed" if s[i].tag == "VBD" else "FORM:en"
        if w == l:
            return change(s, i, l + (l[-1] if re.search(r"[^aeiou][aeiou][^aeiouwy]$", l) else "") + "ed", label)
        return change(s, i, w + ("d" if w.endswith("e") else "ed"), label)


def swapped(s, r):  # I have broke it; it was wrote; I drunk it all
    for i in places(s, r, lambda i: s[i].tag in ("VBD", "VBN") and verb(s[i]) and s[i].low != "born"):
        other = inflect(s[i].lemma, "VBN" if s[i].tag == "VBD" else "VBD")
        if other and other != s[i].low:
            return change(s, i, other, "FORM:ed" if s[i].tag == "VBD" else "FORM:en")


# "Have you wash the dishes?" is "washed", not "do you wash": only these tell that do is meant
DO_VERBS = {"like", "love", "want", "need", "know", "live", "work", "hate", "prefer", "understand", "speak", "believe", "remember", "mean", "think", "agree", "look", "play", "smoke", "belong", "cost", "sell", "enjoy", "go"}
DO_TIME = re.compile(r"\b(every|usually|always|often|sometimes|yesterday|ago|last (night|week|month|year|\w+day)|on \w+days|in (the (morning|evening|afternoon|summer|winter)|\d{4}))\b", re.I)


def have_for_do(s, r):  # have you like tea? he hasn't work here
    timed = DO_TIME.search(text(s))
    for i in places(s, r, lambda i: s[i].low in DID and s[i].head in s[i + 1:] and s[i].head.tag == "VB" and verb(s[i].head) and (timed or s[i].head.lemma in DO_VERBS and s[i].low[:3] != "did")):
        w, no = s[i].low, "n't" if "n't" in s[i].low else ""
        have = "has" if w[:4] == "does" or w[:3] == "did" and s[i - 1].low in ("he", "she", "it") else "have"
        if s[-1].w == "?" or no and i:
            return change(s, i, have + no, f"REPL:{w}")


def is_for_have(s, r):  # are you ever been there? where is he gone? she isn't finished it
    for i in places(s, r, lambda i: s[i].low in HAVE and done(s, i) > 0 and free(s, done(s, i))):
        w = s[i].low
        near = {x.low for x in s[max(0, i - 1):i + 2]}
        be = "is" if w[:3] == "has" else "am" if "i" in near and "n't" not in w else "are"
        if s[-1].w == "?" or "n't" in w and "i" not in near:
            return change(s, i, be + ("n't" if "n't" in w else ""), f"REPL:{w}")


def have_for_is(s, r):  # have you working today? she has cooking now
    for i in places(s, r, lambda i: s[i].low in ("am", "is", "are") and s[i].head in s[i + 1:i + 5] and s[i].head.tag == "VBG" and s[i].dep == "aux"):
        return change(s, i, "has" if s[i].low == "is" else "have", f"REPL:{s[i].low}")


def did_for_have(s, r):  # she did just gone out
    for i in places(s, r, lambda i: s[i].low in ("have", "has") and i + 2 < len(s) and s[i + 1].low in ("just", "already", "never") and done(s, i) > 0):
        return change(s, i, "did", f"REPL:{s[i].low}")


MORE = re.compile(r"\b(put|cut|hit|let|hurt|cost|shut|taught|caught|brought|thought|bought|fell|felt|flew|drew|threw|knew|grew|wore|tore|woke|chose|froze|rang|sang|swam|drank|began|won|lost|spent|sent|built|lent|kept|slept|swept|dug|stuck|rose|stole|sold|told|held)\b", re.I)
WANTED = re.compile(r"\b(cost|hurt|taught|caught|flew|threw|drew|grew|wore|tore|woke|chose|rang|sang|swam|swum|drank|drunk|began|begun|flown|grown|worn|torn|woken|chosen|rung|sung|stolen|lent|swept|dug)\b", re.I)
MISTAKES = {putted: 5, swapped: 12, have_for_do: 8, is_for_have: 14, have_for_is: 6, did_for_have: 10}
