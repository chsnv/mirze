"""PyTorch → ONNX with 8-bit numbers: a quarter of the size, faster on an ordinary processor."""
import pathlib

import torch
from onnxruntime.quantization import QuantType, quantize_dynamic
from transformers import AutoModelForTokenClassification, AutoTokenizer


class Plain(torch.nn.Module):
    def __init__(self, m):
        super().__init__()
        self.m = m

    def forward(self, input_ids, attention_mask):
        return self.m(input_ids=input_ids, attention_mask=attention_mask).logits


def main():
    tok = AutoTokenizer.from_pretrained("out/model")
    m = Plain(AutoModelForTokenClassification.from_pretrained("out/model", attn_implementation="eager")).eval()
    e = tok(["he go to school yesterday .", "hi ."], padding=True, return_tensors="pt")
    ax = {0: "batch", 1: "length"}
    torch.onnx.export(m, (e["input_ids"], e["attention_mask"]), "out/full.onnx", input_names=["input_ids", "attention_mask"],
                      output_names=["logits"], dynamic_axes={"input_ids": ax, "attention_mask": ax, "logits": ax}, opset_version=17, dynamo=False)
    quantize_dynamic("out/full.onnx", "out/mirze.onnx", weight_type=QuantType.QInt8, per_channel=True)
    for f in ("full.onnx", "mirze.onnx"):
        print(f, round(pathlib.Path("out", f).stat().st_size / 1e6, 1), "MB")


if __name__ == "__main__":
    main()
