"""Is the new model as good as the one it grew from?

python -m mirze.gate measure new.json        the marks of the model in out/
python -m mirze.gate compare new.json old.json >> summary.md        → exit 0: go on from the new one, 3: from the old one

Only the marks of the final exam are shown, never its sentences: nobody may teach what stands in it.
"""
import bz2
import json
import os
import random
import sys
from concurrent.futures import ProcessPoolExecutor

from .check import Teacher
from .evaluate import tricky
from .sure import TEST
from .words import split

RIGHT = 10000
LOST, TOUCHED = 3, 15  # so much less or more may be chance


def part(job):
    k, parts = job
    t, marks = Teacher(keep=2.), {}
    for m in range(1, 22):
        if m % parts == k:
            rows = [(kind == "düzgündür", good) for kind, _, _, _, good in tricky(t, f"s{m:02d}")]
            marks[m] = [sum(bool(g) for r, g in rows if not r), sum(not r for r, _ in rows), sum(bool(g) for r, g in rows if r), sum(r for r, _ in rows)]
    lines = [l.rstrip("\n").split("\t")[-1] for l in bz2.open("data/eng.tsv.bz2", "rt", encoding="utf8")]
    lines = [x for x in random.Random(TEST).sample(lines, RIGHT * 2) if 2 < len(split(x)) < 14][:RIGHT]
    return marks, sum(bool(t.check(x)[1]) for x in lines[k::parts])


def measure(file):
    parts = min(10, os.cpu_count() or 4)
    with ProcessPoolExecutor(parts) as pool:
        got = list(pool.map(part, [(k, parts) for k in range(parts)]))
    marks = {m: v for g in got for m, v in g[0].items()}
    out = {"final": sum(v[0] for v in marks.values()), "asked": sum(v[1] for v in marks.values()), "right": sum(v[2] for v in marks.values()),
           "of": sum(v[3] for v in marks.values()), "touched": sum(g[1] for g in got), "modules": {m: marks[m][:2] for m in sorted(marks)}}
    json.dump(out, open(file, "w"))
    print(out)


def good(new, old):
    return new["final"] >= old["final"] - LOST and new["touched"] <= old["touched"] + TOUCHED and new["right"] >= old["right"] - LOST


def compare(new, old):
    a, b = (json.load(open(f)) for f in (new, old))
    if min(a["final"], b["final"]) < a["asked"] / 2:
        sys.exit(f"{a['final']} and {b['final']} of {a['asked']}: here the test is broken, not the model")
    print("| | Əvvəlki model | Yeni model |\n|---|---|---|")
    print(f"| Yekun imtahan ({a['asked']}) | {b['final']} | **{a['final']}** |")
    print(f"| Düzgün cümlələr ({a['of']}) | {b['right']} | {a['right']} |")
    print(f"| {RIGHT} düzgün cümlədən toxunduğu | {b['touched']} | {a['touched']} |\n")
    print("| Modul | Əvvəl (90-dan) | İndi | 90-a qalır |\n|---|---|---|---|")
    for m, (x, n) in a["modules"].items():
        y = b["modules"][m][0]
        print(f"| {m} | {round(90 * y / n)} | {round(90 * x / n)} | {90 - round(90 * x / n)} |")
    ok = good(a, b)
    print("\n" + ("Geriləmə yoxdur: növbəti dərs yeni modeldən davam edir." if ok else "Yeni model geri qalıb: növbəti dərs əvvəlki modeldən davam edir."))
    return 0 if ok else 3


if __name__ == "__main__":
    if sys.argv[1] == "measure":
        measure(sys.argv[2])
    else:
        sys.exit(compare(*sys.argv[2:4]))
