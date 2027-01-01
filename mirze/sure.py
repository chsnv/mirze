"""How sure must the model be before it speaks up? Each kind of change gets its own limit.

python -m mirze.sure            → out/sure.json

"the is missing" is easily said of a right sentence, "has → have" hardly ever. The limit decides only whether the sentence
is wrong at all; once one mistake is certain, the others in it need no more than LOW.
"""
import bz2
import collections
import glob
import json
import random
import sys
from concurrent.futures import ProcessPoolExecutor

from .check import LOW, Teacher
from .grammar import leave_it
from .template import labels
from .words import split

TEST = 77  # the right sentences of this sample are for the last measurement, never for the choice
TRY = [2, 2.5, 3, 3.5, 4, 4.5, 5, 5.5, 6, 7, 8]


def sample(n):
    lines = [l.rstrip("\n").split("\t")[-1] for l in bz2.open("data/eng.tsv.bz2", "rt", encoding="utf8")]
    test = set(random.Random(TEST).sample(lines, 20000))
    return [x for x in random.Random(5).sample(lines, n * 2) if x not in test and 2 < len(split(x)) < 14][:n]


def exams():
    """Wrong sentences of the exams that are already open; the final ones (tests/s…) stay closed."""
    for f in sorted(glob.glob("tests/[amw][0-9]*.tsv")):
        for l in open(f, encoding="utf8"):
            q = l.rstrip("\n").split("\t")
            if len(q) > 2 and q[1]:
                yield q[1], q[2].split(";")[0]


def measure(job):
    """→ for every sentence what the model would say: [(label, how sure)], for the wrong ones only what is really wanted."""
    folder, part, parts, n = job
    t, right, wrong = Teacher(folder), [], []
    for x in sample(n)[part::parts]:
        w = split(x)
        said = [(l, m) for i, (l, m) in enumerate(t.said(w)) if l != "KEEP" and m > LOW and not leave_it(w, i, l)]
        if said:
            right.append(said)
    for a, b in list(exams())[part::parts]:
        want = labels(a, b)
        if want:
            said = [(l, m) for g, (l, m) in zip(want, t.said(split(a))) if l == g != "KEEP" and m > LOW]
            if said:
                wrong.append(said)
    return right, wrong


def choose(right, wrong, worth):
    """One limit after the other, as long as it pays: a right sentence left alone against `worth` mistakes that go unseen."""
    limit = collections.defaultdict(lambda: float(LOW))
    use = collections.defaultdict(lambda: ([], []))
    for side, rows in enumerate((right, wrong)):
        for row in rows:
            for l in {l for l, _ in row}:
                use[l][side].append(row)

    def heard(rows):
        return sum(any(m > limit[l] for l, m in row) for row in rows)

    for _ in range(4):
        for l in sorted(use):
            a, b = use[l]
            if not a:
                continue
            best = None
            for x in TRY:
                limit[l] = x
                cost = heard(a) - worth * heard(b)
                if best is None or cost < best[0] - 1e-9:
                    best = (cost, x)
            limit[l] = best[1]
    return dict(limit), heard(right), heard(wrong)


if __name__ == "__main__":
    folder, n, parts = (sys.argv[1:2] or ["out"])[0], 40000, 10
    with ProcessPoolExecutor(parts) as pool:
        got = list(pool.map(measure, [(folder, i, parts, n) for i in range(parts)]))
    right, wrong = [r for g in got for r in g[0]], [w for g in got for w in g[1]]
    print(f"before: {len(right)} of {n} right sentences touched, {len(wrong)} wrong ones noticed")
    for worth in (2, 4, 6, 10):
        limit, a, b = choose(right, wrong, worth)
        print(f"worth {worth}: {a} touched, {b} noticed")
        if worth == (float(sys.argv[2]) if len(sys.argv) > 2 else 6):
            json.dump({k: v for k, v in sorted(limit.items()) if v > LOW}, open(f"{folder}/sure.json", "w"), indent=0)
