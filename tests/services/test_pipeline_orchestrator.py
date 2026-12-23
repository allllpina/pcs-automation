from app.services import pipeline_orchestrator as module


def test_pipeline_runs_stages_in_order(monkeypatch):
    calls = []

    def stage(name, result):
        def run():
            calls.append(name)
            return result
        return run

    monkeypatch.setattr(module, "run_discovery_stage", stage("discovery", {"businesses_inserted": 2}))
    monkeypatch.setattr(module, "run_website_extraction_stage", stage("website_extraction", {"completed": 2}))
    monkeypatch.setattr(module, "run_qualification_stage", stage("qualification", {"potential": 2}))
    monkeypatch.setattr(module, "run_ai_analysis_stage", stage("ai_analysis", {"completed": 2}))

    result = module.PipelineOrchestrator().run()

    assert calls == ["discovery", "website_extraction", "qualification", "ai_analysis"]
    assert result["status"] == "completed"
    assert list(result["stages"]) == calls
    assert all(stage["status"] == "completed" for stage in result["stages"].values())
    assert result["execution_id"]


def test_pipeline_marks_item_failures_as_partial_failure(monkeypatch):
    monkeypatch.setattr(module, "run_discovery_stage", lambda: {})
    monkeypatch.setattr(module, "run_website_extraction_stage", lambda: {"completed": 3, "failed": 1})
    monkeypatch.setattr(module, "run_qualification_stage", lambda: {})
    monkeypatch.setattr(module, "run_ai_analysis_stage", lambda: {"skipped": 3})

    result = module.PipelineOrchestrator().run()

    assert result["status"] == "partial_failure"
    assert result["stages"]["website_extraction"]["status"] == "completed_with_errors"


def test_pipeline_continues_after_stage_exception(monkeypatch):
    calls = []

    def discovery():
        calls.append("discovery")
        raise RuntimeError("Overpass unavailable")

    def later(name):
        def run():
            calls.append(name)
            return {}
        return run

    monkeypatch.setattr(module, "run_discovery_stage", discovery)
    monkeypatch.setattr(module, "run_website_extraction_stage", later("website_extraction"))
    monkeypatch.setattr(module, "run_qualification_stage", later("qualification"))
    monkeypatch.setattr(module, "run_ai_analysis_stage", later("ai_analysis"))

    result = module.PipelineOrchestrator().run()

    assert calls == ["discovery", "website_extraction", "qualification", "ai_analysis"]
    assert result["status"] == "partial_failure"
    assert result["stages"]["discovery"]["status"] == "failed"
    assert "Overpass unavailable" in result["stages"]["discovery"]["error"]
    assert result["stages"]["ai_analysis"]["status"] == "completed"
