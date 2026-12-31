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
from .evaluate import same  # noqa: E402

LOG = pathlib.Path("out/my-tests.tsv")
HELP = """Cümlə yaz və Enter bas.
  imtahan   Mirzəni hazır suallarla yoxla (1-ci modul)
  hesab     sənin verdiyin qiymətlər
  kömək     bu yazı
  çıx       bitir"""


def show(t, sentence):
    right, notes = t.check(sentence)
    if notes:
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
        out, _ = t.check(asked)
        ok = same(out) in [same(a) for a in answers]
        good, bad = good + ok, bad + (not ok)
        print(f"{'✓' if ok else '✗'} {asked}\n    Mirzə:  {out}" + ("" if ok else f"\n    olmalı: {answers[0]}"))
    print(f"\nDüz: {good}, səhv: {bad}. Cavabları yuxarıda özün də yoxla.")


def total():
    marks = [l.split("\t")[0] for l in LOG.open()] if LOG.exists() else []
    print(f"  Sənin qiymətin: düz {marks.count('düz')}, səhv {marks.count('səhv')}")


def main():
    print("Mirzə oyanır...", end="", flush=True)
    t = Teacher(keep=2.)
    print("\r" + HELP + "\n")
    while True:
        try:
            s = input("Sən: ").strip()
            word = s.lower()
            if word in ("çıx", "cix", "exit", "q"):
                break
            if not s or word in ("kömək", "komek", "help"):
                print(HELP)
            elif word == "imtahan":
                exam(t)
            elif word == "hesab":
                total()
            else:
                out = show(t, s)
                mark = input("  Mirzə düz etdi? (b = bəli, x = xeyr, Enter = keç): ").strip().lower()
                if mark in ("b", "x"):
                    note = input("  Necə olmalı idi? ").strip() if mark == "x" else ""
                    with LOG.open("a") as f:
                        f.write("\t".join(["düz" if mark == "b" else "səhv", s, out, note]) + "\n")
        except (EOFError, KeyboardInterrupt):
            print()
            break
    total()


if __name__ == "__main__":
    sys.exit(main())
