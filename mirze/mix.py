"""Two trained models → one of the same size: the average of their weights.

Both started from the same ELECTRA and learned the same labels, so their weights can be averaged.
The mix keeps what each is good at and touches fewer right sentences than either.

python -m mirze.mix <folder A> <folder B> 0.25      → out/model, a quarter of A; then python -m mirze.export
"""
import json
import pathlib
import sys

from safetensors.torch import load_file, save_file


def main():
    a, b, part = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), float(sys.argv[3])
    if json.loads((a / "config.json").read_text())["id2label"] != json.loads((b / "config.json").read_text())["id2label"]:
        sys.exit("These two learned different labels.")
    x, y = load_file(a / "model.safetensors"), load_file(b / "model.safetensors")
    out = {k: (part * x[k] + (1 - part) * v).contiguous() if v.is_floating_point() else v for k, v in y.items()}
    save_file(out, "out/model/model.safetensors", metadata={"format": "pt"})


if __name__ == "__main__":
    main()
