"""Tiến trình CPU riêng để JVM và PyTorch không can thiệp PaddleOCR."""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

VERSION = "vs-public-sms-v1-phobert"
VERSION_V2 = "vs-public-sms-v2-phobert"


def verify(root, files):
    for relative, expected in files.items():
        with (root / relative).open("rb") as file:
            if hashlib.file_digest(file, "sha256").hexdigest() != expected:
                raise ValueError("Artifact mismatch")


def main():
    root = Path(sys.argv[1]).resolve()
    version = sys.argv[2]
    snapshot = {VERSION: "releases_v1.json", VERSION_V2: "releases_v2.json"}[version]
    release = json.loads(Path(__file__).with_name(snapshot).read_text("utf8"))[version]
    verify(root, release["files"])
    os.environ["HF_HUB_OFFLINE"] = "1"
    if not os.getenv("JAVA_HOME"):
        settings = subprocess.run(["java", "-XshowSettings:properties", "-version"],
                                  capture_output=True, text=True, check=True)
        for line in settings.stderr.splitlines():
            key, _, value = line.partition("=")
            if key.strip() == "java.home":
                os.environ["JAVA_HOME"] = value.strip()
                break

    import torch
    import py_vncorenlp
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    torch.set_num_threads(4)
    checkpoint = root / version / "checkpoint"
    tokenizer = AutoTokenizer.from_pretrained(checkpoint, use_fast=False, local_files_only=True)
    model = AutoModelForSequenceClassification.from_pretrained(
        checkpoint, local_files_only=True, use_safetensors=True,
    ).eval()
    if model.config.id2label != {0: "legitimate", 1: "scam"}:
        raise ValueError("Unexpected classes")
    segmenter = py_vncorenlp.VnCoreNLP(annotators=["wseg"], save_dir=str(root / "vncorenlp"))
    print("VS:ready", flush=True)
    for line in sys.stdin:
        text = " ".join(segmenter.word_segment(json.loads(line)))
        inputs = tokenizer(text, return_tensors="pt", max_length=128, truncation=True)
        with torch.inference_mode():
            score = model(**inputs).logits.softmax(dim=-1)[0, 1].item()
        print(f"VS:{score}", flush=True)


if __name__ == "__main__":
    main()
