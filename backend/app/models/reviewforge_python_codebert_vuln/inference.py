import ast
import json
import os
import warnings
from pathlib import Path

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

PACKAGE_DIR = Path(__file__).resolve().parent
DEFAULT_MODEL_DIR = Path(os.environ.get("REVIEWFORGE_MODEL_DIR", str(PACKAGE_DIR / "model")))

DISCLAIMER = (
    "Statistical model output for triage only. A 'Vulnerable' prediction is NOT a confirmed security "
    "vulnerability, and 'Non-Vulnerable' does NOT mean the code is safe. Review manually."
)

_STATE = {}

# ---- preprocessing: identical text to the training notebook (PREPARE_CODE_SOURCE) ----
import re

_FENCE_RE = re.compile(r"^\s*```[A-Za-z0-9_+-]*[ \t]*\n(.*?)\n?```\s*$", re.S)


def strip_markdown_fence(code):
    match = _FENCE_RE.match(code)
    return match.group(1) if match else code


def prepare_code(code, mode="preserve_layout"):
    code = strip_markdown_fence(code.replace("\r\n", "\n").replace("\r", "\n"))
    if mode == "collapse_whitespace":
        return " ".join(code.split())
    lines = [line.rstrip().expandtabs(4) for line in code.split("\n")]
    text = "\n".join(lines).strip("\n")
    return re.sub(r"\n{3,}", "\n\n", text)


def _is_valid_python(text):
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            ast.parse(text)
        return True
    except Exception:
        return False


def load_model(model_dir=None, device=None):
    model_dir = Path(model_dir) if model_dir else DEFAULT_MODEL_DIR
    key = str(model_dir.resolve())
    if key in _STATE:
        return _STATE[key]
    config = json.loads((PACKAGE_DIR / "inference_config.json").read_text(encoding="utf-8"))
    label_map = json.loads((PACKAGE_DIR / "label_map.json").read_text(encoding="utf-8"))
    id2label = {int(k): v for k, v in label_map["id2label"].items()}
    device = torch.device(device or ("cuda" if torch.cuda.is_available() else "cpu"))
    tokenizer = AutoTokenizer.from_pretrained(str(model_dir))
    model = AutoModelForSequenceClassification.from_pretrained(str(model_dir)).to(device)
    model.eval()
    config_labels = {int(k): v for k, v in model.config.id2label.items()}
    if config_labels != id2label:
        raise RuntimeError(f"Label mapping mismatch: model config {config_labels} vs label_map.json {id2label}")
    _STATE[key] = {
        "tokenizer": tokenizer,
        "model": model,
        "device": device,
        "id2label": id2label,
        "threshold": float(config["threshold"]),
        "max_length": int(config["max_length"]),
        "normalize_mode": config["normalize_mode"],
        "model_version": config["model_version"],
    }
    return _STATE[key]


def predict_python_vulnerability(code, model_dir=None, threshold=None):
    if not isinstance(code, str) or not code.strip():
        raise ValueError("code must be a non-empty string of Python source code")
    state = load_model(model_dir)
    tokenizer, model, device = state["tokenizer"], state["model"], state["device"]
    text = prepare_code(code, state["normalize_mode"])
    full_len = len(tokenizer(text, truncation=False, add_special_tokens=True)["input_ids"])
    enc = tokenizer(text, truncation=True, max_length=state["max_length"], return_tensors="pt")
    enc = {k: v.to(device) for k, v in enc.items()}
    with torch.inference_mode():
        logits = model(**enc).logits
    probs = torch.softmax(logits.float(), dim=-1)[0]
    score = float(probs[1].item())
    thr = float(state["threshold"] if threshold is None else threshold)
    label_id = int(score >= thr)
    return {
        "prediction": state["id2label"][label_id],
        "label_id": label_id,
        "vulnerability_score": round(score, 6),
        "threshold": thr,
        "token_count": full_len,
        "tokens_used": min(full_len, state["max_length"]),
        "max_length": state["max_length"],
        "truncated": full_len > state["max_length"],
        "python_syntax_valid": _is_valid_python(text),
        "model_version": state["model_version"],
        "disclaimer": DISCLAIMER,
    }


predict_vulnerability = predict_python_vulnerability

