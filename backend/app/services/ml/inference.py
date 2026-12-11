
"""
ReviewForge AI - CodeBERT inference service.

Uses the fine-tuned Python CodeBERT model exported by the
ReviewForge Python training notebook.

Model package:
    app/models/reviewforge_python_codebert_vuln/
        inference.py
        inference_config.json
        label_map.json
        model/
            config.json
            model.safetensors

The trained model supports Python files only.

If the trained model is unavailable:
    - ALLOW_ML_DEMO_FALLBACK=True:
        Use the clearly labelled heuristic fallback.
    - ALLOW_ML_DEMO_FALLBACK=False:
        Return no predictions.

The public API remains:
    predict_files(files) -> (predictions, model_source)

model_source:
    "trained"
    "demo_fallback"
    "unavailable"
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# ---------------------------------------------------------------------
# Model package paths
# ---------------------------------------------------------------------

APP_DIR = Path(__file__).resolve().parents[2]

MODEL_PACKAGE_DIR = (
    APP_DIR / "models" / "reviewforge_python_codebert_vuln"
)

MODEL_DIR = MODEL_PACKAGE_DIR / "model"


# ---------------------------------------------------------------------
# Prediction response
# ---------------------------------------------------------------------

@dataclass
class FilePrediction:
    filename: str
    vulnerable_probability: float
    predicted_label: str  # "vulnerable" | "non_vulnerable"


# ---------------------------------------------------------------------
# Model wrapper
# ---------------------------------------------------------------------

class CodeBertModelWrapper:
    """
    Loads the exported Python CodeBERT inference package.

    The package handles:
        - Tokenization
        - Training-compatible preprocessing
        - Model loading
        - Vulnerability probability
        - Configured classification threshold
    """

    def __init__(self) -> None:
        self.predict_function = None
        self.model_source = "unavailable"

        self.allow_fallback = getattr(
            settings,
            "ALLOW_ML_DEMO_FALLBACK",
            False,
        )

        self._try_load_trained_model()

    def _try_load_trained_model(self) -> None:
        inference_file = MODEL_PACKAGE_DIR / "inference.py"
        config_file = MODEL_PACKAGE_DIR / "inference_config.json"
        label_file = MODEL_PACKAGE_DIR / "label_map.json"
        weights_file = MODEL_DIR / "model.safetensors"
        pytorch_weights = MODEL_DIR / "pytorch_model.bin"

        required_files = [
            inference_file,
            config_file,
            label_file,
        ]

        missing_files = [
            str(path)
            for path in required_files
            if not path.is_file()
        ]

        has_weights = (
            weights_file.is_file()
            or pytorch_weights.is_file()
        )

        if missing_files or not has_weights:
            logger.warning(
                "Trained Python CodeBERT package is incomplete. "
                "Missing files: %s. Model directory: %s",
                missing_files,
                MODEL_DIR,
            )
            self._enable_fallback()
            return

        try:
            from app.models.reviewforge_python_codebert_vuln.inference import (
                predict_python_vulnerability,
            )

            self.predict_function = predict_python_vulnerability

            # Actually load the model now, so we don't report
            # "trained" if the weights or dependencies are invalid.
            from app.models.reviewforge_python_codebert_vuln.inference import (
                load_model,
            )

            load_model()

            self.model_source = "trained"

            logger.info(
                "Fine-tuned Python CodeBERT model loaded successfully from %s",
                MODEL_DIR,
            )

        except Exception as exc:
            logger.exception(
                "Could not load the trained Python CodeBERT model: %s",
                exc,
            )

            self.predict_function = None
            self._enable_fallback()

    def _enable_fallback(self) -> None:
        if self.allow_fallback:
            self.model_source = "demo_fallback"
            logger.warning(
                "Using demo heuristic fallback. "
                "These results are NOT trained CodeBERT predictions."
            )
        else:
            self.model_source = "unavailable"
            logger.warning(
                "CodeBERT unavailable and demo fallback is disabled."
            )

    def predict(self, code: str) -> float:
        """Return P(vulnerable) between 0 and 1."""

        if not code or not code.strip():
            return 0.0

        if self.model_source == "trained":
            try:
                result = self.predict_function(code)

                probability = float(
                    result["vulnerability_score"]
                )

                return max(0.0, min(1.0, probability))

            except Exception as exc:
                logger.exception(
                    "Trained CodeBERT prediction failed: %s",
                    exc,
                )

                self.predict_function = None
                self._enable_fallback()

        if self.model_source == "demo_fallback":
            return self._predict_heuristic(code)

        return 0.0

    @staticmethod
    def _predict_heuristic(code: str) -> float:
        """
        Transparent demo heuristic.

        This is NOT a neural network and must not be presented
        as a trained CodeBERT prediction.
        """

        risky_patterns = [
            r"\beval\(",
            r"\bexec\(",
            r"os\.system\(",
            r"subprocess\.(call|Popen|run)\(.*shell\s*=\s*True",
            r"pickle\.loads?\(",
            r"\bstrcpy\(",
            r"\bstrcat\(",
            r"\bgets\(",
            r"\bmemcpy\(",
            r"SELECT .* \+ .*",
            r"f\"[^\"]*\{.*\}[^\"]*\"\s*\.execute",
            r"\.format\(.*\)\s*\.execute",
            r"password\s*=\s*[\"'][^\"']+[\"']",
            r"secret\s*=\s*[\"'][^\"']+[\"']",
            r"TODO|FIXME|XXX",
            r"except\s*:\s*pass",
            r"\bmalloc\(.*\)\s*;?\s*$",
        ]

        score = sum(
            1
            for pattern in risky_patterns
            if re.search(pattern, code, re.IGNORECASE)
        )

        return min(0.95, 0.08 * score) if score else 0.05


# ---------------------------------------------------------------------
# Cached model instance
# ---------------------------------------------------------------------

@lru_cache(maxsize=1)
def get_model() -> CodeBertModelWrapper:
    return CodeBertModelWrapper()


# ---------------------------------------------------------------------
# GitHub patch processing
# ---------------------------------------------------------------------

def _extract_added_lines(patch: str) -> str:
    """
    Extract added lines from a GitHub unified diff.

    Removed lines and diff metadata are ignored.
    """

    added_lines = []

    for line in patch.splitlines():

        if line.startswith("+++"):
            continue

        if line.startswith("+"):
            added_lines.append(line[1:])

    return "\n".join(added_lines).strip()


# ---------------------------------------------------------------------
# Label conversion
# ---------------------------------------------------------------------

def _get_label(
    probability: float,
    model_result: dict[str, Any] | None = None,
) -> str:
    """
    Convert model output into the labels expected by ReviewForge.

    The trained package already applies its validation-selected
    threshold, so its prediction label is preferred.
    """

    if model_result:
        prediction = str(
            model_result.get("prediction", "")
        ).strip().lower()

        if "non" in prediction or "safe" in prediction:
            return "non_vulnerable"

        if "vulnerable" in prediction:
            return "vulnerable"

    # Demo fallback classification threshold.
    return (
        "vulnerable"
        if probability >= 0.5
        else "non_vulnerable"
    )


# ---------------------------------------------------------------------
# Main public function
# ---------------------------------------------------------------------

def predict_files(
    files: list[dict],
) -> tuple[list[FilePrediction], str]:
    """
    Analyze changed files in a GitHub pull request.

    Input:
        [
            {
                "filename": "app.py",
                "patch": "@@ ... "
            }
        ]

    Output:
        (predictions, model_source)

    The trained model is used only for Python files.
    The demo fallback retains the previous heuristic behavior.
    """

    wrapper = get_model()

    predictions: list[FilePrediction] = []

    for file_data in files:

        filename = str(
            file_data.get("filename") or "unknown"
        )

        patch = file_data.get("patch") or ""

        added_lines = _extract_added_lines(patch)

        if not added_lines:
            continue

        is_python = Path(filename).suffix.lower() == ".py"

        # The fine-tuned model was trained for Python only.
        # Never apply it to Java, C++, or JavaScript.
        if wrapper.model_source == "trained" and not is_python:
            continue

        if wrapper.model_source == "unavailable":
            continue

        try:
            # The exported inference package performs its own
            # training-compatible preprocessing and tokenization.
            probability = wrapper.predict(added_lines)

            # If the trained model failed and fallback is disabled,
            # do not create a misleading prediction.
            if wrapper.model_source == "unavailable":
                continue

            model_result = None

            # Get the actual trained model label and threshold.
            if wrapper.model_source == "trained":
                model_result = wrapper.predict_function(
                    added_lines
                )

                probability = float(
                    model_result["vulnerability_score"]
                )

            predicted_label = _get_label(
                probability,
                model_result,
            )

            predictions.append(
                FilePrediction(
                    filename=filename,
                    vulnerable_probability=round(
                        probability,
                        4,
                    ),
                    predicted_label=predicted_label,
                )
            )

            logger.info(
                "File prediction: filename=%s probability=%.4f "
                "label=%s source=%s",
                filename,
                probability,
                predicted_label,
                wrapper.model_source,
            )

        except Exception:
            logger.exception(
                "Prediction failed for file: %s",
                filename,
            )

    return predictions, wrapper.model_source
