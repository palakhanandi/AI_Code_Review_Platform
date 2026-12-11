"""
Fine-tunes microsoft/codebert-base for binary vulnerability/defect
prediction on the official CodeXGLUE Defect Detection (Devign) dataset.

Usage (in an environment with internet access and, ideally, a GPU — e.g.
Google Colab; see TRAINING_GUIDE.md for the full walkthrough):

    python train.py

Outputs:
  - ml/saved_model/       fine-tuned weights + tokenizer (load with
                           AutoModelForSequenceClassification.from_pretrained)
  - ml/results/           training/validation loss curves, confusion
                           matrix, classification report (from evaluate.py)

This script does NOT invent metrics. If you have not run it, ml/saved_model/
will be empty and the backend automatically runs in a clearly-labelled
demo-fallback mode (see backend/app/services/ml/inference.py) rather than
pretending a model was trained.
"""
from __future__ import annotations

import json
import os

import numpy as np
from sklearn.metrics import accuracy_score, precision_recall_fscore_support
from transformers import (
    AutoModelForSequenceClassification,
    Trainer,
    TrainingArguments,
    set_seed,
)

from ml.config import CONFIG
from ml.preprocessing.data_loader import load_defect_detection_dataset, tokenize_dataset


def compute_metrics(eval_pred):
    logits, labels = eval_pred
    preds = np.argmax(logits, axis=-1)
    precision, recall, f1, _ = precision_recall_fscore_support(labels, preds, average="binary", zero_division=0)
    accuracy = accuracy_score(labels, preds)
    return {"accuracy": accuracy, "precision": precision, "recall": recall, "f1": f1}


def main() -> None:
    CONFIG.ensure_dirs()
    set_seed(CONFIG.seed)

    print(f"Loading dataset: {CONFIG.dataset_name} ...")
    dataset = load_defect_detection_dataset()

    print("Tokenizing with CodeBERT tokenizer ...")
    tokenized, tokenizer = tokenize_dataset(dataset)

    print(f"Loading base model: {CONFIG.base_model_name} ...")
    model = AutoModelForSequenceClassification.from_pretrained(
        CONFIG.base_model_name, num_labels=CONFIG.num_labels
    )

    training_args = TrainingArguments(
        output_dir=os.path.join(CONFIG.results_dir, "checkpoints"),
        num_train_epochs=CONFIG.num_train_epochs,
        per_device_train_batch_size=CONFIG.per_device_train_batch_size,
        per_device_eval_batch_size=CONFIG.per_device_eval_batch_size,
        learning_rate=CONFIG.learning_rate,
        weight_decay=CONFIG.weight_decay,
        warmup_ratio=CONFIG.warmup_ratio,
        eval_strategy="epoch",
        save_strategy="epoch",
        logging_dir=CONFIG.logs_dir,
        logging_strategy="steps",
        logging_steps=50,
        load_best_model_at_end=True,
        metric_for_best_model="f1",
        report_to=[],
        seed=CONFIG.seed,
    )

    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=tokenized["train"],
        eval_dataset=tokenized["validation"],
        compute_metrics=compute_metrics,
    )

    print("Starting fine-tuning ...")
    train_result = trainer.train()

    print(f"Saving fine-tuned model to {CONFIG.output_dir} ...")
    trainer.save_model(CONFIG.output_dir)
    tokenizer.save_pretrained(CONFIG.output_dir)

    # Persist raw training history (used by evaluate.py to plot loss curves).
    history_path = os.path.join(CONFIG.results_dir, "training_history.json")
    with open(history_path, "w") as f:
        json.dump(trainer.state.log_history, f, indent=2)

    metrics_path = os.path.join(CONFIG.results_dir, "train_metrics.json")
    with open(metrics_path, "w") as f:
        json.dump(train_result.metrics, f, indent=2)

    print("Training complete.")
    print(f"  Model saved to: {CONFIG.output_dir}")
    print(f"  Training history: {history_path}")
    print("  Next: run `python evaluate.py` to compute test-set metrics, "
          "confusion matrix and classification report.")


if __name__ == "__main__":
    main()
