"""Module 21: go in, fall off, run away; put on your shoes, put them on, turn off the light."""
import re

from .noise import add, change, free, places, remove
from .noise_det import take

THINGS = {"light", "lights", "tv", "television", "radio", "computer", "lamp", "heating", "heater", "phone", "music", "air", "oven", "stove", "gas", "water", "machine", "cooker", "engine"}
CLOTHES = {"shoes", "coat", "hat", "jacket", "clothes", "shirt", "socks", "boots", "gloves", "glasses", "sweater", "cap", "tie", "dress"}
OPEN = {("turn", "on"): "open", ("turned", "on"): "opened", ("turn", "off"): "close", ("turned", "off"): "closed", ("switch", "on"): "open", ("switch", "off"): "close"}


def turn_on_it(s, r):  # turn on it, put on them
    for i in places(s, r, lambda i: i > 1 and s[i].tag == "RP" and s[i - 1].low in ("it", "them", "me", "him", "her", "us") and s[i - 2].tag[:1] == "V" and free(s, i - 1)):
        s[i - 1], s[i] = s[i], s[i - 1]
        s[i - 1].label = "SWAP"
        return True


def open_light(s, r):  # open the light, close the TV
    for i in places(s, r, lambda i: i + 2 < len(s) and (s[i].low, s[i + 1].low) in OPEN and THINGS & {x.low for x in s[i + 2:i + 5]} and free(s, i + 1) and "and" not in {x.low for x in s[i + 1:i + 6]}):
        wrong = OPEN[s[i].low, s[i + 1].low]
        right = ("turned " if wrong.endswith("ed") else "turn ") + s[i + 1].low
        del s[i + 1]
        return change(s, i, wrong, f"REPL:{right}")
    for i in places(s, r, lambda i: i + 3 < len(s) and s[i].low in ("turn", "turned") and s[i + 1].low in ("the", "that") and s[i + 2].low in THINGS and s[i + 3].low in ("on", "off") and free(s, i + 3)):
        on = s[i + 3].low
        if s[i + 3].head is not s[i] or i + 4 < len(s) and s[i + 4].low in ("and", "or"):
            continue
        del s[i + 3]
        return change(s, i, OPEN[s[i].low, on], f"REPL:{s[i].low} {on}")


def put_off(s, r):  # put off your shoes, take out your coat
    for i in places(s, r, lambda i: s[i].low in ("take", "took", "taking") and CLOTHES & {x.low for x in s[i + 1:i + 5]} and "off" in {x.low for x in s[i + 1:i + 6]}):
        return change(s, i, {"take": "put", "took": "put", "taking": "putting"}[s[i].low], f"REPL:{s[i].low}")


def get_early(s, r):  # I get at seven; hurry, we are late; I grew in Baku
    for i in places(s, r, lambda i: i and s[i].low in ("up", "on", "off", "out", "in") and s[i].tag in ("RP", "RB") and free(s, i, i + 1 if i + 1 < len(s) else i) and i + 1 < len(s)):
        v = s[i - 1].lemma
        if s[i].low == "up" and v in ("get", "grow", "give", "pick", "stand", "wash"):
            return take(s, i, "INS:up")
        if (v, s[i].low) in (("fill", "in"), ("put", "on"), ("try", "on"), ("go", "on")) and s[i + 1].tag in ("DT", "PRP$"):
            return remove(s, i, f"INS:{s[i].low}")
    for i in places(s, r, lambda i: i and s[i].low in ("for", "after") and s[i - 1].lemma == "look" and i + 1 < len(s) and s[i + 1].tag in ("DT", "PRP", "PRP$", "NNP")):
        return remove(s, i, f"INS:{s[i].low}")


def return_back(s, r):  # he returned back home
    for i in places(s, r, lambda i: s[i].lemma == "return" and s[i].tag[:1] == "V" and i + 1 < len(s) and s[i + 1].tag in ("TO", "IN", "NN", ".", "RB", "NNP")):
        return add(s, i + 1, "back")
    for i in places(s, r, lambda i: s[i].lemma in ("enter", "leave") and s[i].tag[:1] == "V" and i + 1 < len(s) and s[i + 1].tag in ("DT", "PRP$", "NNP")):
        return add(s, i + 1, "in" if s[i].lemma == "enter" else "from")


def get_down(s, r):  # get down the bus; fall from the bike
    for i in places(s, r, lambda i: i and s[i].low == "off" and s[i - 1].lemma in ("get", "fall") and i + 1 < len(s) and s[i + 1].low in ("the", "my", "his", "her", "a")):
        return change(s, i, "down" if s[i - 1].lemma == "get" else "of", "REPL:off")


def wake_on(s, r):  # wake on, stand on
    for i in places(s, r, lambda i: i and s[i].low == "up" and s[i].tag == "RP" and s[i - 1].lemma in ("get", "wake", "stand", "give", "hurry", "pick")):
        return change(s, i, r.choice(["on", "in", "off"]), "REPL:up")


def down_away(s, r):  # my car broke up, they ran out from the dog, sit on
    for i in places(s, r, lambda i: i and s[i].tag == "RP" and (s[i].low, s[i - 1].lemma) in {("down", "break"), ("down", "sit"), ("down", "slow"), ("down", "fall"), ("down", "lie"), ("away", "run"), ("away", "throw"), ("away", "go"), ("out", "look"), ("out", "find"), ("out", "run")}):
        w = s[i].low
        if r.random() < .3 and w != "out" and s[i - 1].lemma in ("fall", "throw", "sit", "slow"):
            return remove(s, i, f"INS:{w}")
        return change(s, i, r.choice(["up", "on", "off"]) if w == "down" else r.choice(["out", "off"]) if w == "away" else "on", f"REPL:{w}")


MORE = re.compile(r"\b(turn|turned|put|take|took|switch|try|pick|fill|look|give|gave|throw|threw|bring|wake|call|wash|get|got|grew|stand|stood|fell|return\w*|enter\w*) (it|them|him|her|me|us|the \w+|your \w+|my \w+|his \w+)? ?(on|off|up|out|away|back|down|in|for|after)\b|\breturn(ed|s)?\b|\benter(ed)?\b|\bhurry up\b", re.I)
WANTED = re.compile(r"\b(turn|turned|switch) (on|off|it|the)\b|\b(put|take|took|try|wake|pick|throw|threw|bring|give|call|write|fill) (it|them|him|her|me|us) (on|off|up|out|away|back|down|in)\b|\b(take|took) off\b|\bget off\b|\bgot off\b|\bgrew up\b|\bget up\b|\bhurry up\b|\breturned\b|\blook(ing)? after\b", re.I)
MISTAKES = {turn_on_it: 25, open_light: 60, put_off: 60, get_early: 12, return_back: 16, get_down: 50, wake_on: 10, down_away: 25}
