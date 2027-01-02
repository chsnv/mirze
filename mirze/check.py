"""The finished teacher: a sentence → what is wrong, the right sentence, the rule in Azerbaijani.

python -m mirze.check "I go to school yesterday."
"""
import json
import pathlib
import re
import sys

import numpy as np
import onnxruntime as ort
import yaml
from tokenizers import Tokenizer

from .fix import fix, forms, small
from .grammar import KNOWING, agrees, grammar, leave_it, said_of_it
from .past import about_past
from .sense import Sense, apply
from .spell import spell
from .when import ALWAYS, NOW, RULE, SAYS_PAST, choose, doubtful, time_of
from .words import ACTION, STATIVE, as_typed, join, split


# The model knows only English letters: it reads Çinarə as "chinara"; the answer keeps the name as it was
LATIN = str.maketrans({"ə": "a", "ş": "sh", "ç": "ch", "ı": "i", "ğ": "g", "ö": "o", "ü": "u", "\u0307": None})


def long_form(words):
    """I'm not eat → I am not eat: the rules and the tense chooser look at whole words."""
    out = []
    for i, w in enumerate(words):
        who, _, be = w.lower().partition("'")
        j = i + 1 + (words[i + 1:i + 2] == ["not"])
        if be in ("m", "re", "s") and who in ("i", "you", "he", "she", "we", "they") and j < len(words):
            v = words[j].lower()
            if forms()["base"].get(v, v) in ACTION | KNOWING - {"own", "like", "love", "hate", "mean"} and not v.endswith("ing") and v not in ("put", "left", "got") and forms()["verbs"].get(forms()["base"].get(v, v), [""] * 3)[2] != v:
                out += [w[:len(who)], {"m": "am", "re": "are", "s": "is"}[be]]
                continue
        out.append(w)
    return out


def says_no(words):
    return any(x.lower().endswith("n't") or x.lower() in ("not", "no", "never", "nobody", "nothing", "none", "nowhere", "cannot", "without", "neither") for x in words)


# Labels that only change who the verb belongs to
NUMBER = {"FORM:s", "FORM:base", *(f"REPL:{x}" for x in ("am", "is", "are", "isn't", "aren't", "do", "does", "don't", "doesn't", "has", "have", "hasn't", "haven't"))}


HAVE = {"have", "has", "had", "haven't", "hasn't", "hadn't", "having"}


def third_form(words, labels):
    """After have it is always the third form: for call → called the model may say "second form", the same word."""
    low = [w.lower() for w in words]
    return ["FORM:en" if x == "FORM:ed" and any(low[k] in HAVE and labels[k] == "KEEP" for k in range(max(0, i - 4), i)) else x for i, x in enumerate(labels)]


def once(words, new):
    """Two changes at the same place can write a word twice: "when she is is older"."""
    pairs = {(a.lower(), b.lower()) for a, b in zip(words, words[1:])} | {("had", "had"), ("that", "that"), ("very", "very")}
    return [w for i, w in enumerate(new) if not i or not w.isalpha() or w.lower() != new[i - 1].lower() or (w.lower(),) * 2 in pairs]


SHE = {"she", "sister", "mother", "mum", "mom", "wife", "daughter", "aunt", "grandmother", "grandma", "girl", "woman", "niece", "girlfriend", "queen", "leyla", "nigar", "aysel", "aygun", "aylin", "samira", "aydan", "mary", "anna"}


def her(words, labels):
    """The model finds the place of "isn't he?" and "by himself"; whether it is a he or a she, the first words of the sentence say."""
    low = [w.lower() for w in words]
    if low[0] in ("you", "we", "they") and "," in low and low[-1:] == ["?"] and not {"think", "know", "say", "and"} & set(low[:3]):  # we are late, aren't we
        return [x[:x.index(":") + 1] + low[0] if x in ("INS:he", "INS:she", "INS:they", "INS:we", "INS:you", "REPL:he", "REPL:she", "REPL:they", "REPL:we", "REPL:you") and i >= len(low) - 2 else x for i, x in enumerate(labels)]
    start = low[:next((i for i, w in enumerate(low) if w in BE_DO), 3)][:3]
    if not SHE & set(start) or {"and", "he"} & set(low[:4]):
        return labels
    tag = len(low) - 1 - (low[-1:] == ["?"])  # …, isn't he
    return [x.replace(":himself", ":herself") if x == "REPL:himself" else x[:-2] + "she" if x in ("INS:he", "REPL:he") and low[-1:] == ["?"] and "," in low[max(0, i - 2):i] and i >= tag else x for i, x in enumerate(labels)]


BE_DO = {"is", "was", "isn't", "wasn't", "has", "hasn't", "does", "doesn't", "did", "didn't", "can", "can't", "will", "won't", "and", "but", ","}
LOW = 2.  # how much more likely a change must be than "leave it alone"


class Teacher:
    def __init__(self, folder="out", keep=0., threads=1):
        o = ort.SessionOptions()
        o.intra_op_num_threads = threads
        o.add_session_config_entry("session.x64quantprecision", "1")  # without it the model says nothing at all on a processor that has no VNNI
        self.net = ort.InferenceSession(f"{folder}/mirze.onnx", o, providers=["CPUExecutionProvider"])
        self.tok = Tokenizer.from_file(f"{folder}/model/tokenizer.json")  # without transformers, which brings torch and 220 MB with it
        self.tok.no_truncation()
        self.tok.no_padding()
        names = json.load(open(f"{folder}/model/config.json"))["id2label"]  # the labels that this very model was taught
        self.names = [names[str(i)] for i in range(len(names))]
        self.keep = keep  # higher: speaks up only when it is more sure
        sure = pathlib.Path(folder, "sure.json")
        self.sure = json.loads(sure.read_text()) if sure.exists() else {}  # made with this model by mirze/sure.py
        self.rules = yaml.safe_load(open("rules/az.yaml"))
        self.sense = None  # read when it is first asked to think

    def said(self, words):
        """→ for each word (the label, how much more likely it is than "leave it alone")."""
        e = self.tok.encode([w.lower().translate(LATIN) for w in words], is_pretokenized=True)
        z = self.net.run(None, {"input_ids": np.array([e.ids], np.int64), "attention_mask": np.array([e.attention_mask], np.int64)})[0][0]
        out, last = [("KEEP", 0.)] * len(words), None  # a word that the model cannot read stays as it is
        for t, w in enumerate(e.word_ids):
            if w is not None and w != last:
                k = int(z[t].argmax())
                out[w] = (self.names[k], float(z[t][k] - z[t][0]))
            last = w
        return out

    def labels(self, words, certain=False):
        """certain: a mistake has been found already, so that the others need not be so clear."""
        said = [("KEEP", 0.) if m <= self.keep or not w.isascii() and (x[:4] in ("FORM", "REPL", "DEL", "SWAP") or x in ("INS:a", "INS:an", "INS:the")) else (x, m)  # Şəki: no English word
                for w, (x, m) in zip(words, self.said(words))]
        if not certain and self.sure and not any(x != "KEEP" and m > self.sure.get(x, 0) and not leave_it(words, i, x) for i, (x, m) in enumerate(said)):
            return ["KEEP"] * len(words)
        return [x for x, _ in said]

    def think(self, text, level="sure"):
        """For a sentence in which check finds nothing (more): a mistake that nobody taught → (perhaps right sentence, change) or None.
        "sure" may be shown to a learner, but only as a doubt; "bold" is for the notebook."""
        if self.sense is None:
            file = pathlib.Path("out/sense.npz")
            self.sense = Sense(file) if file.exists() else False
        words = split(text)
        change = self.sense and self.sense.guess([w.lower().replace("\u0307", "") for w in words], level)
        if not change or any(not w.isascii() for w in change[2].split()):
            return None
        return as_typed(text, join(apply(words, change))), change

    def check(self, text, topic=None):
        """→ (right sentence, notes). topic: NOW or ALWAYS, what the lesson is about, for sentences without a time word.
        self.other: a second right answer when nothing tells the tense, else None."""
        self.other = None
        if not text.strip():
            return text, []
        m = re.match(r"i (isn't|aren't|is|are) (?:not )?([a-z]+)", text.lower())
        if m and .75 <= said_of_it(m[2]) < .985:  # "I isn't hot": it isn't hot, or I am not hot
            answers = [self._check(text, None), self._check(re.sub(m[1], "am not" if "n't" in m[1] else "am", text, count=1), None)]
            self.other = answers[1]
            return answers[0]
        when = time_of(text) or topic
        if not when and not SAYS_PAST.search(text):
            words, _ = grammar(long_form(spell(split(text))[0]))
            labels = self.labels(words)
            if any(True for _ in doubtful(words, labels)):
                do = any(x in ("REPL:do", "REPL:does", "REPL:don't", "REPL:doesn't") for x in labels) or any(a == "DEL" and b in ("FORM:s", "FORM:base") and w.lower() in ("is", "are", "am") for a, b, w in zip(labels, labels[1:], words))  # the model's own choice comes first
                answers = [self._check(text, w) for w in ((ALWAYS, NOW) if do else (NOW, ALWAYS))]
                if answers[0][0] != answers[1][0]:
                    self.other = answers[1]
                return answers[0]
        return self._check(text, when)

    def _check(self, text, when):
        words, notes = spell(split(text))
        words, more = grammar(long_form(words), early=True)
        notes += more
        seen = [words]
        for _ in range(3):  # one word can need two things, and one mistake can hide another: "it rains now" → raining → is raining
            labels, places = third_form(words, self.labels(words, seen[1:] != [])), set()
            if not SAYS_PAST.search(text) and not about_past([x.lower() for x in words]):  # "they waiting": without a past time it is "are", not "were"
                by = {x.lower() for x in words}  # the window broken by the wind: once; but the rooms are cleaned by her every day
                if not ("by" in by and not by & {"every", "always", "usually", "often", "sometimes", "never"} and any(x in ("INS:was", "INS:were") and forms()["base"].get(words[i].lower()) and words[i].lower()[-3:] != "ing" for i, x in enumerate(labels))):
                    labels = [{"INS:was": "INS:is", "INS:were": "INS:are"}.get(x, x) for x in labels]
                labels = ["INS:am" if x in ("INS:is", "INS:are") and i and words[i - 1].lower() == "i" else x for i, x in enumerate(labels)]
            if when and not SAYS_PAST.search(text):
                chosen = choose(words, labels, when)
                places = {k for i, _, j, base, _ in doubtful(words, labels) if base not in STATIVE for k in range(i, j + 1)}
                labels = chosen
            labels = ["KEEP" if x in NUMBER and agrees(words, i, x[5:] if x[:5] == "REPL:" else None) else x for i, x in enumerate(labels)]
            labels = ["KEEP" if x == "FORM:ing" and words[i].lower().endswith("ing") and (words[i].lower() in ("having", "doing", "being") or forms()["base"].get(words[i].lower()) or words[i].lower() not in forms()["verbs"]) else x for i, x in enumerate(labels)]  # havinging
            no = [w.lower().endswith("n't") for w in words]  # "didn't at home" → was + not: both or neither
            labels = ["KEEP" if x != "KEEP" and leave_it(words, i, x) and not (no[i] and x[:5] == "REPL:" and labels[i + 1:i + 2] == ["INS:not"]) else x for i, x in enumerate(labels)]
            labels = ["KEEP" if x == "FORM:er" and i and words[i - 1].lower() in ("more", "much") and words[i].lower().endswith("s") else x for i, x in enumerate(labels)]  # more more expensives
            if labels[0] in ("INS:a", "INS:an") and words[0][:1].isupper() and not small(words):
                labels = ["KEEP", *labels[1:]]  # Tural won't come: a name that it does not know is still a name
            labels = ["KEEP" if x == "INS:not" and i and no[i - 1] and labels[i - 1] == "KEEP" else x for i, x in enumerate(labels)]
            for i, x in enumerate(labels[1:], 1):  # cows are eating → cows eat: not "are eat"
                if x == "FORM:base" and words[i].lower().endswith("ing") and words[i - 1].lower() in ("am", "is", "are") and labels[i - 1] == "KEEP":
                    labels[i - 1] = "DEL"
            labels = her(words, labels)
            new, more = fix(words, labels)
            new = once(words, new)
            if says_no(words) and not says_no(new):  # the "not" got lost: the sentence would say the opposite
                break
            more = [(i, a, b, RULE[when] if i in places else r) for i, a, b, r in more]
            if not more or new in seen:  # nothing left, or it is turning in a circle
                break
            words = new
            seen.append(words)
            notes += more
        words, more = grammar(words)  # once more: the model may have opened the way for a rule
        notes += more
        out = as_typed(text, join(words)) if notes else text  # no mistake: the sentence as it was typed
        return out, notes if out != text else []  # changed there and back again: nothing to tell


if __name__ == "__main__":
    t = Teacher(keep=1.)
    for s in sys.argv[1:]:
        right, notes = t.check(s)
        print(f"Sən:      {s}\nDüzgünü:  {right}")
        if t.other:
            print(f"Həm də:   {t.other[0]}")
        for _, wrong, new, r in notes:
            print(f"  {wrong} → {new or '(artıqdır)'}: {t.rules[r]['qayda']}")
