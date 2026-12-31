"""Mirzəni özün yoxla: python -m mirze.play

Cümlə yaz, Mirzə cavab versin, sən de: düzdür, ya səhv. Cavabların out/my-tests.tsv faylına yazılır.
"""
import logging
import os
import pathlib
import sys
import warnings

os.environ.setdefault("HF_HUB_OFFLINE", "1")
warnings.filterwarnings("ignore")
logging.disable(logging.WARNING)

from .check import Teacher  # noqa: E402
from .evaluate import same, tricky  # noqa: E402
from .when import NOW, TOPICS  # noqa: E402

LOG = pathlib.Path("out/my-tests.tsv")
HELP = """Cümlə yaz və Enter bas.
  imtahan   Mirzəni hazır suallarla yoxla (1-ci modul)
  çətin     çaşdırıcı suallar: 90 səhv, 40 düzgün cümlə (çətin 2: ikinci test, çətin 3: adlar və hərflər)
  mövzu 3   1-ci modulun mövzusunu seç (1-9), mövzu 0 = seçilməyib
  hesab     sənin verdiyin qiymətlər
  kömək     bu yazı
  çıx       bitir"""


def show(t, sentence, topic):
    right, notes = t.check(sentence, TOPICS.get(topic))
    if notes:
        if t.other:
            time = right.split()[0] == t.other[0].split()[0]
            print("  Vaxt sözü yoxdur, ona görə iki düzgün cavab var:" if time else "  İki cür başa düşmək olur:")
            print(f"    {'indi gedir:   ' if time else 'ondan (hava): '} {right}\n    {'həmişə olur:  ' if time else 'özündən:      '} {t.other[0]}")
        else:
            print(f"  Düzgünü: {right}")
        for k, (_, wrong, new, r) in enumerate(notes):
            told = any(r == n[3] for n in notes[:k])
            print(f"    {wrong} → {new or '(artıqdır)'}" + ("" if told else f": {t.rules[r]['qayda']}"))
    else:
        print("  Mirzə səhv görmür.")
    return right


def exam(t, level="M1"):
    good = bad = 0
    for line in open("tests/levels.tsv"):
        if not line.startswith(level + "\t"):
            continue
        _, topic, wrong, answers = line.rstrip("\n").split("\t")
        answers = answers.split(";")
        asked = wrong or answers[0]
        out, _ = t.check(asked, TOPICS.get(int(topic.split()[0])))
        ok = same(out) in [same(a) for a in answers]
        good, bad = good + ok, bad + (not ok)
        print(f"{'✓' if ok else '✗'} {asked}\n    Mirzə:  {out}" + ("" if ok else f"\n    olmalı: {answers[0]}"))
    print(f"\nDüz: {good}, səhv: {bad}. Cavabları yuxarıda özün də yoxla.")


def hard(t, name="tricky"):
    count, last = {}, ""
    for kind, asked, answers, out, ok in tricky(t, name):
        if kind != last:
            print(f"\n--- {kind}")
            last = kind
        n = count.setdefault(kind, [0, 0])
        n[0], n[1] = n[0] + ok, n[1] + 1
        print(f"{'✓' if ok else '✗'} {asked}\n    Mirzə:  {out}" + ("" if ok else f"\n    olmalı: {answers[0]}"))
    print()
    for kind, (good, n) in count.items():
        print(f"  {kind:<20} {good}/{n}")
    wrong = [v for k, v in count.items() if k != "düzgündür"]
    print(f"\nSəhv cümlələr: {sum(v[0] for v in wrong)}/{sum(v[1] for v in wrong)} düzəldi. Düzgün cümlələr: {count['düzgündür'][0]}/{count['düzgündür'][1]} toxunulmadı.")


def total():
    marks = [l.split("\t")[0] for l in LOG.open()] if LOG.exists() else []
    print(f"  Sənin qiymətin: düz {marks.count('düz')}, səhv {marks.count('səhv')}")


def main():
    print("Mirzə oyanır...", end="", flush=True)
    t = Teacher(keep=2.)
    print("\r" + HELP + "\n")
    topic = 0
    while True:
        try:
            s = input("Sən: ").strip()
            word = s.lower()
            if word in ("çıx", "cıx", "çix", "cix", "exit", "q"):
                break
            if not s or word in ("kömək", "komek", "help"):
                print(HELP)
            elif word == "imtahan":
                exam(t)
            elif word.split()[0] in ("çətin", "cetin"):
                hard(t, {"2": "tricky2", "3": "names"}.get(word[-1], "tricky"))
            elif word.split()[0] in ("mövzu", "movzu") and word.split()[-1].isdigit():
                topic = int(word.split()[-1])
                kind = TOPICS.get(topic)
                print(f"  Mövzu {topic}: " + ("indi gedən iş" if kind == NOW else "adət, təkrar olunan iş" if kind else "zamanı cümlənin özü göstərir"))
            elif word == "hesab":
                total()
            else:
                out = show(t, s, topic)
                mark = input("  Mirzə düz etdi? (b = bəli, x = xeyr, Enter = keç): ").strip().lower()
                if mark in ("b", "x"):
                    note = input("  Necə olmalı idi? ").strip() if mark == "x" else ""
                    with LOG.open("a") as f:
                        f.write("\t".join(["düz" if mark == "b" else "səhv", s, out + (f" / {t.other[0]}" if t.other else ""), note]) + "\n")
        except (EOFError, KeyboardInterrupt):
            print()
            break
    total()


if __name__ == "__main__":
    sys.exit(main())
