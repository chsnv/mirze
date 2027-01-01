"""Right sentences (Tatoeba, CC BY 2.0 FR) → training data and the table of word forms.

python -m mirze.build_data --count 300000
"""
import argparse
import bz2
import collections
import json
import multiprocessing
import os
import pathlib
import random
import re
import sys
import traceback
import urllib.request

import spacy
from lemminflect import getInflection

from . import noise_adj, noise_ask, noise_aux, noise_det, noise_join, noise_order, noise_phrasal, noise_prep, noise_future, noise_go, noise_modal, noise_more, noise_notebook, noise_passive, noise_past, noise_perfect, noise_said, noise_self, noise_the, noise_there, noise_to, noise_verbs, template
from .noise import SAFE_VERB, items, spoil, spoil_a1, spoil_time, with_time
from .words import LABELS, PLURALS

URL = "https://downloads.tatoeba.org/exports/per_language/eng/eng_sentences.tsv.bz2"
DATA = pathlib.Path("data")
ID = {l: i for i, l in enumerate(LABELS)}
# Rare in the collection, common in a learner's mistakes: more of these are taken
WANTED = re.compile(r"\b(than|who|which|how (many|much)|since|yesterday|last|ago|told|every|years?|made a|there (is|are|was|were)|any|some|mine|yours|hers|ours|theirs|these|those|now)\b|\b(am|is|are|isn't|aren't|not|i'm|he's|she's|it's|we're|they're|you're) \w+ing\b|\w's [a-z]+|\?$", re.I)
RARE = re.compile(r"\b(mine|yours|hers|ours|theirs|since|as an?|(does|doesn't) .*have|(am|is|are) \w+ing .*now|now .*(am|is|are) \w+ing|every (day|week|year|morning|evening)|(always|usually|often|never|sometimes) \w+|(is|are|am) not|(don't|doesn't) have|it'?s? (cold|hot|late|dark|raining|time))\b", re.I)
# Every fourth sentence there is about Tom or Mary; the model must not think names are only these
# Each module has its own file and its own mistakes; all are taught together
MODULES = [(noise_past, "2:"), (noise_perfect, "3:"), (noise_passive, "4:"), (noise_verbs, "5:"), (noise_future, "6:"), (noise_modal, "7:"), (noise_there, "t:"), (noise_aux, "9:"), (noise_ask, "10:"), (noise_said, "11:"), (noise_to, "12:"), (noise_go, "13:"), (noise_self, "14:"), (noise_the, "15:"), (noise_det, "16:"), (noise_adj, "17:"), (noise_order, "18:"), (noise_join, "19:"), (noise_prep, "20:"), (noise_phrasal, "21:"), (noise_more, "+:"), (noise_notebook, "d:")]
CITIES = "Baku Ganja Sheki Sumgait Shusha Guba Lankaran Istanbul Ankara Tbilisi London Paris".split()
MEN = "Ali Samir Rashad Murad Elvin John David Tom Omar Kamran Peter Yusuf".split()
WOMEN = "Leyla Aysel Nigar Sara Anna Fatima Gunel Mary Emma Zahra Kate Maryam".split()
FEW = {"2:", "4:", "6:", "t:", "9:", "10:", "11:", "13:", "14:", "15:", "19:", "21:", "d:"}  # modules with few sentences in the collection


def held_out():
    """The sentences of the exams: never taught."""
    return {normal(x) for f_ in ("sentences", "levels", "seviyye", "tricky", "tricky2", "names", "a1", "a1b", "a1c", "m2", "m3", "m2b", "m3b", "a1d", "a1e", "m2c", "m3c", "a1f", "m2d", "m3d", "yeddi", "m3e", "m3f", "m4a", "m5a", "m6a", "m3g", "m4b", "m5b", "m6b", "m7a", "m8a", "m9a", "m10a", "m11a", "m12a", "m13a", "m14a", "m15a", "m16a", "m17a", "m18a", "m19a", "m20a", "m21a", "w1", "w2", "w3", "w4", "w5", "w6", "w7", "w8", "w9", *[f"s{n:02}" for n in range(1, 22)]) for l in open(f"tests/{f_}.tsv") if l.strip() and l[0] != "#"
            for k in (-2, -1) for x in l.split("\t")[k].split(";")}


def sentences(rnd):
    f = DATA / "eng.tsv.bz2"
    if not f.exists():
        DATA.mkdir(exist_ok=True)
        urllib.request.urlretrieve(URL, f)
    held, seen = held_out(), set()
    for line in bz2.open(f, "rt", encoding="utf8"):
        t = line.rstrip("\n").split("\t")[-1].replace("’", "'")
        n = normal(t)
        if not re.fullmatch(r"[A-Z][A-Za-z0-9 ,'’:]+[.?!]", t) or not 3 <= t.count(" ") + 1 <= 14 or n in seen or n in held or noise_more.says_much(t):
            continue
        seen.add(n)
        if RARE.search(t) or any(m.WANTED.search(t) for m, _ in MODULES) or rnd.random() < (.6 if WANTED.search(t) else .14):
            yield t


def normal(t):
    return " ".join(re.sub(r"[^a-z0-9 ]", "", t.lower()).split())


def row(s, rnd):
    w = [x.w for x in s]
    names = {"Tom": rnd.choice(MEN), "Mary": rnd.choice(WOMEN),
             "Boston": rnd.choice(CITIES), "Australia": rnd.choice(["Azerbaijan", "Australia", "Turkey"])}
    w = [names.get(x, x) for x in w]
    lab = [ID[x.label] for x in s]
    if rnd.random() < .3 and w[-1] in ".!" and s[-1].label == "KEEP":  # learners leave the full stop out
        w, lab = w[:-1], lab[:-1]
    return {"w": w, "l": lab}


def spoil_module(m, s, rnd, sign):
    """One mistake from a module. Returns its name or None."""
    pool = dict(m.MISTAKES)
    while pool:
        f = rnd.choices(list(pool), list(pool.values()))[0]
        del pool[f]
        if f(s, rnd):
            return sign + f.__name__


def forms(verbs, nouns):
    """The table that turns FORM:x into a word.."""
    table, back = {}, {}
    for lemma, n in verbs.most_common():
        if n < 2 or not lemma.isalpha() or lemma in back:
            continue  # "went" is sometimes taken for a verb of its own; "go" was there first
        f = [(getInflection(lemma, tag=t) or [""])[0] for t in ("VBZ", "VBD", "VBN", "VBG")]
        if not all(f):
            continue
        table[lemma] = f
        for x in [lemma, *f, lemma + ("d" if lemma.endswith("e") else "ed")]:
            back.setdefault(x, lemma)
    irregular = dict(PLURALS)
    for (lemma, plural), n in nouns.most_common():
        if n >= 3 and lemma != plural and plural not in regular_plural(lemma):
            irregular.setdefault(lemma, plural)
    return {"verbs": table, "base": {k: v for k, v in back.items() if k != v}, "plurals": irregular}


def regular_plural(w):
    if re.search(r"[^aeiou]y$", w):
        return (w[:-1] + "ies",)
    return (w + "es",) if re.search(r"(s|x|z|ch|sh)$", w) else (w + "s",)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--count", type=int, default=300_000)
    a.add_argument("--jobs", type=int, default=2)
    a = a.parse_args()
    rnd = random.Random(7)
    pool, held = list(sentences(rnd)), held_out()
    rnd.shuffle(pool)
    # Sentences that few have go in first: of 860,000 only 300,000 fit, and two thirds of these would be lost
    pool.sort(key=lambda t: not any(m.WANTED.search(t) for m, name in MODULES if name in FEW))
    pool = pool[:a.count]
    rnd.shuffle(pool)
    nlp = spacy.load("en_core_web_sm", exclude=["ner"])
    made, verbs, nouns = collections.Counter(), collections.Counter(), collections.Counter()
    with open(DATA / "train.jsonl", "w") as tr, open(DATA / "dev.jsonl", "w") as dv:
        docs = nlp.pipe(pool, batch_size=512, n_process=a.jobs)  # with a name it stays open when something fails: closing it would wait for ever
        for n, doc in enumerate(docs):
            for t in doc:
                if t.tag_.startswith("VB") and t.lemma_ not in SAFE_VERB:
                    verbs[t.lemma_.lower()] += 1
                elif t.tag_ == "NNS":
                    nouns[t.lemma_.lower(), t.lower_] += 1
            s = items(doc)
            if not s:
                continue
            out = dv if n % 60 == 0 else tr
            if rnd.random() < .55:
                out.write(json.dumps(row(s, rnd)) + "\n")
                s = items(doc)
            names = spoil(s, rnd, 2 if rnd.random() < .25 else 1)
            if names:
                made.update(names)
                out.write(json.dumps(row(s, rnd)) + "\n")
            s = items(doc)
            if len(s) <= 10 and rnd.random() < .6:  # the other topics of A1, in short sentences
                name = spoil_a1(s, rnd)
                bad = row(s, rnd) if name else None
                if name and normal(" ".join(bad["w"])) not in held:
                    made[name] += 1
                    out.write(json.dumps(bad) + "\n")
                    if rnd.random() < .25:
                        out.write(json.dumps(row(items(doc), rnd)) + "\n")
            for m, name in [x for x in MODULES for _ in range(noise_more.times(doc.text) if x[0] is noise_more else (7 if x[0] in (noise_passive, noise_future) else 5 if x[0] is noise_perfect else 3) if x[0].MORE.search(doc.text) else 1)]:
                if name == "5:" and rnd.random() < .5:  # it finds a place in almost every sentence
                    continue
                s = items(doc)
                if len(s) > 13:
                    break
                if m is noise_past and rnd.random() < .7:
                    noise_past.with_past(s, rnd)
                good = row(s, rnd)
                name = spoil_module(m, s, rnd, name)
                while name and rnd.random() < .33:  # learners seldom make only one mistake
                    other = rnd.choice(MODULES)
                    more = spoil_a1(s, rnd) if rnd.random() < .3 else spoil(s, rnd, 1) if rnd.random() < .5 else spoil_module(other[0], s, rnd, other[1])
                    made["two or more"] += bool(more)
                bad = row(s, rnd) if name else None
                if name and normal(" ".join(bad["w"])) not in held and normal(" ".join(good["w"])) not in held:
                    made[name] += 1
                    out.write(json.dumps(bad) + "\n")
                    if rnd.random() < .4:
                        out.write(json.dumps(good) + "\n")
            for _ in range(2):  # topic 8, now or always: the same sentence with a time word, right and wrong
                s = items(doc)
                when = with_time(s, rnd)
                if not when:
                    break
                good = row(s, rnd)
                if normal(" ".join(good["w"])) in held:
                    continue  # with its new time word it has become a sentence of the exam
                if rnd.random() < .5:
                    out.write(json.dumps(good) + "\n")
                    made["8:right"] += 1
                name = spoil_time(s, rnd, when)
                if name:
                    bad = row(s, rnd)
                    if normal(" ".join(bad["w"])) not in held:
                        made[name] += 1
                        out.write(json.dumps(bad) + "\n")
    pathlib.Path("out").mkdir(exist_ok=True)
    json.dump(forms(verbs, nouns), open("out/forms.json", "w"), ensure_ascii=False, separators=(",", ":"))
    with open(DATA / "train.jsonl", "a") as tr:  # the sentences that Mirzə makes itself; they need the table of forms
        for words, names in template.lessons(rnd, a.count * 3 // 4):
            if normal(" ".join(words)) not in held:
                made["şablon"] += 1
                tr.write(json.dumps({"w": words, "l": [ID[x] for x in names]}) + "\n")
    print(len(pool), "sentences;", dict(made.most_common()))


if __name__ == "__main__":
    try:
        main()
    except Exception:  # do not wait for the helpers of spaCy
        traceback.print_exc()
        sys.stderr.flush()
        for child in multiprocessing.active_children():
            child.kill()
        os._exit(1)
