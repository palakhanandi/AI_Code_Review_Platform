# Run with:  uvicorn app_example:app --host 0.0.0.0 --port 8000
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from inference import load_model, predict_python_vulnerability

app = FastAPI(title="Review Forge AI - Python CodeBERT vulnerability screening")


class CodeRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=200000)


@app.on_event("startup")
def _warm_up():
    load_model()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/predict/python")
def predict(request: CodeRequest):
    try:
        result = predict_python_vulnerability(request.code)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    result["interpretation"] = (
        "Model-estimated likelihood that this Python code resembles vulnerable code in the training data. "
        "This is not a confirmed security vulnerability."
    )
    if not result["python_syntax_valid"]:
        result["warning"] = "Input does not parse as Python; the model was trained on syntactically valid Python only."
    return result
