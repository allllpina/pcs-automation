from datetime import UTC, datetime

from app.services.pipeline_stages import (
    run_ai_analysis_stage,
    run_discovery_stage,
    run_qualification_stage,
    run_website_extraction_stage,
)


class PipelineOrchestrator:
    """Run the lead discovery workflow in its required stage order."""

    def run(self) -> dict:
        started_at = datetime.now(UTC)
        results = {}

        stages = (
            ("discovery", run_discovery_stage),
            ("website_extraction", run_website_extraction_stage),
            ("qualification", run_qualification_stage),
            ("ai_analysis", run_ai_analysis_stage),
        )

        for stage_name, stage_runner in stages:
            stage_started_at = datetime.now(UTC)
            print(f"\n=== {stage_name.replace('_', ' ').title()} ===")
            try:
                stage_result = stage_runner()
                results[stage_name] = {
                    "status": "completed",
                    "statistics": stage_result,
                    "started_at": stage_started_at.isoformat(),
                    "completed_at": datetime.now(UTC).isoformat(),
                }
            except Exception as exc:
                error_message = f"{type(exc).__name__}: {exc}"
                print(f"[stage failed] {stage_name}: {error_message}")
                results[stage_name] = {
                    "status": "failed",
                    "statistics": {},
                    "error": error_message,
                    "started_at": stage_started_at.isoformat(),
                    "completed_at": datetime.now(UTC).isoformat(),
                }

        completed_at = datetime.now(UTC)
        has_failed_stages = any(
            stage["status"] == "failed" for stage in results.values()
        )
        return {
            "status": "partial_failure" if has_failed_stages else "completed",
            "started_at": started_at.isoformat(),
            "completed_at": completed_at.isoformat(),
            "duration_seconds": (completed_at - started_at).total_seconds(),
            "stages": results,
        }


def run_pipeline() -> dict:
    return PipelineOrchestrator().run()
