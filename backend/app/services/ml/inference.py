
from __future__ import annotations

import json
import logging
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

DISCLAIMER = (
    "Statistical model output for triage only. A 'Vulnerable' prediction "
    "is NOT a confirmed security vulnerability, and 'Non-Vulnerable' "
    "does NOT mean the code is safe. Review manually."
)


@dataclass
class FilePrediction:
    filename: str
    vulnerable_probability: float
    predicted_label: str


class CodeBertModelWrapper:

    def __init__(self):
        self.api_url = settings.CODEBERT_SPACE_URL.strip().rstrip("/")
        self.client = None
        self.model_source = "unavailable"

    def _get_client(self):
        if not self.api_url:
            raise RuntimeError(
                "HF_VULNERABILITY_API_URL is not configured in Railway."
            )

        if self.client is None:
            from gradio_client import Client

            # The Space endpoint is public; no token argument is needed.
            self.client = Client(self.api_url)

        return self.client

    def predict(self, code: str) -> dict[str, Any]:

        if not isinstance(code, str) or not code.strip():
            raise ValueError("Code must not be empty.")

        client = self._get_client()

        result = client.predict(
            code=code,
            api_name="/predict_vulnerability",
        )

        # Handle JSON returned as a string.
        if isinstance(result, str):
            result = json.loads(result)

        # Some Gradio outputs may wrap the actual JSON in a list.
        if isinstance(result, list) and len(result) == 1:
            result = result[0]

        if not isinstance(result, dict):
            raise RuntimeError(
                f"Unexpected Vulnerability Space response: {result!r}"
            )

        if "vulnerability_score" not in result:
            raise RuntimeError(
                f"Space response has no vulnerability_score: {result}"
            )

        if "prediction" not in result:
            raise RuntimeError(
                f"Space response has no prediction: {result}"
            )

        probability = float(result["vulnerability_score"])

        if not math.isfinite(probability) or not 0.0 <= probability <= 1.0:
            raise RuntimeError(
                f"Invalid vulnerability score: {probability}"
            )

        self.model_source = "trained"
        return result

    def predict_with_details(self, code: str) -> tuple[float | None, dict[str, Any] | None]:
        try:
            result = self.predict(code)
            return float(result["vulnerability_score"]), result
        except Exception:
            logger.exception("Hugging Face CodeBERT request failed")
            self.model_source = "unavailable"
            return None, None


@lru_cache(maxsize=1)
def get_model() -> CodeBertModelWrapper:
    return CodeBertModelWrapper()


def _extract_added_lines(patch: str) -> str:
    added_lines = []

    for line in patch.splitlines():
        if line.startswith("+++"):
            continue

        if line.startswith("+"):
            added_lines.append(line[1:])

    return "\n".join(added_lines).strip()


def _get_label(result: dict[str, Any]) -> str:

    prediction = str(result.get("prediction", "")).strip().lower()

    if "non" in prediction or "safe" in prediction:
        return "non_vulnerable"

    if "vulnerable" in prediction:
        return "vulnerable"

    raise RuntimeError(
        f"Unknown prediction label returned by Space: {prediction}"
    )


def predict_files(
    files: list[dict],
) -> tuple[list[FilePrediction], str]:
    """
    Analyze changed Python files using the deployed Hugging Face
    Vulnerability Space.

    Returns:
        (predictions, model_source)

    model_source:
        trained
        unavailable
    """

    wrapper = get_model()
    predictions: list[FilePrediction] = []

    if not wrapper.api_url:
        logger.error(
            "HF_VULNERABILITY_API_URL is missing. "
            "Vulnerability prediction is unavailable."
        )
        return predictions, "unavailable"

    for file_data in files:

        filename = str(file_data.get("filename") or "unknown")

        # The fine-tuned model supports Python files only.
        if Path(filename).suffix.lower() != ".py":
            continue

        patch = file_data.get("patch") or ""
        added_lines = _extract_added_lines(patch)

        if not added_lines:
            continue

        try:
            probability, result = wrapper.predict_with_details(added_lines)
            if result is None or probability is None:
                continue

            label = _get_label(result)

            predictions.append(
                FilePrediction(
                    filename=filename,
                    vulnerable_probability=round(probability, 4),
                    predicted_label=label,
                )
            )

            logger.info(
                "Hugging Face CodeBERT prediction: "
                "filename=%s probability=%.4f label=%s",
                filename,
                probability,
                label,
            )

        except Exception:
            logger.exception(
                "Hugging Face vulnerability prediction failed for %s",
                filename,
            )

    if wrapper.model_source == "trained":
        return predictions, "trained"

    return predictions, "unavailable"

