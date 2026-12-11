"""
Evaluates the fine-tuned CodeBERT model (saved by train.py) on the official
CodeXGLUE Defect Detection test split, and generates:

  - ml/results/classification_report.txt
  - ml/results/confusion_matrix.png
  - ml/results/training_loss_curve.png
  - ml/results/validation_loss_curve.png
  - ml/results/test_metrics.json   (accuracy, precision, recall, F1)

Run this AFTER train.py. It refuses to fabricate numbers: if no trained
model / training history is found, it exits with an explanatory error
instead of generating placeholder plots.

Usage:
    python evaluate.py
"""
from __future__ import annotations

import json
import os
import sys

import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
import torch
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
)
from torch.utils.data import DataLoader
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from ml.config import CONFIG
from ml.preprocessing.data_loader import load_defect_detection_dataset, tokenize_dataset


def _require_trained_model() -> None:
    has_weights = os.path.isdir(CONFIG.output_dir) and any(
        f.endswith((".bin", ".safetensors")) for f in os.listdir(CONFIG.output_dir)
    )
    if not has_weights:
        print(
            f"ERROR: No fine-tuned model found at '{CONFIG.output_dir}'.\n"
            "Run `python train.py` first (see TRAINING_GUIDE.md). "
            "Refusing to generate evaluation results for a model that doesn't exist.",
            file=sys.stderr,
        )
        sys.exit(1)


def plot_loss_curves(history_path: str) -> None:
    if not os.path.exists(history_path):
        print(f"WARNING: {history_path} not found; skipping loss curve plots.")
        return

    with open(history_path) as f:
        history = json.load(f)

    train_points = [(h["epoch"], h["loss"]) for h in history if "loss" in h]
    eval_points = [(h["epoch"], h["eval_loss"]) for h in history if "eval_loss" in h]

    if train_points:
        epochs, losses = zip(*train_points)
        plt.figure(figsize=(7, 4))
        plt.plot(epochs, losses, marker="o")
        plt.title("Training Loss")
        plt.xlabel("Epoch")
        plt.ylabel("Loss")
        plt.tight_layout()
        plt.savefig(os.path.join(CONFIG.results_dir, "training_loss_curve.png"), dpi=150)
        plt.close()

    if eval_points:
        epochs, losses = zip(*eval_points)
        plt.figure(figsize=(7, 4))
        plt.plot(epochs, losses, marker="o", color="orange")
        plt.title("Validation Loss")
        plt.xlabel("Epoch")
        plt.ylabel("Loss")
        plt.tight_layout()
        plt.savefig(os.path.join(CONFIG.results_dir, "validation_loss_curve.png"), dpi=150)
        plt.close()


def main() -> None:
    CONFIG.ensure_dirs()
    _require_trained_model()

    print("Loading fine-tuned model + tokenizer ...")
    tokenizer = AutoTokenizer.from_pretrained(CONFIG.output_dir)
    model = AutoModelForSequenceClassification.from_pretrained(CONFIG.output_dir)
    model.eval()

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model.to(device)

    print("Loading test split ...")
    dataset = load_defect_detection_dataset()
    tokenized, _ = tokenize_dataset(dataset, tokenizer)
    test_loader = DataLoader(tokenized["test"], batch_size=CONFIG.per_device_eval_batch_size)

    all_preds, all_labels = [], []
    with torch.no_grad():
        for batch in test_loader:
            input_ids = batch["input_ids"].to(device)
            attention_mask = batch["attention_mask"].to(device)
            labels = batch["labels"]
            logits = model(input_ids=input_ids, attention_mask=attention_mask).logits
            preds = torch.argmax(logits, dim=-1).cpu().numpy()
            all_preds.extend(preds.tolist())
            all_labels.extend(labels.numpy().tolist())

    accuracy = accuracy_score(all_labels, all_preds)
    precision, recall, f1, _ = precision_recall_fscore_support(
        all_labels, all_preds, average="binary", zero_division=0
    )

    metrics = {"accuracy": accuracy, "precision": precision, "recall": recall, "f1": f1}
    with open(os.path.join(CONFIG.results_dir, "test_metrics.json"), "w") as f:
        json.dump(metrics, f, indent=2)

    report = classification_report(all_labels, all_preds, target_names=["non_vulnerable", "vulnerable"])
    with open(os.path.join(CONFIG.results_dir, "classification_report.txt"), "w") as f:
        f.write(report)

    cm = confusion_matrix(all_labels, all_preds)
    plt.figure(figsize=(5, 4))
    sns.heatmap(
        cm, annot=True, fmt="d", cmap="Blues",
        xticklabels=["non_vulnerable", "vulnerable"],
        yticklabels=["non_vulnerable", "vulnerable"],
    )
    plt.title("Confusion Matrix")
    plt.xlabel("Predicted")
    plt.ylabel("Actual")
    plt.tight_layout()
    plt.savefig(os.path.join(CONFIG.results_dir, "confusion_matrix.png"), dpi=150)
    plt.close()

    plot_loss_curves(os.path.join(CONFIG.results_dir, "training_history.json"))

    print("Evaluation complete. Results written to:", CONFIG.results_dir)
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
