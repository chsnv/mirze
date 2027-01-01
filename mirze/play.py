"""Mirzəni özün yoxla: python -m mirze.play

Cümlə yaz, Mirzə cavab versin, sən de: düzdür, ya səhv. Cavabların out/my-tests.tsv faylına yazılır.

python -m mirze.play yeni      quraşdırılmamış yeni modellə (ən yeni out/namized-… qovluğu)
"""
import difflib
import logging
import os
import pathlib
import random
import re
import sys
import warnings

os.environ.setdefault("HF_HUB_OFFLINE", "1")
warnings.filterwarnings("ignore")
logging.disable(logging.WARNING)

from .check import Teacher  # noqa: E402
from . import lesson, notebook, template  # noqa: E402
from .evaluate import same, tricky  # noqa: E402
from .when import NOW, TOPICS  # noqa: E402
from .words import split  # noqa: E402

NEW = max(pathlib.Path("out").glob("namized-*"), default=pathlib.Path("out/namized"))  # the newest model that is not installed
LOG = pathlib.Path("out/my-tests.tsv")
HELP = """Cümlə yaz və Enter bas.
  imtahan   30 qarışıq sual: hər çətinlikdən 3 köhnə, 3 təzə. Hər dəfə başqa suallar, sonda bal
  təzə      bütün təzə suallar, çətinlik 1-5 (təzə 3: yalnız 3-cü çətinlik)
  köhnə     Mirzənin artıq gördüyü suallar, çətinlik 1-5 (köhnə 5: yalnız 5-ci)
            çətinlik: 1 çox asan, 2 sual və inkar, 3 zaman sözü, 4 iki hissəli cümlə, 5 çox səhvli
  m1        1-ci modulun əvvəlki imtahanı
  çətin     çaşdırıcı suallar: 90 səhv, 40 düzgün cümlə (çətin 2: ikinci test, çətin 3: adlar və hərflər)
  mövzu 3   1-ci modulun mövzusunu seç (1-9), mövzu 0 = seçilməyib
  fayl test.txt   fayldakı cümlələri bir-bir Mirzəyə ver
  dəftər    Mirzənin özünün tapdığı, amma ona öyrədilməmiş səhvlər: öyrənsin, ya yox?
  dərs      Mirzə özü cümlə qurur, səhvi sən tapırsan, qaydanı o deyir. Çətinlik çəkdiyini daha çox soruşur (dərs 4: yalnız 4-cü modul)
  şablon    Mirzənin özünün imtahanı: qurduğu, amma ona öyrədilməmiş 600 cümlədən neçəsini düzəldir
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
    doubt = wonder(t, right)
    if doubt:
        print(f"  Əmin deyiləm, bəlkə belə olmalıdır: {doubt}")
    return right


def wonder(t, sentence):
    """What it was not taught: the bold guess goes to the notebook, the sure one is told."""
    bold = t.think(sentence, "bold")
    if not bold:
        return None
    words = split(sentence)
    p = notebook.pattern(t.sense, words, bold[1])
    if p and p in {tuple(r) for r in notebook.lines(notebook.NO)}:
        return None
    if p:
        notebook.write(sentence, bold[0], p)
    sure = t.think(sentence)
    return sure and sure[0]


def file(t, name):
    path = pathlib.Path(name)
    if not path.is_file():
        print(f"  {name} faylı yoxdur.")
        return
    n = found = doubts = 0
    lines = [l.strip() for l in path.read_text(encoding="utf-8-sig").split("\n") if l.strip()]
    numbered = [m[1] for l in lines if (m := re.match(r"\d+[.)]\s+(.+)", l))]
    for line in numbered if 3 * len(numbered) > len(lines) else lines:  # in a numbered list the other lines are headings or translations
        if not re.match(r"[A-Za-z\"']", line):  # an empty line, or a heading such as "1–25: …"
            continue
        out, notes = t.check(line)
        doubt = wonder(t, out)
        n, found, doubts = n + 1, found + bool(notes), doubts + bool(doubt)
        print(f"{n:>4} {'səhv' if notes else 'şübhə' if doubt else 'düz':<6}{line}" + (f"\n{'':<11}→ {out}" if notes else "") + (f"\n{'':<11}? {doubt}" if doubt else ""))
    print(f"\n  {n} cümlə: {found} cümlədə səhv tapdı, {doubts} cümlədə şübhələndi.")


def pages(t):
    all_ = notebook.pages()
    ready = [x for x in all_ if len(x[1]) >= notebook.ENOUGH]
    print(f"  Dəftərdə {len(all_)} növ səhv var, {len(ready)} növü ən azı {notebook.ENOUGH} cümlədə təkrarlanıb.")
    for p, seen in all_[:20]:
        print(f"\n  {notebook.shown(p)}   ({len(seen)} cümlə)")
        for a, b in seen[:3]:
            print(f"      {a}  →  {b}")
        if len(seen) >= notebook.ENOUGH:
            mark = input("  Mirzə bunu öyrənsin? (b = bəli, x = səhv fikirdir, Enter = sonra): ").strip().lower()
            if mark in ("b", "x"):
                notebook.answer(p, mark == "b")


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


MODULE = {"a1d": 1, "m2b": 2, "m3b": 3}


def difficulty(kind, wrong, right):
    """1 to 5 for the questions that were written without a level."""
    a, b = same(wrong or right), same(right)
    changes = sum(op[0] != "equal" for op in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes())
    text = " ".join(a)
    if changes >= 3 or len(re.findall(r"[.?!] ", (wrong or right) + " ")) > 1 and changes >= 2:
        return 5
    if "yoxsa" in kind or "," in right or re.search(r"\b(when|while|because|but|since i|who|that)\b", text) and not re.match(r"(when|who)\b", text):
        return 4
    if changes == 2 or len(a) >= 8 or re.search(r"\b(ago|since|for|now|yesterday|last|already|yet|every)\b", text):
        return 3
    return 2 if right.endswith("?") or re.search(r"n't\b|\bnot\b|\bnever\b", right) else 1


def questions(old):
    """→ [(level, module, wrong or None, answers)]"""
    out = []
    if old:
        for name, module in MODULE.items():
            for line in open(f"tests/{name}.tsv"):
                kind, wrong, answers = line.rstrip("\n").split("\t")
                out.append((difficulty(kind, wrong, answers.split(";")[0]), module, wrong, answers.split(";")))
        for name in ("tricky", "tricky2"):  # sentences with several mistakes
            for line in open(f"tests/{name}.tsv"):
                kind, wrong, answers = line.rstrip("\n").split("\t")
                if kind == "çox səhv":
                    out.append((5, 1, wrong, answers.split(";")))
    else:
        for line in open("tests/seviyye.tsv"):
            level, module, wrong, answers = line.rstrip("\n").split("\t")
            out.append((int(level), int(module), wrong, answers.split(";")))
    return sorted(out, key=lambda x: x[:2])


def by_level(t, asked, quiet=False):
    """Asks, shows every answer, then the result by difficulty and by module. A right sentence has to stay as it is."""
    levels, modules, kinds, last = {}, {}, {"düz": 0, "susdu": 0, "yanlış": 0, "boş yerə": 0}, 0
    for level, module, wrong, answers in asked:
        if level != last and not quiet:
            print(f"\n--- Çətinlik {level}")
            last = level
        q = wrong or answers[0]
        out, notes = t.check(q)
        ok = same(out) in [same(a) for a in answers] if wrong else not notes and out == q
        kinds["düz" if ok else "boş yerə" if not wrong else "susdu" if same(out) == same(q) else "yanlış"] += 1
        for table, key in ((levels, level), (modules, module)):
            n = table.setdefault(key, [0, 0])
            n[0], n[1] = n[0] + ok, n[1] + 1
        if not quiet:
            print(f"{'✓' if ok else '✗'} {q}" + ("" if wrong else "   (düzgün cümlə)") + f"\n    Mirzə:  {out}" + ("" if ok else f"\n    olmalı: {answers[0]}"))
    print()
    for name, table in (("Çətinlik", levels), ("Modul", modules)):
        for key in sorted(table):
            good, n = table[key]
            print(f"  {name} {key}  {'█' * round(20 * good / n):<20} {good}/{n}")
    good, n = kinds["düz"], len(asked)
    print(f"\n  Bal: {round(100 * good / n) if n else 0}/100. Düz {good}/{n}, susdu {kinds['susdu']}, yanlış düzəltdi {kinds['yanlış']}, düzgün cümləyə toxundu {kinds['boş yerə']}.")


def mixed():
    """30 questions: three seen and three new ones of each difficulty."""
    out = []
    for level in range(1, 6):
        for old in (True, False):
            pool = [q for q in questions(old) if q[0] == level]
            out += random.sample(pool, min(3, len(pool)))
    return out


def total():
    marks = [l.split("\t")[0] for l in LOG.open()] if LOG.exists() else []
    print(f"  Sənin qiymətin: düz {marks.count('düz')}, səhv {marks.count('səhv')}")


def main():
    folder = NEW if sys.argv[1:] in (["yeni"], ["new"]) else pathlib.Path("out")
    if not (folder / "mirze.onnx").exists():
        sys.exit(f"{folder} qovluğunda model yoxdur.")
    print("Mirzə oyanır...", end="", flush=True)
    t = Teacher(folder, keep=2.)
    print("\r" + ("YENİ MODEL (quraşdırılmayıb)" if folder == NEW else "Quraşdırılmış model") + "\n" + HELP + "\n")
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
                by_level(t, mixed())
            elif word.split()[0] in ("təzə", "teze", "köhnə", "kohne", "kohnə", "köhne"):
                level = word.split()[-1]
                if level != word.split()[0] and level not in "12345":
                    print("  Çətinlik 1-dən 5-ə qədərdir, məsələn: təzə 3")
                else:
                    by_level(t, [q for q in questions(word[0] == "k") if level not in "12345" or q[0] == int(level)])
            elif word == "m1":
                exam(t)
            elif word.split()[0] in ("çətin", "cetin") and word.split()[-1] in ("4", "5"):
                print(f"  çətin testi üç dənədir: çətin, çətin 2, çətin 3. Çətinlik {word[-1]} üçün yaz: təzə {word[-1]} və ya köhnə {word[-1]}")
            elif word.split()[0] in ("çətin", "cetin"):
                hard(t, {"2": "tricky2", "3": "names"}.get(word[-1], "tricky"))
            elif word.split()[0] in ("mövzu", "movzu") and word.split()[-1].isdigit():
                topic = int(word.split()[-1])
                kind = TOPICS.get(topic)
                print(f"  Mövzu {topic}: " + ("indi gedən iş" if kind == NOW else "adət, təkrar olunan iş" if kind else "zamanı cümlənin özü göstərir"))
            elif word.split()[0] in ("fayl", "file") and len(word.split()) > 1:
                file(t, s.split(None, 1)[1])
            elif word in ("dəftər", "defter"):
                pages(t)
            elif word.split()[0] in ("dərs", "ders"):
                number = word.split()[-1]
                if number.isdigit() and int(number) not in {p[0] for p in template.patterns()}:
                    print("  Bu modulun şablonları hələ yoxdur.")
                else:
                    lesson.run(t, int(number) if number.isdigit() else None)
            elif word in ("şablon", "sablon"):
                table, wrong = template.test(folder, 600, seed=random.random(), teacher=t)
                for m, (a, b, c, d) in sorted(table.items()):
                    print(f"  Modul {m}: səhv cümlələrdən {a}/{b} düzəldi, düzgün cümlələrdən {c}/{d} toxunulmadı")
                for _, a, out, right in wrong[:15]:
                    print(f"  ✗ {a}\n      Mirzə:  {out}\n      olmalı: {right}")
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
