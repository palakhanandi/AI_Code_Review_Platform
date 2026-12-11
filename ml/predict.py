"""
Standalone CLI for running the fine-tuned CodeBERT model on a snippet of
code, useful for quick sanity-checking after training (independent of the
backend service).

Usage:
    python predict.py path/to/snippet.c
    echo "int main(){ char buf[8]; gets(buf); }" | python predict.py -
"""
from __future__ import annotations

import sys

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from ml.config import CONFIG


def load_model():
    tokenizer = AutoTokenizer.from_pretrained(CONFIG.output_dir)
    model = AutoModelForSequenceClassification.from_pretrained(CONFIG.output_dir)
    model.eval()
    return model, tokenizer


def predict(code: str, model, tokenizer) -> dict:
    inputs = tokenizer(code, return_tensors="pt", truncation=True, max_length=CONFIG.max_length, padding="max_length")
    with torch.no_grad():
        logits = model(**inputs).logits
        probs = torch.softmax(logits, dim=-1)[0]
    return {
        "non_vulnerable_probability": float(probs[0]),
        "vulnerable_probability": float(probs[1]),
        "predicted_label": "vulnerable" if probs[1] >= 0.5 else "non_vulnerable",
    }


def main() -> None:
    if len(sys.argv) != 2:
        print("Usage: python predict.py <path-to-code-file | ->")
        sys.exit(1)

    source = sys.argv[1]
    code = sys.stdin.read() if source == "-" else open(source).read()

    model, tokenizer = load_model()
    result = predict(code, model, tokenizer)

    print(f"Predicted label: {result['predicted_label']}")
    print(f"Vulnerable probability:     {result['vulnerable_probability']:.4f}")
    print(f"Non-vulnerable probability: {result['non_vulnerable_probability']:.4f}")


if __name__ == "__main__":
    main()
