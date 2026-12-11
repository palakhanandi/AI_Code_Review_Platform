# PROJECT_REPORT.md

**AI Code Review and Bug Prediction Platform**
Final-Year B.E. Project — Electronics & Telecommunication Engineering

> This document is written to support the synopsis, viva, and any
> research-paper writeup for this project. Per the project's own
> academic-integrity requirements, it does **not** invent experimental
> results. Wherever a real number depends on actually running the
> training pipeline (`ml/train.py`, `ml/evaluate.py`), it is marked
> `[RESULT TO BE FILLED AFTER TRAINING]`.

## 1. Problem Statement

Manual code review is time-consuming, inconsistent, and often misses
subtle security vulnerabilities or logic defects, especially under
deadline pressure. Static analysis tools catch syntactic patterns but
lack contextual understanding of intent; general-purpose AI assistants
can reason about context but have no benchmarked, quantitative signal
for defect-proneness. There is a gap for a system that combines a
**trained, benchmarked bug-prediction model** with **contextual AI
reasoning**, applied directly to real-world GitHub pull requests.

## 2. Objectives

1. Fine-tune CodeBERT on a recognized benchmark (CodeXGLUE Defect
   Detection / Devign) for binary vulnerability/defect classification.
2. Integrate a large language model (Gemini) for contextual, explainable
   code review covering bugs, security, performance, and maintainability.
3. Integrate directly with GitHub so the system operates on real pull
   requests rather than synthetic examples.
4. Aggregate both signals into a single, provenance-labelled review
   report, and present it through a professional web dashboard.
5. Document the system to a standard suitable for academic evaluation
   and reproducibility.

## 3. Existing System

- **Manual code review**: relies entirely on reviewer availability and
  expertise; does not scale, and quality varies significantly.
- **Traditional static analysis tools** (e.g. linters, SonarQube-style
  rule engines): fast and deterministic, but rule-based — they miss
  context-dependent bugs and generate false positives on unfamiliar
  patterns.
- **Chatbot-style AI code review tools**: use an LLM alone; useful for
  natural-language explanations but lack a dedicated, benchmarked
  classifier component and cannot report a calibrated vulnerability
  probability grounded in a labelled dataset.

## 4. Proposed System

A hybrid pipeline that runs **both** a fine-tuned CodeBERT classifier and
Gemini's contextual analysis on every reviewed pull request, aggregates
their outputs while preserving which component produced each finding,
and presents the result through a GitHub-integrated web dashboard with
history and PDF export. See `ARCHITECTURE.md` for the full system
diagram and component breakdown.

## 5. System Architecture

See `ARCHITECTURE.md` §1–3 for the pipeline diagram and data flow, and
§5 for the deployment topology (React frontend, FastAPI backend,
PostgreSQL, external GitHub/Gemini APIs).

## 6. Methodology

1. **Data acquisition**: load the official CodeXGLUE Defect Detection
   splits (train/validation/test), built from the Devign dataset, via
   the Hugging Face `datasets` library — no custom or synthetic data.
2. **Preprocessing**: light, format-preserving cleanup (line-ending
   normalization, whitespace trimming) followed by CodeBERT
   tokenization with truncation/padding to a fixed max sequence length.
3. **Model fine-tuning**: `microsoft/codebert-base` with a binary
   sequence-classification head, fine-tuned with the Hugging Face
   `Trainer` API (`ml/train.py`), evaluated each epoch on the validation
   split, keeping the best-F1 checkpoint.
4. **Evaluation**: `ml/evaluate.py` computes accuracy, precision,
   recall, F1, a full classification report, and a confusion matrix on
   the held-out test split — the same held-out split defined by
   CodeXGLUE, never seen during training.
5. **Inference integration**: the fine-tuned model is loaded by the
   backend (`backend/app/services/ml/inference.py`) and applied to the
   *added* lines of real GitHub PR diffs — a distinct, real-world input
   distribution from the training data, used only for scoring, not for
   further training.
6. **Contextual review**: Gemini is prompted with the PR's title,
   description, and diffs, and constrained to return strict JSON,
   validated server-side before use.
7. **Aggregation**: a rule-based aggregator merges both signals by file,
   preserving provenance and computing severity ordering.

## 7. Dataset

- **Name**: CodeXGLUE Defect Detection (Code-Code track), built from the
  **Devign** dataset.
- **Source**: https://github.com/microsoft/CodeXGLUE/tree/main/Code-Code/Defect-detection
- **Task**: binary classification — given a function's source code,
  predict whether it is vulnerable/defective (`1`) or not (`0`).
- **Splits used**: the official train/validation/test splits as
  distributed by CodeXGLUE — no re-splitting or custom sampling.
- **Distinction from application input**: this dataset is used **only**
  for offline model training/evaluation. Real-world application input
  (GitHub PR diffs) is a separate, unlabelled data stream scored at
  inference time; it is never mixed into training data.

## 8. Model Training

See `ml/TRAINING_GUIDE.md` for the exact, reproducible Colab procedure
and `ml/config.py` for the exact hyperparameters used
(`base_model_name=microsoft/codebert-base`, `num_train_epochs=5`,
`learning_rate=2e-5`, `per_device_train_batch_size=8`, `max_length=512`
by default — adjust as needed and record any changes here).

## 9. Hybrid Model

The "hybrid" aspect is at the **decision-aggregation level**, not
architectural fusion inside a single network: CodeBERT and Gemini are
independent models queried in parallel, and `aggregator.py`
combines their outputs post-hoc. This design was chosen over end-to-end
joint training because (a) Gemini is a hosted, black-box API not
available for gradient-based fine-tuning, and (b) keeping the two
signals separable makes provenance labelling (which the project
explicitly requires) straightforward and auditable.

## 10. Algorithms

- **CodeBERT**: a RoBERTa-based transformer pre-trained on
  code+natural-language pairs (Feng et al., 2020), fine-tuned here with
  a linear classification head over the `[CLS]` token representation
  for binary sequence classification (standard Hugging Face
  `AutoModelForSequenceClassification` pattern).
- **Gemini**: a hosted large language model queried via prompted,
  structured-output generation (`response_mime_type: application/json`),
  not fine-tuned as part of this project.
- **Aggregation**: a deterministic, rule-based algorithm (not learned) —
  see `aggregator.py` for the exact severity-scoring and
  provenance-tagging logic.

## 11. Mathematical Model

For a candidate file `f` with added-code text `x_f`, CodeBERT outputs
logits `z = W \cdot h_{[CLS]}(x_f) + b`, where `h_{[CLS]}` is the
transformer's pooled `[CLS]` representation. The vulnerability
probability is:

```
P(vulnerable | x_f) = softmax(z)_1 = exp(z_1) / (exp(z_0) + exp(z_1))
```

The file is classified vulnerable if `P(vulnerable | x_f) >= 0.5`. This
threshold is a design choice (`VULNERABLE_THRESHOLD` in
`aggregator.py`/`inference.py`) and can be tuned against the validation
set's precision-recall tradeoff if a different operating point is
desired (e.g. optimizing recall for a security-sensitive use case).

## 12. Evaluation Metrics

Standard binary classification metrics, computed on the CodeXGLUE test
split by `ml/evaluate.py`:

- Accuracy = (TP + TN) / (TP + TN + FP + FN)
- Precision = TP / (TP + FP)
- Recall = TP / (TP + FN)
- F1 = 2 · Precision · Recall / (Precision + Recall)
- Confusion Matrix (2×2: predicted vs. actual)

## 13. Results

`[RESULT TO BE FILLED AFTER TRAINING]`

Run `ml/train.py` then `ml/evaluate.py` (see `ml/TRAINING_GUIDE.md`) and
paste the contents of `ml/results/test_metrics.json` and
`ml/results/classification_report.txt` here, along with the generated
`confusion_matrix.png`, `training_loss_curve.png`, and
`validation_loss_curve.png`.

## 14. Limitations

- CodeBERT's fine-tuned signal is only as good as the Devign dataset's
  label quality and scope (C/C++ function-level defects); its precision
  on other languages or on whole-file/whole-PR context (versus isolated
  functions) has not been separately benchmarked in this project.
- The backend runs a heuristic fallback when no trained weights are
  present — this is a development convenience, not a substitute for the
  trained model's results, and must never be reported as the model's
  accuracy.
- Gemini's output, while schema-validated, is still a generative model's
  best-effort judgment — it can occasionally miss issues or produce a
  plausible-sounding but incorrect suggestion; it should support, not
  replace, human review.
- The review pipeline currently processes a bounded number of
  files/diff characters per PR (see `MAX_FILES_PER_REVIEW`,
  `MAX_TOTAL_DIFF_CHARS`) — very large PRs are only partially analyzed.
- No fine-tuning or feedback loop currently improves Gemini's prompting
  based on aggregate outcomes; this is left as future work.

## 15. Future Scope

- Fine-tune CodeBERT (or a newer code-specific encoder) on additional
  labelled vulnerability datasets to broaden language/coverage.
- Add a background job queue for large PRs instead of synchronous
  processing.
- Add reviewer feedback (thumbs up/down per issue) to build a dataset
  for prompt/aggregation improvement.
- Support GitLab/Bitbucket in addition to GitHub.
- Add inline PR comments posted back to GitHub via the Checks API.

## 16. Research Contribution

This project demonstrates a reproducible template for combining a
benchmarked, fine-tuned code-understanding model with a general-purpose
LLM in a provenance-transparent way — i.e., a system that never
conflates "a rule-based heuristic said so", "the trained classifier said
so", and "the LLM said so". This separation-of-concerns pattern
(independent scoring + explicit aggregation with source tagging) is
broadly applicable beyond code review to other domains combining a
narrow classifier with a general reasoning model.
