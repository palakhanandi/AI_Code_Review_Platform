# CodeBERT Training Guide (Google Colab)

This guide walks through fine-tuning `microsoft/codebert-base` for binary
vulnerability/defect prediction on the official **CodeXGLUE Defect
Detection** task (built from the **Devign** dataset), and wiring the
resulting model into the backend.

No dataset samples or performance numbers are invented anywhere in this
project — you will generate real metrics by actually running this
pipeline.

---

## 1. Open Google Colab

Go to https://colab.research.google.com and create a new notebook.

## 2. Enable GPU

`Runtime` → `Change runtime type` → set **Hardware accelerator** to
**GPU** (a T4 is sufficient) → `Save`.

## 3. Clone / upload the project

Option A — clone from your own Git remote (recommended once you've pushed
this project to GitHub):

```bash
!git clone https://github.com/<your-username>/ai-code-review-platform.git
%cd ai-code-review-platform/ml
```

Option B — upload the `ml/` folder directly using Colab's file upload
panel (left sidebar → Files → upload), then `%cd ml`.

## 4. Install dependencies

```bash
!pip install -r requirements.txt
```

This installs `torch`, `transformers`, `datasets`, `scikit-learn`,
`pandas`, `matplotlib`, `seaborn`, `tqdm`, and `accelerate` — all pinned
to the versions in `ml/requirements.txt`.

## 5. Download the CodeXGLUE / Devign dataset

This happens automatically the first time you run training or
evaluation — `ml/preprocessing/data_loader.py` calls:

```python
from datasets import load_dataset
load_dataset("code_x_glue_cc_defect_detection")
```

which downloads the official train/validation/test splits from Hugging
Face's mirror of the CodeXGLUE benchmark. You do not need to manually
download or preprocess any files. (This step requires internet access,
which Colab provides — it will fail in an offline environment, by
design, rather than silently substituting fake data.)

## 6. Train CodeBERT

From the `ml/` directory:

```bash
!python train.py
```

This will:
- load and tokenize the dataset with the CodeBERT tokenizer
- fine-tune `microsoft/codebert-base` with a binary classification head
  for `num_train_epochs` (default 5 — edit `ml/config.py` to change
  hyperparameters)
- evaluate on the validation split after every epoch and keep the
  best-F1 checkpoint
- save the fine-tuned weights + tokenizer to `ml/saved_model/`
- save the full training/validation loss history to
  `ml/results/training_history.json`

Training on a T4 GPU typically takes on the order of a few hours,
depending on dataset size and epoch count — reduce
`num_train_epochs` or `per_device_train_batch_size` in `ml/config.py`
if you need a faster run for demo purposes, and say so explicitly in
your report if you do (see the note on academic accuracy below).

## 7. Evaluate the model

```bash
!python evaluate.py
```

This loads the fine-tuned model from `ml/saved_model/`, runs it on the
official **test** split, and writes real, non-fabricated results to
`ml/results/`:

- `test_metrics.json` — accuracy, precision, recall, F1
- `classification_report.txt` — per-class precision/recall/F1
- `confusion_matrix.png`
- `training_loss_curve.png`
- `validation_loss_curve.png`

If you have not run `train.py` first, `evaluate.py` will refuse to run
and print an error, rather than generating placeholder charts.

## 8. Save the trained model

The fine-tuned model lives in `ml/saved_model/` and contains:

```
saved_model/
    config.json
    model.safetensors        (or pytorch_model.bin)
    tokenizer_config.json
    vocab.json / merges.txt
    special_tokens_map.json
```

## 9. Download the trained model

In Colab, zip and download the folder:

```bash
!zip -r codebert_saved_model.zip saved_model/
```

Then download `codebert_saved_model.zip` via the Colab file browser
(right-click → Download), or copy it to Google Drive with:

```python
from google.colab import drive
drive.mount('/content/drive')
!cp codebert_saved_model.zip /content/drive/MyDrive/
```

## 10. Put the model into the backend

Unzip it so the contents land directly at:

```
ai-code-review-platform/ml/saved_model/
    config.json
    model.safetensors
    ...
```

The backend reads this exact path via `CODEBERT_MODEL_PATH` in
`backend/.env` (defaults to `../ml/saved_model`, i.e. this folder,
relative to `backend/`). On the next backend restart,
`backend/app/services/ml/inference.py` will detect the weights and
automatically switch `model_source` from `"demo_fallback"` to
`"trained"` for every prediction — no code changes needed.

---

## Academic accuracy notes

- The dataset used for training/evaluation (CodeXGLUE Defect
  Detection / Devign) is **separate** from real-world pull requests
  submitted through the web application. The model is trained once,
  offline, on the benchmark dataset; at inference time it scores new,
  unseen code from GitHub PRs.
- All metrics in `ml/results/` are produced by actually running this
  code — do not copy numbers from published papers into your report.
  If you have not yet trained the model, report metrics as
  `[RESULT TO BE FILLED AFTER TRAINING]` rather than guessing.
- CodeBERT here is used specifically for the trained
  vulnerability/defect classification task — not as a general-purpose
  code reviewer. Contextual, natural-language code review is Gemini's
  job (see `backend/app/services/gemini/review_service.py`).
