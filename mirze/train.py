"""Teaches a small encoder to label the words. Stops when the minutes are over.

python -m mirze.train --minutes 40
python -m mirze.train --minutes 12 --start start --shard 3 --of 8 --begin 0 --end .5      → one of eight that learn side by side
"""
import argparse
import json
import random
import time

import torch
from transformers import AutoModelForTokenClassification, AutoTokenizer

from .words import LABELS

# Where a model begins that has learned nothing yet: the name, the copy in the safetensors format (data only, runs no code),
# made by Hugging Face's own converter, how many layers are kept, the learning rate
BASES = {
    "small": ("google/electra-small-discriminator", "7964615d0e87d3862556bbac0a8f531a3e9f694f", 12, 2.5e-4),  # Apache-2.0, 14 MB when ready
    "minilm": ("microsoft/MiniLM-L12-H384-uncased", "9a201d7b3ebebc5feabf9fbb4b3a4ec5d3f2440d", 12, 1.5e-4),  # MIT, 34 MB
    "electra6": ("google/electra-base-discriminator", "64af00dc502aa4d31c72bb68492ca95f3c671be1", 6, 7e-5),  # Apache-2.0, the lower half, 67 MB
    "deberta": ("microsoft/deberta-v3-xsmall", "eb2d654bf0a5b628c8be6c4be7d29118fbef95b8", 12, 1.2e-4),  # MIT, 87 MB
}


def load(path):
    return [json.loads(l) for l in open(path)]


def batches(rows, size, rnd):
    """Sentences of about the same length together: less empty work."""
    rnd.shuffle(rows)
    for k in range(0, len(rows), size * 50):
        part = sorted(rows[k:k + size * 50], key=lambda r: len(r["w"]))
        cut = [part[j:j + size] for j in range(0, len(part), size)]
        rnd.shuffle(cut)
        yield from cut


def encode(tok, rows, rnd=None):
    w = [[x.lower() for x in r["w"]] for r in rows]
    e = tok(w, is_split_into_words=True, padding=True, truncation=True, max_length=48, return_tensors="pt")
    lab = torch.full_like(e["input_ids"], -100)
    for b, r in enumerate(rows):
        last = None
        for t, word in enumerate(e.word_ids(b)):
            if word is not None and word != last:
                lab[b, t] = r["l"][word]
            last = word
    return e, lab


@torch.no_grad()
def check(model, tok, rows):
    """Precision and recall of the labels that change something."""
    model.eval()
    hit = said = there = 0
    for k in range(0, len(rows), 128):
        e, lab = encode(tok, rows[k:k + 128])
        p = model(**e).logits.argmax(-1)
        m = lab >= 0
        hit += ((p == lab) & m & (lab > 0)).sum().item()
        said += (m & (p > 0)).sum().item()
        there += (m & (lab > 0)).sum().item()
    model.train()
    return hit / max(said, 1), hit / max(there, 1)


def begin(folder):
    """A model that has learned already. Labels that it does not know yet start from nothing."""
    tok = AutoTokenizer.from_pretrained(folder)
    old = AutoModelForTokenClassification.from_pretrained(folder, use_safetensors=True)
    knew = {name: int(i) for i, name in old.config.id2label.items()}
    if [old.config.id2label[i] for i in range(len(knew))] == LABELS:
        return tok, old
    model = AutoModelForTokenClassification.from_pretrained(
        folder, use_safetensors=True, num_labels=len(LABELS), id2label=dict(enumerate(LABELS)), label2id={l: i for i, l in enumerate(LABELS)}, ignore_mismatched_sizes=True)
    with torch.no_grad():
        for i, name in enumerate(LABELS):
            if name in knew:
                model.classifier.weight[i] = old.classifier.weight[knew[name]]
                model.classifier.bias[i] = old.classifier.bias[knew[name]]
            else:
                model.classifier.weight[i] = 0
                model.classifier.bias[i] = old.classifier.bias.min()
    return tok, model


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--minutes", type=float, default=40)
    a.add_argument("--batch", type=int, default=64)
    a.add_argument("--lr", type=float, default=0., help="0: the one that suits the base")
    a.add_argument("--base", choices=BASES, default="small", help="the model to begin with when there is no --start")
    a.add_argument("--sentences", type=int, default=0, help="stop after so many sentences and not by the clock: a fair race of two bases")
    a.add_argument("--threads", type=int, default=0)
    a.add_argument("--start", help="a folder with a model to go on from")
    a.add_argument("--shard", type=int, default=0, help="which part of the rows this machine takes")
    a.add_argument("--of", type=int, default=1, help="how many machines learn side by side")
    a.add_argument("--begin", type=float, default=0., help="where in the whole plan this round begins, 0 to 1")
    a.add_argument("--end", type=float, default=1.)
    a = a.parse_args()
    if a.threads:
        torch.set_num_threads(a.threads)
    torch.manual_seed(7)
    rnd = random.Random(7 + a.shard + int(a.begin * 1000))
    base, revision, layers, lr = BASES[a.base]
    a.lr = a.lr or lr
    if a.start:
        tok, model = begin(a.start)
    else:
        tok = AutoTokenizer.from_pretrained(base, revision=revision)
        model = AutoModelForTokenClassification.from_pretrained(
            base, revision=revision, use_safetensors=True, num_hidden_layers=layers, num_labels=len(LABELS), id2label=dict(enumerate(LABELS)), label2id={l: i for i, l in enumerate(LABELS)}).float()
    rows, dev = load("data/train.jsonl")[a.shard::a.of], load("data/dev.jsonl")[:3000]
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=.01)
    start, step, seen, total, shown = time.time(), 0, 0, 0., 0
    model.train()
    print(len(rows), "rows,", sum(p.numel() for p in model.parameters()) // 1000, "k parameters", flush=True)
    while True:
        for b in batches(rows, a.batch, rnd):
            done = seen / a.sentences if a.sentences else (time.time() - start) / (a.minutes * 60)
            if done >= 1:
                p, r = check(model, tok, dev)
                print(f"end: {seen} seen, precision {p:.3f} recall {r:.3f}, {seen / (time.time() - start):.0f} a second", flush=True)
                model.save_pretrained("out/model")
                tok.save_pretrained("out/model")
                return
            for g in opt.param_groups:
                g["lr"] = a.lr * min(1, (step + 1) / (100 if a.start else 300)) * (1 - a.begin - done * (a.end - a.begin))
            e, lab = encode(tok, b)
            loss = torch.nn.functional.cross_entropy(model(**e).logits.flatten(0, 1), lab.flatten(), ignore_index=-100)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
            opt.step()
            opt.zero_grad()
            step, seen, total = step + 1, seen + len(b), total + loss.item()
            if step % 100 == 0:
                shown += 1
                text = f"{done:4.0%} {seen} seen loss {total / 100:.4f}"
                total = 0.
                if shown % 10 == 0:
                    text += " precision %.3f recall %.3f" % check(model, tok, dev[:1000])
                print(text, flush=True)


if __name__ == "__main__":
    main()
