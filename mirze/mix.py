"""Two trained models → one of the same size: the average of their weights.

Both started from the same ELECTRA and learned the same labels, so their weights can be averaged.
The mix keeps what each is good at and touches fewer right sentences than either.

python -m mirze.mix <folder A> <folder B> 0.25      → out/model, a quarter of A; then python -m mirze.export
python -m mirze.mix --all <folder> <folder> ...     → out/model, the plain average of all (machines that learned side by side)
"""
import json
import pathlib
import shutil
import sys

import torch
from safetensors.torch import load_file, save_file


def average(folders):
    out, n = {}, len(folders)
    for f in folders:
        for k, v in load_file(f / "model.safetensors").items():
            out[k] = v / n + out.get(k, 0) if v.is_floating_point() else v
    pathlib.Path("out/model").mkdir(parents=True, exist_ok=True)
    for x in folders[0].glob("*.json"):
        shutil.copy(x, "out/model")
    save_file({k: v.contiguous() for k, v in out.items()}, "out/model/model.safetensors", metadata={"format": "pt"})
    print(n, "models averaged")


def main():
    if sys.argv[1] == "--all":
        folders = sorted(map(pathlib.Path, sys.argv[2:]))
        if len({(f / "config.json").read_text() for f in folders}) != 1:
            sys.exit("These learned different labels.")
        return average(folders)
    a, b, part = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), float(sys.argv[3])
    la, lb = (list(json.loads((f / "config.json").read_text())["id2label"].values()) for f in (a, b))
    if lb[:len(la)] != la:
        sys.exit("These two learned different labels.")
    x, y = load_file(a / "model.safetensors"), load_file(b / "model.safetensors")
    for k in x:  # B may know labels that are newer than A: those come from B alone
        if x[k].shape != y[k].shape:
            x[k] = torch.cat([x[k], y[k][len(x[k]):]])
    out = {k: (part * x[k] + (1 - part) * v).contiguous() if v.is_floating_point() else v for k, v in y.items()}
    save_file(out, "out/model/model.safetensors", metadata={"format": "pt"})


if __name__ == "__main__":
    main()
