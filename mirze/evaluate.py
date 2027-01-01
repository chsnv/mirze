"""The exam: sentences written by hand, never seen in training.

python -m mirze.evaluate            → table, and what went wrong
"""
import json
import re
import resource
import sys
import time

from .check import Teacher
from .when import TOPICS


def same(s):
    """The words alone; "I'm" and "I am", "won't" and "will not" are the same answer."""
    s = s.lower().replace("’", "'").replace("won't", "will not").replace("can't", "can not").replace("cannot", "can not").replace("n't", " not")
    for short, full in (("'m", " am"), ("'re", " are"), ("'ve", " have"), ("'ll", " will")):
        s = re.sub(short + r"\b", full, s)
    return re.sub(r"[^\w' ]|_", "", s).split()


def exam():
    for l in open("tests/sentences.tsv"):
        if l.strip() and l[0] != "#":
            wrong, right = l.rstrip("\n").split("\t")
            yield wrong, right.split(";")


def run(t, show=False):
    r = dict(fixed=0, touched=0, wrong=0, first20=0, alarms=0, right=0)
    for n, (s, good) in enumerate(exam()):
        out, notes = t.check(s)
        if [s] == good:
            r["right"] += 1
            r["alarms"] += bool(notes) or out != s
            if notes and show:
                print("  boş yerə:", s, "→", out)
            continue
        ok = same(out) in [same(g) for g in good]
        r["wrong"] += 1
        r["fixed"] += ok
        r["touched"] += bool(notes)
        r["first20"] += ok and n < 20
        if not ok and show:
            print("  düzəlmədi:", s, "→", out)
    return r


def module(t, name="M1", show=True, hint=True):
    """One module, topic by topic: {topic: [fixed, wrong sentences, false alarms, right sentences]}"""
    r = {}
    for l in open("tests/levels.tsv"):
        if not l.startswith(name + "\t"):
            continue
        _, topic, wrong, answers = l.rstrip("\n").split("\t")
        n, answers = r.setdefault(topic, [0, 0, 0, 0]), answers.split(";")
        out, notes = t.check(wrong or answers[0], TOPICS.get(int(topic.split()[0])) if hint else None)
        if wrong:
            ok = same(out) in [same(a) for a in answers]
            n[0] += ok
            n[1] += 1
        else:
            ok = not notes and out == answers[0]  # letter by letter
            n[2] += not ok
            n[3] += 1
        if not ok and show:
            print(f"  {topic}: {wrong or answers[0]} → {out}")
    for topic, n in r.items():
        print(f"{topic:<24} {n[0]}/{n[1]}   boş yerə {n[2]}/{n[3]}")
    print(name, "cəmi", *[f"{sum(n[i] for n in r.values())}/{sum(n[i + 1] for n in r.values())}" for i in (0, 2)])
    return r


def tricky(t, name="tricky"):
    """The hard exam: sentences that look right or look wrong. → (kind, asked, answers, what Mirzə said, right or not)"""
    for l in open(f"tests/{name}.tsv"):
        kind, wrong, answers = l.rstrip("\n").split("\t")
        answers = answers.split(";")
        out, notes = t.check(wrong or answers[0])
        yield kind, wrong or answers[0], answers, out, same(out) in [same(a) for a in answers] if wrong else not notes and out == answers[0]


def levels(t, show=False):
    """The second exam: by level and topic (tests/levels.tsv)."""
    good, all_, alarms, right = {}, {}, 0, 0
    for l in open("tests/levels.tsv"):
        if not l.strip() or l[0] == "#":
            continue
        level, topic, wrong, answers = l.rstrip("\n").split("\t")
        answers = answers.split(";")
        for a in answers:
            out, notes = t.check(a)
            right += 1
            alarms += bool(notes) or out != a
            if notes and show:
                print("  boş yerə:", a, "→", out)
        if wrong:
            out, _ = t.check(wrong)
            ok = same(out) in [same(a) for a in answers]
            all_[level] = all_.get(level, 0) + 1
            good[level] = good.get(level, 0) + ok
            if not ok and show and level.startswith("A1"):
                print(f"  {level} {topic}: {wrong} → {out}")
    print("səviyyələr:", ", ".join(f"{k} {good[k]}/{all_[k]}" for k in all_), f"; düzgün cümlədə boş yerə {alarms}/{right}")
    return good


def main():
    t = Teacher()
    show = "-q" not in sys.argv
    for keep in (0., 1., 2., 3.):
        t.keep = keep
        r = run(t)
        print(f"keep {keep}: düzəldi {r['fixed']}/{r['wrong']} (ilk 20-dən {r['first20']}), nəsə tapdı {r['touched']}, düzgün cümlədə boş yerə {r['alarms']}/{r['right']}")
    t.keep = 1.
    if show:
        run(t, True)
    levels(t, show)
    module(t, show=show)
    s = [x for x, _ in exam()]
    a = time.time()
    for x in s:
        t.check(x)
    print(f"bir cümlə: {(time.time() - a) / len(s) * 1000:.1f} ms, bir nüvə; proqramın bütün yaddaşı {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e3:.0f} MB")
    json.dump(run(t), open("out/result.json", "w"))


if __name__ == "__main__":
    main()
