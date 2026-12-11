"""
Central configuration for the CodeBERT fine-tuning pipeline.
Edit these values (or override with environment variables of the same
name) rather than hard-coding paths/hyperparameters throughout the code.
"""
import os
from dataclasses import dataclass


@dataclass
class MLConfig:
    # --- Model ---
    base_model_name: str = "microsoft/codebert-base"
    num_labels: int = 2  # 0 = non-vulnerable, 1 = vulnerable
    max_length: int = 512

    # --- Dataset ---
    # Official Microsoft CodeXGLUE Defect Detection task, built from the
    # Devign dataset. Loaded via the Hugging Face `datasets` library.
    # See: https://github.com/microsoft/CodeXGLUE/tree/main/Code-Code/Defect-detection
    dataset_name: str = "code_x_glue_cc_defect_detection"
    dataset_source: str = "https://github.com/microsoft/CodeXGLUE/tree/main/Code-Code/Defect-detection"

    # --- Training hyperparameters ---
    num_train_epochs: int = 5
    per_device_train_batch_size: int = 8
    per_device_eval_batch_size: int = 16
    learning_rate: float = 2e-5
    weight_decay: float = 0.01
    warmup_ratio: float = 0.1
    seed: int = 42

    # --- Paths (relative to ml/) ---
    output_dir: str = os.path.join(os.path.dirname(__file__), "saved_model")
    results_dir: str = os.path.join(os.path.dirname(__file__), "results")
    logs_dir: str = os.path.join(os.path.dirname(__file__), "results", "logs")

    def ensure_dirs(self) -> None:
        os.makedirs(self.output_dir, exist_ok=True)
        os.makedirs(self.results_dir, exist_ok=True)
        os.makedirs(self.logs_dir, exist_ok=True)


CONFIG = MLConfig()
