"""The finished teacher: a sentence → what is wrong, the right sentence, the rule in Azerbaijani.

python -m mirze.check "I go to school yesterday."
"""
import json
import sys

import numpy as np
import onnxruntime as ort
import yaml
from transformers import AutoTokenizer

from .fix import fix
from .spell import spell
from .words import join, split


class Teacher:
    def __init__(self, model="out/mirze.onnx", keep=0., threads=1):
        o = ort.SessionOptions()
        o.intra_op_num_threads = threads
        self.net = ort.InferenceSession(model, o, providers=["CPUExecutionProvider"])
        self.tok = AutoTokenizer.from_pretrained("out/model")
        names = json.load(open("out/model/config.json"))["id2label"]  # the labels that this very model was taught
        self.names = [names[str(i)] for i in range(len(names))]
        self.keep = keep  # higher: speaks up only when it is more sure
        self.rules = yaml.safe_load(open("rules/az.yaml"))

    def labels(self, words):
        e = self.tok([[w.lower() for w in words]], is_split_into_words=True, return_tensors="np")
        z = self.net.run(None, {k: e[k].astype(np.int64) for k in ("input_ids", "attention_mask")})[0][0]
        z[:, 0] += self.keep
        out, last = [], None
        for t, w in enumerate(e.word_ids(0)):
            if w is not None and w != last:
                out.append(self.names[int(z[t].argmax())])
            last = w
        return out

    def check(self, text):
        words, notes = spell(split(text))
        seen = [words]
        for _ in range(2):  # one word can need two things: "it rains now" → raining → is raining
            new, more = fix(words, self.labels(words))
            if not more or new in seen:  # nothing left, or it is turning in a circle
                break
            words = new
            seen.append(words)
            notes += more
        return join(words), notes


if __name__ == "__main__":
    t = Teacher(keep=1.)
    for s in sys.argv[1:]:
        right, notes = t.check(s)
        print(f"Sən:      {s}\nDüzgünü:  {right}")
        for _, wrong, new, r in notes:
            print(f"  {wrong} → {new or '(artıqdır)'}: {t.rules[r]['qayda']}")
