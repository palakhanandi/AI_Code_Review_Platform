
"""
ReviewForge AI - Python code similarity (Siamese CodeBERT) inference.

Transformers is imported lazily inside SimilarityEngine.from_directory()
so FastAPI does not load it during application startup.
"""

from __future__ import annotations

import ast
import json
import os
import re
import textwrap
import threading
import warnings

from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Union

import torch
import torch.nn as nn
import torch.nn.functional as F

from safetensors.torch import load_file as _load_safetensors
from safetensors.torch import save_file as _save_safetensors


__all__ = [
    "load_model",
    "get_code_embedding",
    "get_code_embeddings",
    "calculate_similarity",
    "predict_similarity",
    "find_similar_functions",
    "find_cross_file_similarities",
    "extract_functions",
    "get_thresholds",
    "prepare_code",
    "tokenize_batch",
    "SiameseCodeBERT",
    "SimilarityEngine",
    "export_model_dir",
    "InvalidPythonError",
    "MODEL_DIR_ENV_VAR",
    "DISCLAIMER",
]


PACKAGE_DIR = Path(__file__).resolve().parent

MODEL_DIR_ENV_VAR = "REVIEWFORGE_SIMILARITY_MODEL_DIR"
HEAD_FILENAME = "head.safetensors"

SIMILAR_LABEL = "Similar"
NOT_SIMILAR_LABEL = "Not Similar"

FEATURE_NAME = "python_code_similarity"

DISCLAIMER = (
    "Statistical similarity score for triage only. Similarity does not "
    "prove plagiarism, copying or identical behaviour, and it is not a "
    "security-vulnerability signal. cosine_similarity and "
    "classification_probability are different, uncalibrated quantities. "
    "Review matches manually."
)


class InvalidPythonError(ValueError):
    """Raised when require_valid_python=True and input is invalid Python."""


# =========================================================
# PREPROCESSING
# =========================================================

PREPROCESS_CONFIG = {
    "version": 1,
    "strip_markdown_fence": True,
    "normalize_newlines": True,
    "expand_tabs": 4,
    "rstrip_lines": True,
    "dedent": True,
    "strip_single_function_docstring": True,
    "max_consecutive_blank_lines": 1,
}

_FENCE_RE = re.compile(
    r"^\s*```[A-Za-z0-9_+-]*[ \t]*\n(.*?)\n?```\s*$",
    re.S,
)


def _parse_quiet(text: str):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return ast.parse(text)


def _strip_single_function_docstring(text: str) -> str:

    try:
        tree = _parse_quiet(text)
    except Exception:
        return text

    if len(tree.body) != 1:
        return text

    if not isinstance(
        tree.body[0],
        (ast.FunctionDef, ast.AsyncFunctionDef),
    ):
        return text

    func = tree.body[0]

    if not func.body:
        return text

    first = func.body[0]

    if not (
        isinstance(first, ast.Expr)
        and isinstance(first.value, ast.Constant)
        and isinstance(first.value.value, str)
    ):
        return text

    lines = text.split("\n")

    start = first.lineno - 1
    end = first.end_lineno

    head = lines[start]

    if first.col_offset != len(head) - len(head.lstrip()):
        return text

    tail_raw = (
        lines[end - 1]
        .encode("utf-8")[first.end_col_offset:]
        .decode("utf-8", errors="ignore")
        .strip()
    )

    if tail_raw and not tail_raw.startswith("#"):
        return text

    indent = head[:first.col_offset]

    replacement = (
        [indent + "pass"]
        if len(func.body) == 1
        else []
    )

    return "\n".join(
        lines[:start] + replacement + lines[end:]
    )


def prepare_code(code: str) -> str:

    code = code.replace("\r\n", "\n").replace("\r", "\n")

    match = _FENCE_RE.match(code)

    if match:
        code = match.group(1)

    code = "\n".join(
        line.expandtabs(4).rstrip()
        for line in code.split("\n")
    )

    code = textwrap.dedent(code).strip("\n")

    code = _strip_single_function_docstring(code)

    code = re.sub(r"\n{3,}", "\n\n", code)

    return code.strip("\n")


def _is_valid_python(text: str) -> bool:

    try:
        _parse_quiet(text)
        return True
    except Exception:
        return False


# =========================================================
# TOKENIZATION
# =========================================================

def tokenize_batch(
    tokenizer,
    texts: Sequence[str],
    max_length: int,
) -> Dict[str, Any]:

    full = tokenizer(
        list(texts),
        add_special_tokens=True,
        truncation=False,
        padding=False,
        return_attention_mask=False,
        verbose=False,
    )["input_ids"]

    pad_id = tokenizer.pad_token_id
    eos_id = tokenizer.sep_token_id

    seqs = []
    token_counts = []
    truncated = []

    for ids in full:

        token_counts.append(len(ids))

        if len(ids) > max_length:
            ids = ids[:max_length - 1] + [eos_id]
            truncated.append(True)
        else:
            truncated.append(False)

        seqs.append(ids)

    width = max(len(s) for s in seqs)

    input_ids = torch.full(
        (len(seqs), width),
        pad_id,
        dtype=torch.long,
    )

    attention_mask = torch.zeros(
        (len(seqs), width),
        dtype=torch.long,
    )

    for i, sequence in enumerate(seqs):

        input_ids[i, :len(sequence)] = torch.tensor(
            sequence,
            dtype=torch.long,
        )

        attention_mask[i, :len(sequence)] = 1

    return {
        "input_ids": input_ids,
        "attention_mask": attention_mask,
        "token_counts": token_counts,
        "truncated": truncated,
    }


# =========================================================
# MODEL
# =========================================================

class PairHead(nn.Module):

    def __init__(
        self,
        hidden_size: int,
        head_hidden: int = 512,
        dropout: float = 0.1,
    ):

        super().__init__()

        self.net = nn.Sequential(
            nn.Linear(2 * hidden_size + 1, head_hidden),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(head_hidden, 1),
        )

    def forward(self, emb_a, emb_b):

        cos = (emb_a * emb_b).sum(
            dim=-1,
            keepdim=True,
        )

        features = torch.cat(
            [
                torch.abs(emb_a - emb_b),
                emb_a * emb_b,
                cos,
            ],
            dim=-1,
        )

        return self.net(features).squeeze(-1), cos.squeeze(-1)


class SiameseCodeBERT(nn.Module):

    def __init__(
        self,
        encoder: nn.Module,
        head_hidden: int = 512,
        dropout: float = 0.1,
    ):

        super().__init__()

        self.encoder = encoder
        self.hidden_size = int(encoder.config.hidden_size)

        self.head = PairHead(
            self.hidden_size,
            head_hidden,
            dropout,
        )

    def encode(
        self,
        input_ids: torch.Tensor,
        attention_mask: torch.Tensor,
    ):

        hidden = self.encoder(
            input_ids=input_ids,
            attention_mask=attention_mask,
        ).last_hidden_state

        mask = attention_mask.unsqueeze(-1).to(hidden.dtype)

        pooled = (
            (hidden * mask).sum(dim=1)
            / mask.sum(dim=1).clamp(min=1e-6)
        )

        return F.normalize(
            pooled.float(),
            p=2,
            dim=-1,
        )

    def forward(self, ids_a, mask_a, ids_b, mask_b):

        n = ids_a.size(0)

        embeddings = self.encode(
            torch.cat([ids_a, ids_b], dim=0),
            torch.cat([mask_a, mask_b], dim=0),
        )

        emb_a = embeddings[:n]
        emb_b = embeddings[n:]

        logits, cosine = self.head(emb_a, emb_b)

        return {
            "logits": logits,
            "cosine": cosine,
            "emb_a": emb_a,
            "emb_b": emb_b,
        }


def export_model_dir(
    model: SiameseCodeBERT,
    tokenizer,
    model_dir: Union[str, Path],
):

    model_dir = Path(model_dir)
    model_dir.mkdir(parents=True, exist_ok=True)

    model.encoder.save_pretrained(str(model_dir))
    tokenizer.save_pretrained(str(model_dir))

    head_state = {
        key: value.detach().cpu().contiguous()
        for key, value in model.head.state_dict().items()
    }

    _save_safetensors(
        head_state,
        str(model_dir / HEAD_FILENAME),
    )


# =========================================================
# SIMILARITY ENGINE
# =========================================================

class SimilarityEngine:

    def __init__(
        self,
        model: SiameseCodeBERT,
        tokenizer,
        config: Dict[str, Any],
        device: torch.device,
        model_dir: Optional[Path] = None,
    ):

        self.model = model.to(device).eval()
        self.tokenizer = tokenizer
        self.device = device
        self.model_dir = model_dir

        self.max_length = int(config["max_length"])
        self.threshold = float(config["threshold"])

        self.threshold_high_precision = float(
            config.get(
                "threshold_high_precision",
                config["threshold"],
            )
        )

        self.model_version = str(
            config.get("model_version", "unknown")
        )

        self.embedding_dim = int(model.hidden_size)

        self.batch_size = (
            16 if device.type == "cuda" else 8
        )

    @classmethod
    def from_directory(
        cls,
        model_dir: Union[str, Path],
        device: Optional[str] = None,
    ) -> "SimilarityEngine":

        # IMPORTANT:
        # Transformers loads only when this method is called.
        from transformers import AutoModel, AutoTokenizer

        model_dir = Path(model_dir)
        package_dir = PACKAGE_DIR

        needed = [
            package_dir / "inference_config.json",
            package_dir / "model_config.json",
            package_dir / "label_map.json",
            model_dir / "config.json",
            model_dir / HEAD_FILENAME,
        ]

        missing = [
            str(path)
            for path in needed
            if not path.is_file()
        ]

        if missing or not (
            (model_dir / "model.safetensors").is_file()
            or (model_dir / "pytorch_model.bin").is_file()
        ):

            raise FileNotFoundError(
                "Incomplete similarity model package. "
                f"Missing: {missing} (model dir: {model_dir})"
            )

        config = json.loads(
            (package_dir / "inference_config.json").read_text(
                encoding="utf-8"
            )
        )

        model_config = json.loads(
            (package_dir / "model_config.json").read_text(
                encoding="utf-8"
            )
        )

        label_map = json.loads(
            (package_dir / "label_map.json").read_text(
                encoding="utf-8"
            )
        )

        id2label = {
            int(key): value
            for key, value in label_map["id2label"].items()
        }

        if id2label != {
            0: NOT_SIMILAR_LABEL,
            1: SIMILAR_LABEL,
        }:

            raise RuntimeError(
                f"Unexpected label_map.json: {id2label}"
            )

        dev = torch.device(
            device
            or (
                "cuda"
                if torch.cuda.is_available()
                else "cpu"
            )
        )

        tokenizer = AutoTokenizer.from_pretrained(
            str(model_dir)
        )

        encoder = AutoModel.from_pretrained(
            str(model_dir),
            add_pooling_layer=False,
        )

        head_cfg = model_config["head"]

        model = SiameseCodeBERT(
            encoder,
            head_hidden=int(head_cfg["hidden"]),
            dropout=float(head_cfg["dropout"]),
        )

        model.head.load_state_dict(
            _load_safetensors(
                str(model_dir / HEAD_FILENAME)
            )
        )

        if model.hidden_size != int(
            model_config["embedding_dim"]
        ):

            raise RuntimeError(
                "Embedding dimension mismatch between "
                "model_config.json and encoder."
            )

        return cls(
            model,
            tokenizer,
            config,
            dev,
            model_dir,
        )

    def prepare(self, code: str) -> str:
        return prepare_code(code)

    def count_tokens(self, prepared: Sequence[str]) -> List[int]:

        ids = self.tokenizer(
            list(prepared),
            add_special_tokens=True,
            truncation=False,
            padding=False,
            return_attention_mask=False,
            verbose=False,
        )["input_ids"]

        return [len(item) for item in ids]

    @torch.inference_mode()
    def embed_prepared(self, prepared: Sequence[str]):

        n = len(prepared)

        output = torch.empty(
            (n, self.embedding_dim),
            dtype=torch.float32,
        )

        token_counts = [0] * n
        truncated = [False] * n

        order = sorted(
            range(n),
            key=lambda i: len(prepared[i]),
        )

        for start in range(0, n, self.batch_size):

            indices = order[
                start:start + self.batch_size
            ]

            encoded = tokenize_batch(
                self.tokenizer,
                [prepared[i] for i in indices],
                self.max_length,
            )

            embeddings = self.model.encode(
                encoded["input_ids"].to(self.device),
                encoded["attention_mask"].to(self.device),
            ).cpu()

            output[indices] = embeddings

            for j, i in enumerate(indices):

                token_counts[i] = encoded["token_counts"][j]
                truncated[i] = encoded["truncated"][j]

        return output, token_counts, truncated

    def embed(self, codes: Sequence[str]):

        prepared = [
            self.prepare(code)
            for code in codes
        ]

        valid = [
            _is_valid_python(code)
            for code in prepared
        ]

        embeddings, token_counts, truncated = (
            self.embed_prepared(prepared)
        )

        infos = []

        for i in range(len(prepared)):

            infos.append({
                "token_count": token_counts[i],
                "tokens_used": min(
                    token_counts[i],
                    self.max_length,
                ),
                "truncated": truncated[i],
                "python_syntax_valid": valid[i],
            })

        return embeddings, infos

    @torch.inference_mode()
    def pair_scores(
        self,
        emb_a: torch.Tensor,
        emb_b: torch.Tensor,
        chunk: int = 4096,
    ):

        cos_all = []
        prob_all = []

        for start in range(0, emb_a.size(0), chunk):

            a = emb_a[start:start + chunk].to(self.device)
            b = emb_b[start:start + chunk].to(self.device)

            logits, cosine = self.model.head(a, b)

            cos_all.append(cosine.cpu())

            prob_all.append(
                torch.sigmoid(logits.float()).cpu()
            )

        if not cos_all:
            return torch.tensor([]), torch.tensor([])

        return (
            torch.cat(cos_all),
            torch.cat(prob_all),
        )


# =========================================================
# CACHED MODEL LOADING
# =========================================================

_ENGINES: Dict[Any, SimilarityEngine] = {}

_ENGINE_LOCK = threading.Lock()


def _resolve_model_dir(model_dir=None) -> Path:

    if model_dir:
        return Path(model_dir).expanduser().resolve()

    env = os.environ.get(MODEL_DIR_ENV_VAR)

    return (
        Path(env).expanduser()
        if env
        else PACKAGE_DIR / "model"
    ).resolve()


def load_model(model_dir=None, device=None) -> SimilarityEngine:

    resolved = _resolve_model_dir(model_dir)

    key = (
        str(resolved),
        device or "auto",
    )

    def _lookup():

        engine = _ENGINES.get(key)

        if engine is None and device is None:

            engine = next(
                (
                    engine
                    for (directory, _), engine in _ENGINES.items()
                    if directory == str(resolved)
                ),
                None,
            )

        return engine

    engine = _lookup()

    if engine is not None:
        return engine

    with _ENGINE_LOCK:

        engine = _lookup()

        if engine is None:

            engine = SimilarityEngine.from_directory(
                resolved,
                device,
            )

            _ENGINES[key] = engine

    return engine


def _check_code(code: Any, name: str = "code") -> str:

    if not isinstance(code, str) or not code.strip():

        raise ValueError(
            f"{name} must be a non-empty string of Python source code"
        )

    return code


def _require_valid(
    info: Dict[str, Any],
    flag: bool,
    name: str,
):

    if flag and not info["python_syntax_valid"]:

        raise InvalidPythonError(
            f"{name} is not syntactically valid Python"
        )


def _r(x: float) -> float:
    return round(float(x), 6)


def get_thresholds(model_dir=None) -> Dict[str, float]:

    engine = load_model(model_dir)

    return {
        "default": engine.threshold,
        "high_precision": engine.threshold_high_precision,
    }


# =========================================================
# PUBLIC API
# =========================================================

def get_code_embeddings(
    codes: Sequence[str],
    model_dir=None,
    require_valid_python: bool = False,
) -> Dict[str, Any]:

    if not codes:
        raise ValueError("codes must be a non-empty list")

    for i, code in enumerate(codes):
        _check_code(code, f"codes[{i}]")

    engine = load_model(model_dir)

    embeddings, infos = engine.embed(codes)

    for i, info in enumerate(infos):
        _require_valid(
            info,
            require_valid_python,
            f"codes[{i}]",
        )

    return {
        "embeddings": embeddings.tolist(),
        "items": infos,
        "dimension": engine.embedding_dim,
        "normalized": True,
        "model_version": engine.model_version,
    }


def get_code_embedding(
    code: str,
    model_dir=None,
    require_valid_python: bool = False,
) -> Dict[str, Any]:

    _check_code(code)

    engine = load_model(model_dir)

    embeddings, infos = engine.embed([code])

    _require_valid(
        infos[0],
        require_valid_python,
        "code",
    )

    return {
        "embedding": embeddings[0].tolist(),
        "dimension": engine.embedding_dim,
        "normalized": True,
        **infos[0],
        "max_length": engine.max_length,
        "model_version": engine.model_version,
    }


def calculate_similarity(
    code_a: str,
    code_b: str,
    model_dir=None,
    require_valid_python: bool = False,
) -> Dict[str, Any]:

    _check_code(code_a, "code_a")
    _check_code(code_b, "code_b")

    engine = load_model(model_dir)

    embeddings, infos = engine.embed([
        code_a,
        code_b,
    ])

    _require_valid(infos[0], require_valid_python, "code_a")
    _require_valid(infos[1], require_valid_python, "code_b")

    cosine = float(
        torch.dot(
            embeddings[0],
            embeddings[1],
        ).item()
    )

    return {
        "cosine_similarity": _r(cosine),
        "score_range": [-1.0, 1.0],
        "a": infos[0],
        "b": infos[1],
        "model_version": engine.model_version,
        "disclaimer": DISCLAIMER,
    }


def predict_similarity(
    code_a: str,
    code_b: str,
    model_dir=None,
    threshold: Optional[float] = None,
    require_valid_python: bool = False,
) -> Dict[str, Any]:

    _check_code(code_a, "code_a")
    _check_code(code_b, "code_b")

    engine = load_model(model_dir)

    thr = (
        engine.threshold
        if threshold is None
        else float(threshold)
    )

    if not 0 <= thr <= 1:
        raise ValueError("threshold must be between 0 and 1")

    embeddings, infos = engine.embed([
        code_a,
        code_b,
    ])

    _require_valid(infos[0], require_valid_python, "code_a")
    _require_valid(infos[1], require_valid_python, "code_b")

    cosine, probability = engine.pair_scores(
        embeddings[0:1],
        embeddings[1:2],
    )

    p = float(probability[0].item())

    label_id = int(p >= thr)

    return {
        "classification": (
            SIMILAR_LABEL
            if label_id
            else NOT_SIMILAR_LABEL
        ),
        "label_id": label_id,
        "classification_probability": _r(p),
        "cosine_similarity": _r(cosine[0].item()),
        "threshold": thr,
        "threshold_applies_to": "classification_probability",
        "a": infos[0],
        "b": infos[1],
        "model_version": engine.model_version,
        "disclaimer": DISCLAIMER,
    }


def find_similar_functions(
    query_code: str,
    candidate_codes: Sequence[Union[str, Dict[str, Any]]],
    model_dir=None,
    top_k: int = 5,
    threshold: Optional[float] = None,
) -> Dict[str, Any]:

    _check_code(query_code, "query_code")

    if not candidate_codes:
        raise ValueError("candidate_codes must be a non-empty list")

    candidates = []

    for i, candidate in enumerate(candidate_codes):

        meta = (
            dict(candidate)
            if isinstance(candidate, dict)
            else {"code": candidate}
        )

        _check_code(
            meta.get("code"),
            f"candidate_codes[{i}]",
        )

        candidates.append(meta)

    engine = load_model(model_dir)

    thr = (
        engine.threshold
        if threshold is None
        else float(threshold)
    )

    embeddings, infos = engine.embed(
        [query_code] + [
            item["code"]
            for item in candidates
        ]
    )

    query_embedding = embeddings[0:1]
    candidate_embeddings = embeddings[1:]

    cosines = (
        candidate_embeddings @ query_embedding.T
    ).squeeze(1)

    k = max(
        1,
        min(int(top_k), len(candidates)),
    )

    top_cos, top_idx = torch.topk(cosines, k)

    _, probabilities = engine.pair_scores(
        query_embedding.expand(k, -1),
        candidate_embeddings[top_idx],
    )

    results = []

    for rank, (idx, cosine, probability) in enumerate(
        zip(
            top_idx.tolist(),
            top_cos.tolist(),
            probabilities.tolist(),
        ),
        start=1,
    ):

        item = {
            key: value
            for key, value in candidates[idx].items()
            if key != "code"
        }

        item.update({
            "rank": rank,
            "candidate_index": idx,
            "cosine_similarity": _r(cosine),
            "classification_probability": _r(probability),
            "classification": (
                SIMILAR_LABEL
                if probability >= thr
                else NOT_SIMILAR_LABEL
            ),
            "token_count": infos[idx + 1]["token_count"],
            "truncated": infos[idx + 1]["truncated"],
        })

        results.append(item)

    return {
        "results": results,
        "candidates_searched": len(candidates),
        "top_k": k,
        "threshold": thr,
        "ranking_metric": "cosine_similarity",
        "query": infos[0],
        "model_version": engine.model_version,
        "disclaimer": DISCLAIMER,
    }


# =========================================================
# FUNCTION EXTRACTION
# =========================================================

def extract_functions(
    source: str,
    filename: str = "<unknown>",
    include_methods: bool = True,
) -> List[Dict[str, Any]]:

    tree = _parse_quiet(source)

    lines = source.splitlines()

    found = []

    def add(node, prefix: str):

        first = min(
            [node.lineno]
            + [d.lineno for d in node.decorator_list]
        )

        found.append({
            "filename": filename,
            "name": node.name,
            "qualname": prefix + node.name,
            "lineno": first,
            "end_lineno": node.end_lineno,
            "code": "\n".join(
                lines[first - 1:node.end_lineno]
            ),
        })

    for node in tree.body:

        if isinstance(
            node,
            (ast.FunctionDef, ast.AsyncFunctionDef),
        ):
            add(node, "")

        elif isinstance(node, ast.ClassDef) and include_methods:

            for sub in node.body:

                if isinstance(
                    sub,
                    (ast.FunctionDef, ast.AsyncFunctionDef),
                ):
                    add(sub, node.name + ".")

    return found


# =========================================================
# CROSS-FILE SIMILARITY
# =========================================================

def find_cross_file_similarities(
    files: Sequence[Dict[str, str]],
    model_dir=None,
    threshold: Optional[float] = None,
    candidates_per_function: int = 5,
    max_matches: int = 50,
    min_tokens: int = 12,
    max_functions: int = 300,
    include_same_file: bool = False,
    include_methods: bool = True,
    device: Optional[str] = None,
) -> Dict[str, Any]:

    engine = load_model(model_dir, device)

    thr = (
        engine.threshold
        if threshold is None
        else float(threshold)
    )

    functions = []
    skipped = []
    notes = []

    for file_data in files:

        name = str(
            file_data.get("filename") or "unknown.py"
        )

        source = file_data.get("source")

        if not isinstance(source, str) or not source.strip():

            skipped.append({
                "filename": name,
                "reason": "empty source",
            })

            continue

        try:

            functions.extend(
                extract_functions(
                    source,
                    name,
                    include_methods,
                )
            )

        except (SyntaxError, ValueError) as exc:

            skipped.append({
                "filename": name,
                "reason": f"not valid Python: {exc}",
            })

    for function in functions:
        function["prepared"] = engine.prepare(
            function["code"]
        )

    counts = (
        engine.count_tokens([
            fn["prepared"]
            for fn in functions
        ])
        if functions
        else []
    )

    kept = [
        fn
        for fn, count in zip(functions, counts)
        if count >= min_tokens
    ]

    if len(functions) - len(kept):

        notes.append(
            f"{len(functions) - len(kept)} function(s) "
            f"shorter than {min_tokens} tokens were ignored"
        )

    if len(kept) > max_functions:

        notes.append(
            f"only the first {max_functions} of "
            f"{len(kept)} functions were compared"
        )

        kept = kept[:max_functions]

    result = {
        "status": "completed",
        "feature": FEATURE_NAME,
        "model_version": engine.model_version,
        "threshold": thr,
        "files_analyzed": len(files) - len(skipped),
        "functions_analyzed": len(kept),
        "candidate_pairs_scored": 0,
        "matches": [],
        "skipped_files": skipped,
        "notes": notes,
        "disclaimer": DISCLAIMER,
    }

    if len(kept) < 2:
        return result

    embeddings, token_counts, truncated = (
        engine.embed_prepared([
            fn["prepared"]
            for fn in kept
        ])
    )

    similarities = embeddings @ embeddings.T

    n = len(kept)

    similarities.fill_diagonal_(-2.0)

    if not include_same_file:

        names = [
            fn["filename"]
            for fn in kept
        ]

        for i in range(n):
            for j in range(n):

                if names[i] == names[j]:
                    similarities[i, j] = -2.0

    pair_set = set()

    k = min(
        candidates_per_function,
        n - 1,
    )

    top_values, top_indices = torch.topk(
        similarities,
        k,
        dim=1,
    )

    for i in range(n):

        for value, j in zip(
            top_values[i].tolist(),
            top_indices[i].tolist(),
        ):

            if value > -1.5:
                pair_set.add(
                    (min(i, j), max(i, j))
                )

    pair_list = sorted(pair_set)

    result["candidate_pairs_scored"] = len(pair_list)

    if not pair_list:
        return result

    ia = torch.tensor([
        pair[0]
        for pair in pair_list
    ])

    ib = torch.tensor([
        pair[1]
        for pair in pair_list
    ])

    cosine, probabilities = engine.pair_scores(
        embeddings[ia],
        embeddings[ib],
    )

    matches = []

    for (i, j), cosine_value, probability in zip(
        pair_list,
        cosine.tolist(),
        probabilities.tolist(),
    ):

        if probability >= thr:

            a = kept[i]
            b = kept[j]

            matches.append({
                "file_a": a["filename"],
                "function_a": a["name"],
                "qualname_a": a["qualname"],
                "lineno_a": a["lineno"],
                "file_b": b["filename"],
                "function_b": b["name"],
                "qualname_b": b["qualname"],
                "lineno_b": b["lineno"],
                "cosine_similarity": _r(cosine_value),
                "classification_probability": _r(probability),
                "classification": SIMILAR_LABEL,
                "truncated_a": truncated[i],
                "truncated_b": truncated[j],
            })

    matches.sort(
        key=lambda item: (
            -item["classification_probability"],
            -item["cosine_similarity"],
        )
    )

    result["matches"] = matches[:max_matches]

    if len(matches) > max_matches:

        result["notes"].append(
            f"{len(matches)} matches found; "
            f"only the top {max_matches} are returned"
        )

    return result
