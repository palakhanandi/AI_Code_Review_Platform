# Review Forge AI - Python CodeBERT vulnerability model package

Contents: `model/` (weights, config, tokenizer), `label_map.json`, `inference_config.json`, `threshold.json`, `training_config.json`, `data_report.json`, `metrics.json`, `inference.py`, `app_example.py`, `requirements.txt`.

## Use
```python
from inference import predict_python_vulnerability
print(predict_python_vulnerability('import os\n\ndef run(cmd):\n    os.system(cmd)\n'))
```

## FastAPI
`pip install -r requirements.txt` then `uvicorn app_example:app --port 8000` and POST JSON `{"code": "..."}` to `/predict/python`.

## Important
- This model classifies **Python** code only (separate from the C/C++ model).
- The score is a statistical signal, NOT a confirmed security vulnerability.
- Preprocessing, `max_length` and the threshold are fixed to match training (see `inference_config.json`).
- See `metrics.json` and `data_report.json` for honest results and data caveats.
