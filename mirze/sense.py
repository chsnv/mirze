"""A sense of what English sounds like: finds mistakes that the model was never taught.

It has counted which words stand together in two million right sentences (Tatoeba, CC BY). For a new sentence it
tries small changes (takes a word out, puts one in, takes another) and sees if one of them sounds much more natural.
It does not know the rule, so the answer is only "I am not sure, but perhaps".

python -m mirze.sense        counts the sentences → out/sense.npz (about half a minute)
"""
import bz2
import collections
import multiprocessing
import pathlib
import random
import re
import sys

import numpy as np

from .fix import forms
from .words import split

PREP = "to at in on for of with about from by since into".split()
GROUPS = [PREP, "am is are was were".split(), "do does did".split(), "don't doesn't didn't isn't aren't wasn't weren't haven't hasn't".split(),
          "have has had".split(), "a an the".split(), "i me my".split(), "he him his".split(), "she her".split(), "we us our".split(),
          "they them their".split(), "you your".split(), "this these".split(), "that those".split(), ["many", "much", "a lot of"],
          ["some", "any"], ["who", "which"], ["good", "well"], ["yet", "already"], ["there", "it"]]
GROUPED = {w for g in GROUPS for w in g}
PUT = PREP + "am is are was were do does did a an the it have has been".split()
TAKE = {*PUT, "will", "more", "there"}
KINDS = ["DEL", "INS", "REPL", "SWAP", "FORM", "time"]
TIME = [set("am is are".split()), {"was", "were"}, {"do", "does", "have", "has", "don't", "doesn't", "isn't", "aren't"}, {"did", "had", "didn't", "wasn't", "weren't"}]
HELPER = set("am is are was were do does did have has had been".split())


def sort(kind, i, a, b, asks):
    """Each sort has its own limit. None: the model was taught this well, so when it is silent there is nothing to doubt
    (order in questions, helping words, since and for)."""
    if kind == "REPL" and any(a in x and b in y for x, y in (TIME[:2], TIME[1::-1], TIME[2:], TIME[:1:-1])):
        return "time" if a in TIME[0] | TIME[2] else None  # who wrote "was" meant it
    if asks and (kind == "SWAP" or kind == "DEL" and i == 0):
        return None
    return None if (a or b) in HELPER and kind in ("DEL", "INS") or "since" in (a, b) else kind


LEVELS = {"sure": .005, "bold": .02}  # how many right sentences of a hundred may be touched for nothing: 0.5 and 2
SHIFT = np.uint64(16)


def edits(t):
    """All small changes of the lower-case words t → (kind, place, wrong, right, new words)."""
    n = len(t)
    end = n - 1 if t[-1] in (".", "?", "!") else n
    for i in range(end + (end == n)):
        for x in PUT:
            yield "INS", i, "", x, t[:i] + [x] + t[i:]
    for i in range(end):
        w = t[i]
        if w in TAKE and end > 2:
            yield "DEL", i, w, "", t[:i] + t[i + 1:]
        for g in GROUPS:
            if w in g:
                for x in g:
                    if x != w:
                        yield "REPL", i, w, x, t[:i] + x.split() + t[i + 1:]
        if i + 1 < end and w.isalpha() and t[i + 1].isalpha():
            yield "SWAP", i, f"{w} {t[i + 1]}", f"{t[i + 1]} {w}", t[:i] + [t[i + 1], w] + t[i + 2:]
        base = forms()["base"].get(w, w)
        if w not in GROUPED and len(w) > 1 and base in forms()["verbs"]:
            s, ed, en, ing = forms()["verbs"][base]
            now = {base, s}
            for x in {base, s, ed, en, ing} - {w}:
                if not (w in now and x == ed or w == ed and x in now):  # now or then: only the writer knows
                    yield "FORM", i, w, x, t[:i] + [x] + t[i + 1:]


class Sense:
    def __init__(self, file="out/sense.npz"):
        z = np.load(file)
        self.id = {w: i for i, w in enumerate(z["vocab"].tolist())}
        self.key = [z[f"k{n}"] for n in range(1, 5)]
        self.count = [z[f"c{n}"] for n in range(1, 5)]
        self.total = float(self.count[0].sum())
        self.context = []
        for n in range(1, 4):
            u, i = np.unique(self.key[n] >> SHIFT, return_index=True)
            self.context.append((u, np.add.reduceat(self.count[n].astype(np.float32), i), np.diff(np.append(i, len(self.key[n]))).astype(np.float32)))
        self.limits = {name: dict(zip(KINDS, z[name].tolist())) for name in LEVELS if name in z}

    @staticmethod
    def _find(keys, values, wanted):
        i = np.minimum(np.searchsorted(keys, wanted), len(keys) - 1)
        return np.where(keys[i] == wanted, values[i], 0).astype(float)

    def natural(self, sentences):
        """How natural each sentence (a list of lower-case words) sounds: higher is better."""
        grams, own = [], []
        for j, t in enumerate(sentences):
            x = [1, 1, 1, *(self.id.get(w, 0) for w in t), 2]
            grams += [x[i - 3:i + 1] for i in range(3, len(x))]
            own += [j] * (len(x) - 3)
        g = np.array(grams, np.uint64)
        p = (self._find(self.key[0], self.count[0], g[:, 3]) + .5) / (self.total + 35000)
        for n in range(1, 4):
            q = np.zeros(len(g), np.uint64)
            for i in range(3 - n, 4):
                q = (q << SHIFT) | g[:, i]
            keys, sums, kinds = self.context[n - 1]
            seen, many = self._find(keys, sums, q >> SHIFT), self._find(keys, kinds, q >> SHIFT)
            c = self._find(self.key[n], self.count[n], q)
            p = np.where(seen > 0, (np.maximum(c - .75, 0) + .75 * many * p) / np.maximum(seen, 1), p)
        return np.bincount(own, np.log(p), len(sentences))

    def often(self, *words):
        """How many times two to four words stand together in the right sentences."""
        q = 0
        for w in words:
            q = q << 16 | self.id.get(w, 0)
        return float(self._find(self.key[len(words) - 1], self.count[len(words) - 1], np.array([q], np.uint64))[0])

    def best(self, words):
        """For each sort of change the one that helps most → {sort: (gain, kind, place, wrong, right)}"""
        t = [w.lower() for w in words]
        if len(t) < 2:
            return {}
        tried, out = list(edits(t)), {}
        points = self.natural([t] + [e[4] for e in tried])
        for (kind, i, a, b, _), p in zip(tried, points[1:]):
            name = sort(kind, i, a, b, t[-1] == "?")
            if name and (name not in out or p - points[0] > out[name][0]):
                out[name] = (float(p - points[0]), kind, i, a, b)
        return out

    def guess(self, words, level="sure", best=None):
        """→ (kind, place, wrong, right) or None: the change that is most above its limit."""
        limits = self.limits[level]
        over = [(g - limits[k], change) for k, (g, *change) in (best or self.best(words)).items()]
        gain, change = max(over, default=(0, None))
        return tuple(change) if gain > 0 else None


def apply(words, change):
    kind, i, wrong, right = change
    old = words[i:i + len(wrong.split())]
    new = right.split()
    if kind == "SWAP":
        new = old[::-1]
    out = [*words[:i], *new, *words[i + len(old):]]
    out = ["I" if w == "i" else w for w in out]
    if i == 0 and words[0][:1].isupper():
        if len(out) > 1 and words[0] in out[1:3] and words[0].lower() in GROUPED | set("what where when why how who can will".split()) and words[0] != "I":
            k = out.index(words[0], 1)
            out[k] = out[k].lower()
        out[0] = out[0][:1].upper() + out[0][1:]
    return out


_sense = None


def _best(t):
    global _sense
    _sense = _sense or Sense()
    return _sense.best(split(t))


def main():
    from .build_data import DATA, held_out, normal
    held, seen, texts = held_out(), set(), []
    for line in bz2.open(DATA / "eng.tsv.bz2", "rt", encoding="utf8"):
        t = line.rstrip("\n").split("\t")[-1]
        n = normal(t)
        if n not in seen and n not in held and 2 <= t.count(" ") + 1 <= 16:
            seen.add(n)
            texts.append(t)
    random.Random(1).shuffle(texts)
    # these are not counted: they show how often a right sentence is touched for nothing
    fresh = [t for t in texts[:20000] if re.fullmatch(r"[A-Z][A-Za-z0-9 ,']+[.?!]", t) and t.count(" ") < 13]
    counted = [[w.lower() for w in split(t)] for t in texts[20000:]]
    words = collections.Counter(w for t in counted for w in t)
    vocab = ["<unk>", "<s>", "</s>"] + [w for w, n in words.most_common(30000) if n > 2]
    number = {w: i for i, w in enumerate(vocab)}
    ids = np.fromiter((i for t in counted for i in (1, 1, 1, *(number.get(w, 0) for w in t), 2)), dtype=np.uint64)
    table, k = {"vocab": np.array(vocab)}, None
    for n in range(1, 5):
        k = ids.copy() if n == 1 else (k[:-1] << SHIFT) | ids[n - 1:]
        u, c = np.unique(k[ids[n - 1:] != 1], return_counts=True)
        few = {1: 1, 2: 2, 3: 3, 4: 4}[n]  # what was seen only once or twice takes most of the room
        table[f"k{n}"], table[f"c{n}"] = u[c >= few], np.minimum(c[c >= few], 2**32 - 1).astype(np.uint32)
    file = pathlib.Path("out/sense.npz")
    file.parent.mkdir(exist_ok=True)
    np.savez(file, **table)
    with multiprocessing.Pool(6) as p:
        gains = p.map(_best, fresh[:8000], chunksize=100)
    for level, wanted in LEVELS.items():
        table[level] = np.array(list(limits(gains[:4000], wanted).values()))
    np.savez(file, **table)
    s = Sense(file)
    print(len(counted), "sentences,", file.stat().st_size // 1_000_000, "MB; right sentences touched for nothing:",
          {level: f"{np.mean([s.guess(None, level, g) is not None for g in gains[4000:]]):.2%}" for level in LEVELS})


def limits(gains, wanted):
    """The same strictness for every kind of change, found on right sentences only."""
    of = {k: np.array([g[k][0] if k in g else -99 for g in gains]) for k in KINDS}
    low, high = 0, wanted
    for _ in range(30):
        q = (low + high) / 2
        limit = {k: float(np.quantile(v, 1 - (q / 5 if k == "time" else q))) for k, v in of.items()}  # now or then: often only the writer knows
        if np.mean(np.any([of[k] > limit[k] for k in KINDS], axis=0)) > wanted:
            high = q
        else:
            low = q
    return limit


if __name__ == "__main__":
    sys.exit(main())
