"""Module 11: he said that ..., he told me that ..."""
import re

from .noise import PAST_TIME, SUBJECT, add, change, free, inflect, places, text, verb

OBJECT = {"me", "him", "her", "us", "them", "you"}


def told_that(s, r):  # she told that she was ill; he told he was busy
    for i in places(s, r, lambda i: i and s[i].low in ("said", "say", "says") and i + 2 < len(s) and (s[i + 1].low == "that" and s[i + 2].tag in ("PRP", "DT", "NNP", "PRP$", "EX") or s[i + 1].low in SUBJECT) and s[i - 1].w not in '",'):
        return change(s, i, {"said": "told", "say": "tell", "says": "tells"}[s[i].low], f"REPL:{s[i].low}")


def said_me(s, r):  # he said me that; he said Tom that
    for i in places(s, r, lambda i: s[i].low in ("told", "tell", "tells") and i + 1 < len(s) and (s[i + 1].low in OBJECT or s[i + 1].tag == "NNP")):
        return change(s, i, {"told": "said", "tell": "say", "tells": "says"}[s[i].low], f"REPL:{s[i].low}")


def told_to_me(s, r):  # he told to me that; she asked to me
    for i in places(s, r, lambda i: i + 1 < len(s) and s[i].low in ("told", "tell", "asked", "ask", "tells", "asks") and (s[i + 1].low in OBJECT or s[i + 1].tag == "NNP")):
        return add(s, i + 1, "to")


def said_what(s, r):  # he said what he was ill
    for i in places(s, r, lambda i: i and s[i].low == "that" and s[i].tag == "IN" and (s[i - 1].low in ("said", "says", "think", "know", "knew", "thought") or i > 1 and s[i - 2].low == "told" and s[i - 1].low in OBJECT) and i + 1 < len(s) and s[i + 1].tag in ("PRP", "NNP", "DT", "PRP$")):
        return s[i - 1].low not in ("know", "knew") and change(s, i, "what", "REPL:that")


def asked_that(s, r):  # he asked me that where I lived; he asked me that I was ill
    for i in places(s, r, lambda i: i > 1 and s[i].low in ("where", "what", "why", "who", "when", "how", "if") and s[i - 2].low in ("asked", "told") and s[i - 1].low in OBJECT and s[i + 1].tag != "TO"):
        return change(s, i, "that", "REPL:if") if s[i].low == "if" and r.random() < .5 and s[i - 2].low == "asked" else add(s, i, "that")


def said_is(s, r):  # last week he said that he is tired; I thought you are at home
    past = PAST_TIME.search(text(s))
    for i in places(s, r, lambda i: past and s[i].low in ("said", "told") or i and s[i].low in ("thought", "knew") and s[i - 1].low in SUBJECT):
        for j in range(i + 1, min(i + 5, len(s) - 1)):
            if s[j].low in SUBJECT and (j == i + 1 or s[j - 1].low in ("that", *OBJECT)) and free(s, j + 1):
                x = s[j + 1]
                new = {"was": "am" if s[j].low == "i" else "is", "were": "are", "would": "will", "could": "can", "couldn't": "can't", "wouldn't": "won't", "wasn't": "isn't", "didn't": "don't" if s[j].low in ("i", "you", "we", "they") else "doesn't"}.get(x.low)
                if new:
                    return change(s, j + 1, new, f"REPL:{x.low}")
                if x.tag == "VBD" and verb(x):
                    return change(s, j + 1, inflect(x.lemma, "VBZ" if s[j].low in ("he", "she", "it") else "VB"), "FORM:ed")
                break


WANTED = re.compile(r"\b(said|told \w+) (that )?(he|she|they|i|we|it) \w+ .*\b(yesterday|last \w+|ago)\b|\b(yesterday|last \w+|ago)\b.*\b(said|told)\b|\basked (me|him|her|us|them) (where|what|why|who|when|how|if) ", re.I)
WANTED = re.compile(WANTED.pattern + r"|\b(i|he|she|we|they|you) (thought|knew) (that )?(i|he|she|it|we|they|you) (was|were|would|could|had|\w+ed)\b", re.I)
MORE = WANTED
MISTAKES = {told_that: 10, said_me: 12, told_to_me: 6, said_what: 5, asked_that: 20, said_is: 40}
