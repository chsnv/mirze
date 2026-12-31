"""Spoils right sentences, then undoes it with the true labels: the same sentence must come back.
This checks our own code (noise.py, fix.py) without the model.

python -m tests.roundtrip 3000
"""
import collections
import random
import sys

import spacy

from mirze.build_data import sentences
from mirze.fix import fix, forms
from mirze.noise import MISTAKES, items
from mirze.words import LABELS

rnd = random.Random(3)
pool = []
for t in sentences(rnd):
    pool.append(t)
    if len(pool) >= int(sys.argv[1]) * 5:
        break
pool = rnd.sample(pool, int(sys.argv[1]))
assert forms()
nlp = spacy.load("en_core_web_sm", exclude=["ner"])
good, bad, examples = collections.Counter(), collections.Counter(), collections.defaultdict(list)
for doc in nlp.pipe(pool, batch_size=256):
    if not items(doc):
        continue
    right = [x.w for x in items(doc)]
    for f in MISTAKES:
        s = items(doc)
        if not f(s, rnd):
            continue
        assert all(x.label in LABELS for x in s), (f.__name__, [x.label for x in s])
        out, notes = fix([x.w for x in s], [x.label for x in s])
        ok = " ".join(out).lower() == " ".join(right).lower() and notes
        (good if ok else bad)[f.__name__] += 1
        if not ok:
            examples[f.__name__].append(" ".join(x.w for x in s) + "  →  " + " ".join(out) + "   [" + " ".join(right) + "]")
for f in MISTAKES:
    n = f.__name__
    print(f"{n:18}{good[n]:6} düz {bad[n]:5} səhv", *(rnd.sample(examples[n], min(2, len(examples[n])))), sep="\n      " if bad[n] else " ")
print("cəmi", sum(good.values()), "düz,", sum(bad.values()), "səhv")
