from types import SimpleNamespace

from app.services import pipeline_stages as module


class FakeSession:
    def __init__(self, rows, existing_result=None):
        self.rows = rows
        self.existing_result = existing_result
        self.commits = 0

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def execute(self, _statement):
        return SimpleNamespace(all=lambda: self.rows)

    def scalar(self, _statement):
        return self.existing_result

    def commit(self):
        self.commits += 1


def test_existing_completed_analysis_is_skipped(monkeypatch, business, successful_scan):
    session = FakeSession([(business, successful_scan)], existing_result="existing-id")
    monkeypatch.setattr(module, "SessionLocal", lambda: session)
    monkeypatch.setattr(module, "get_ai_settings", lambda: SimpleNamespace(groq_model="test-model"))

    def unexpected_analysis(**_kwargs):
        raise AssertionError("Existing completed analysis must be skipped")

    monkeypatch.setattr(module, "analyze_business", unexpected_analysis)

    result = module.run_ai_analysis_stage()

    assert result["skipped"] == 1
    assert result.get("completed", 0) == 0
    assert session.commits == 0


def test_ai_exception_is_recorded_and_counted(monkeypatch, business, successful_scan):
    session = FakeSession([(business, successful_scan)])
    monkeypatch.setattr(module, "SessionLocal", lambda: session)
    monkeypatch.setattr(module, "get_ai_settings", lambda: SimpleNamespace(groq_model="test-model"))
    monkeypatch.setattr(module, "qualify_business", lambda *_args: {"status": "potential"})
    monkeypatch.setattr(module, "analyze_business", lambda **_kwargs: (_ for _ in ()).throw(RuntimeError("provider down")))
    monkeypatch.setattr(module, "validate_evidence_references", lambda **_kwargs: None)

    saved = []
    monkeypatch.setattr(module, "save_ai_analysis_failure", lambda **kwargs: saved.append(kwargs))
    monkeypatch.setattr(module.time, "sleep", lambda _seconds: None)

    result = module.run_ai_analysis_stage()

    assert result["failed"] == 1
    assert len(saved) == 1
    assert "provider down" in saved[0]["error_message"]
    assert session.commits == 1
