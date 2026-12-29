from app.services.ml import inference
from app.services.ml.inference import CodeBertModelWrapper, FilePrediction, predict_files


def test_missing_weights_are_unavailable_by_default(monkeypatch):
    monkeypatch.setattr(inference.settings, "ALLOW_ML_DEMO_FALLBACK", False)
    monkeypatch.setattr(inference.settings, "CODEBERT_SPACE_URL", "")
    wrapper = CodeBertModelWrapper()
    assert wrapper.model_source == "unavailable"


def test_explicit_demo_fallback_is_labeled(monkeypatch):
    monkeypatch.setattr(inference.settings, "ALLOW_ML_DEMO_FALLBACK", True)
    monkeypatch.setattr(inference.settings, "CODEBERT_SPACE_URL", "")
    wrapper = CodeBertModelWrapper()
    assert wrapper.model_source == "demo_fallback"
    risky_code = "os.system(user_input)\neval(x)"
    safe_code = "def add(a, b):\n    return a + b"
    assert wrapper.predict(risky_code) > wrapper.predict(safe_code)


def test_trained_prediction_uses_native_label_and_calls_model_once(monkeypatch):
    calls = []
    wrapper = CodeBertModelWrapper()
    wrapper.model_source = "trained"
    wrapper.predict_function = lambda _code: calls.append(True) or {
        "vulnerability_score": 0.71,
        "prediction": "Vulnerable",
        "threshold": 0.67,
    }
    monkeypatch.setattr(inference, "get_model", lambda: wrapper)

    predictions, source = predict_files(
        [{"filename": "service.py", "patch": "+dangerous_call(user_input)"}]
    )

    assert source == "trained"
    assert predictions == [FilePrediction("service.py", 0.71, "vulnerable")]
    assert len(calls) == 1


def test_huggingface_space_prediction_sends_code_and_token(monkeypatch):
    monkeypatch.setattr(inference.settings, "CODEBERT_SPACE_URL", "https://space.example")
    monkeypatch.setattr(inference.settings, "HF_TOKEN", "test-hf-token")
    wrapper = CodeBertModelWrapper()
    captured = {}

    class FakeResponse:
        def raise_for_status(self):
            return None

        @staticmethod
        def json():
            return {
                "prediction": "Vulnerable",
                "vulnerability_score": 0.73,
                "threshold": 0.67,
                "model_version": "test-model",
            }

    def fake_post(url, **kwargs):
        captured.update(url=url, **kwargs)
        return FakeResponse()

    monkeypatch.setattr(inference.httpx, "post", fake_post)
    probability, result = wrapper.predict_with_details("print('ok')")

    assert wrapper.model_source == "huggingface_space"
    assert probability == 0.73
    assert result["prediction"] == "Vulnerable"
    assert captured["url"] == "https://space.example/predict/python"
    assert captured["json"] == {"code": "print('ok')"}
    assert captured["headers"]["Authorization"] == "Bearer test-hf-token"


def test_huggingface_failure_is_not_labeled_as_trained(monkeypatch):
    monkeypatch.setattr(inference.settings, "CODEBERT_SPACE_URL", "https://space.example")
    monkeypatch.setattr(inference.settings, "HF_TOKEN", "")
    monkeypatch.setattr(inference.settings, "ALLOW_ML_DEMO_FALLBACK", False)
    wrapper = CodeBertModelWrapper()

    def fail_post(*_args, **_kwargs):
        raise inference.httpx.ConnectError("offline")

    monkeypatch.setattr(inference.httpx, "post", fail_post)
    probability, result = wrapper.predict_with_details("print('ok')")

    assert probability is None
    assert result is None
    assert wrapper.model_source == "unavailable"


def test_unavailable_model_returns_no_prediction(monkeypatch):
    wrapper = CodeBertModelWrapper()
    wrapper.model_source = "unavailable"
    monkeypatch.setattr(inference, "get_model", lambda: wrapper)

    predictions, source = predict_files(
        [{"filename": "service.py", "patch": "+print('review')"}]
    )
    assert predictions == []
    assert source == "unavailable"


def test_predict_files_skips_files_with_no_added_lines(monkeypatch):
    wrapper = CodeBertModelWrapper()
    wrapper.model_source = "trained"
    wrapper.predict_function = lambda _code: {
        "vulnerability_score": 0.1,
        "prediction": "Non-Vulnerable",
    }
    monkeypatch.setattr(inference, "get_model", lambda: wrapper)
    predictions, _source = predict_files(
        [{"filename": "removed.py", "patch": "-old_line_only"}]
    )
    assert predictions == []
