"""
Loads and preprocesses the official CodeXGLUE Defect Detection dataset
(built from Devign) for CodeBERT fine-tuning.

The dataset is loaded via the Hugging Face `datasets` library, which
downloads and caches the official train/validation/test splits directly
from Microsoft's CodeXGLUE release. No synthetic samples are generated —
if the dataset cannot be downloaded (e.g. no internet access), this
module raises a clear error instead of silently fabricating data.
"""
from __future__ import annotations

import re

from datasets import load_dataset, DatasetDict
from transformers import AutoTokenizer

from ml.config import CONFIG


def clean_code(code: str) -> str:
    """Light, format-preserving cleanup: normalize line endings and strip
    trailing whitespace. Deliberately does NOT strip comments or rename
    identifiers — CodeBERT is trained on realistic source code and
    aggressive normalization tends to hurt rather than help."""
    code = code.replace("\r\n", "\n").replace("\r", "\n")
    code = "\n".join(line.rstrip() for line in code.split("\n"))
    return code.strip()


def load_defect_detection_dataset() -> DatasetDict:
    """Loads the official train/validation/test splits.

    Raises a RuntimeError with a clear, actionable message if the dataset
    can't be fetched (e.g. running fully offline) — see TRAINING_GUIDE.md
    for the expected environment (Google Colab with internet access).
    """
    try:
        dataset = load_dataset(CONFIG.dataset_name)
    except Exception as exc:  # pragma: no cover - depends on network access
        raise RuntimeError(
            "Could not load the CodeXGLUE Defect Detection (Devign) dataset via "
            f"`datasets.load_dataset('{CONFIG.dataset_name}')`. This requires "
            "internet access (e.g. run this in Google Colab, not an offline "
            f"sandbox). Original error: {exc}"
        ) from exc

    dataset = dataset.map(lambda ex: {"func": clean_code(ex["func"])})
    return dataset


def tokenize_dataset(dataset: DatasetDict, tokenizer: AutoTokenizer | None = None) -> tuple[DatasetDict, AutoTokenizer]:
    if tokenizer is None:
        tokenizer = AutoTokenizer.from_pretrained(CONFIG.base_model_name)

    def _tokenize(batch):
        return tokenizer(
            batch["func"],
            truncation=True,
            max_length=CONFIG.max_length,
            padding="max_length",
        )

    tokenized = dataset.map(_tokenize, batched=True)
    tokenized = tokenized.rename_column("target", "labels") if "target" in tokenized["train"].column_names else tokenized
    tokenized.set_format(type="torch", columns=["input_ids", "attention_mask", "labels"])
    return tokenized, tokenizer
