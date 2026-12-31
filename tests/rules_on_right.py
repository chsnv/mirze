"""How often does each rule of mirze/grammar.py touch a right sentence?

python -m tests.rules_on_right 200000 6     → out of that many sentences, 6 examples a rule
"""
import bz2
import collections
import random
import sys

from mirze.grammar import RULES, one
from mirze.words import join, split

n, show = int(sys.argv[1]), int(sys.argv[2])
lines = [l.rstrip("\n").split("\t")[-1] for l in bz2.open("data/eng.tsv.bz2", "rt", encoding="utf8")]
found, seen = collections.defaultdict(list), 0
for t in random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 1).sample(lines, n):
    w = split(t)
    if not 2 < len(w) < 16:
        continue
    seen += 1
    for f in RULES:
        r = one(w, [f])
        if r:
            a, b, new, _ = r[1]
            found[f.__name__].append(f"{t}  →  {join(w[:a] + new + w[b:])}")
print(seen, "sentences,", sum(map(len, found.values())), "touched")
for f in RULES:
    x = found[f.__name__]
    print(f"{f.__name__:<22}{len(x)}")
    for t in x[:show]:
        print("     ", t)
