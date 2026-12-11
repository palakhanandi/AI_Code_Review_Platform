from app.services.ml.inference import CodeBertModelWrapper, predict_files, get_model


def test_wrapper_falls_back_to_demo_when_no_weights(tmp_path):
    wrapper = CodeBertModelWrapper()
    # No trained weights exist in this test environment, so it must be
    # honestly labelled as a demo fallback rather than pretending to be
    # the trained model.
    assert wrapper.model_source == "demo_fallback"
    assert wrapper.model is None


def test_heuristic_flags_risky_pattern():
    wrapper = CodeBertModelWrapper()
    risky_code = "os.system(user_input)\neval(x)"
    safe_code = "def add(a, b):\n    return a + b"
    assert wrapper.predict(risky_code) > wrapper.predict(safe_code)


def test_predict_files_returns_model_source():
    get_model.cache_clear()
    files = [
        {"filename": "a.py", "patch": "+os.system(cmd)\n+print('hi')"},
        {"filename": "b.py", "patch": "+def add(a, b):\n+    return a + b"},
    ]
    predictions, source = predict_files(files)
    assert source in ("trained", "demo_fallback")
    assert len(predictions) == 2
    filenames = {p.filename for p in predictions}
    assert filenames == {"a.py", "b.py"}


def test_predict_files_skips_files_with_no_added_lines():
    get_model.cache_clear()
    files = [{"filename": "removed.py", "patch": "-old_line_only"}]
    predictions, _source = predict_files(files)
    assert predictions == []
