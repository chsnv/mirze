"""The lesson: Mirzə makes a sentence itself, the learner corrects it, Mirzə tells what was wrong.

It asks more about the topics where the learner makes mistakes. The answer is known from the pattern; an answer that is not there is not marked.
"""
import pathlib
import random

from .template import fillings, key, make, patterns

NOTES = pathlib.Path("out/ders.tsv")  # rule, right or wrong: only on this computer
RIGHT = ("düz", "duz", "düzdür", "duzdur", "düzgündür", "+")


def marks():
    """→ {rule: [last answers, 1 or 0]}"""
    out = {}
    if NOTES.exists():
        for l in NOTES.read_text(encoding="utf8").split("\n"):
            if l:
                rule, ok = l.split("\t")
                out.setdefault(rule, []).append(int(ok))
    return {r: v[-6:] for r, v in out.items()}


def weight(seen):
    """How much the topic needs a lesson: new 2, all right .3, all wrong 4."""
    return 2 if not seen else .3 + 3.7 * (1 - sum(seen) / len(seen))


def question(module=None, r=random, last=None):
    """→ (rule, sentence to show, right answers, pattern). Every fourth sentence has no mistake."""
    seen = marks()
    pool = [p for p in patterns() if module in (None, p[0]) and p != last]
    by_rule = {}
    for p in pool:
        by_rule.setdefault(p[1], []).append(p)
    rules = list(by_rule)
    while True:
        p = r.choice(by_rule[r.choices(rules, [weight(seen.get(x)) for x in rules])[0]])
        made = make(p, r.choice(list(fillings(p))))
        if made:
            _, rule, wrong, right = made
            return rule, right[0] if r.random() < .25 else wrong, right, p


def answer(t, asked, right, said):
    """→ (is it right? None: another answer, perhaps right as well; what to tell first)"""
    fine = key(asked) in map(key, right)
    if said.lower().strip(" .!") in RIGHT:
        return fine, "Düzdür, bu cümlədə səhv yoxdur." if fine else "Yox, bu cümlədə səhv var."
    if key(said) in map(key, right):
        return True, "Cümlə onsuz da düzgün idi." if fine else "Düzdür!"
    if fine:
        return False, "Bu cümlə düzgün idi, dəyişmək lazım deyildi."
    if key(said) == key(asked):
        return False, "Cümlə dəyişməyib, səhv hələ də oradadır."
    better, notes = t.check(said)
    if notes:
        return False, "Hələ düz deyil. Sənin cümləndə: " + "; ".join(f"{a} → {b or '(artıqdır)'}" for _, a, b, _ in notes)
    return None, "Cümləndə səhv görmürəm, amma başqa cavab gözləyirdim. Bunu saymıram."


def note(rule, ok):
    NOTES.parent.mkdir(exist_ok=True)
    with NOTES.open("a", encoding="utf8") as f:
        f.write(f"{rule}\t{int(ok)}\n")


def run(t, module=None, count=10):
    print(f"  {count} cümlə. Səhvi düzəldib cümləni bütöv yaz. Cümlə düzgündürsə, düz yaz. Bitirmək üçün: çıx")
    good = n = 0
    missed, last = {}, None
    while n < count:
        rule, asked, right, last = question(module, last=last)
        said = input(f"\n  {n + 1}. {asked}\n  Sən: ").strip()
        if said.lower() in ("çıx", "cıx", "çix", "cix", "q"):
            break
        ok, words = answer(t, asked, right, said)
        if ok is None:
            print(f"  ? {words}\n    Mənim cavabım: {right[0]}")
            continue
        note(rule, ok)
        n, good = n + 1, good + ok
        print(f"  {'✓' if ok else '✗'} {words}")
        if not ok:
            missed[rule] = missed.get(rule, 0) + 1
            print(f"    Düzgünü: {right[0]}")
        if key(asked) not in map(key, right):
            print(f"    {t.rules[rule]['qayda']} Məsələn: {t.rules[rule]['misal']}")
    if n:
        print(f"\n  Bal: {good}/{n}." + (" Təkrar etməli olduğun: " + ", ".join(t.rules[r]["ad"] for r in missed) + ". Növbəti dərsdə bunları daha çox soruşacağam." if missed else ""))

