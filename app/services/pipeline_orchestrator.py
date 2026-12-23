import logging
from datetime import UTC, datetime
from uuid import uuid4

from app.core.logging_config import configure_logging
from app.services.pipeline_stages import (
    run_ai_analysis_stage,
    run_discovery_stage,
    run_qualification_stage,
    run_website_extraction_stage,
)

logger = logging.getLogger(__name__)


class PipelineOrchestrator:
    """Run the lead discovery workflow in its required stage order."""

    def run(self) -> dict:
        execution_id = str(uuid4())
        started_at = datetime.now(UTC)
        results = {}

        logger.info(
            "Pipeline execution started",
            extra={"event": "pipeline_started", "execution_id": execution_id},
        )

        stages = (
            ("discovery", run_discovery_stage),
            ("website_extraction", run_website_extraction_stage),
            ("qualification", run_qualification_stage),
            ("ai_analysis", run_ai_analysis_stage),
        )

        for stage_name, stage_runner in stages:
            stage_started_at = datetime.now(UTC)
            logger.info(
                "Pipeline stage started",
                extra={
                    "event": "stage_started",
                    "execution_id": execution_id,
                    "stage": stage_name,
                },
            )
            try:
                stage_result = stage_runner()
                stage_completed_at = datetime.now(UTC)
                stage_duration = (stage_completed_at - stage_started_at).total_seconds()
                has_item_failures = int(stage_result.get("failed", 0)) > 0
                stage_status = "completed_with_errors" if has_item_failures else "completed"
                results[stage_name] = {
                    "status": stage_status,
                    "statistics": stage_result,
                    "started_at": stage_started_at.isoformat(),
                    "completed_at": stage_completed_at.isoformat(),
                    "duration_seconds": stage_duration,
                }
                logger.log(
                    logging.WARNING if has_item_failures else logging.INFO,
                    "Pipeline stage completed",
                    extra={
                        "event": "stage_completed",
                        "execution_id": execution_id,
                        "stage": stage_name,
                        "status": stage_status,
                        "duration_seconds": stage_duration,
                        "statistics": stage_result,
                    },
                )
            except Exception as exc:
                stage_completed_at = datetime.now(UTC)
                stage_duration = (stage_completed_at - stage_started_at).total_seconds()
                error_message = f"{type(exc).__name__}: {exc}"
                results[stage_name] = {
                    "status": "failed",
                    "statistics": {},
                    "error": error_message,
                    "started_at": stage_started_at.isoformat(),
                    "completed_at": stage_completed_at.isoformat(),
                    "duration_seconds": stage_duration,
                }
                logger.exception(
                    "Pipeline stage failed",
                    extra={
                        "event": "stage_failed",
                        "execution_id": execution_id,
                        "stage": stage_name,
                        "status": "failed",
                        "duration_seconds": stage_duration,
                        "error": error_message,
                    },
                )

        completed_at = datetime.now(UTC)
        has_failures = any(
            stage["status"] != "completed" for stage in results.values()
        )
        result = {
            "execution_id": execution_id,
            "status": "partial_failure" if has_failures else "completed",
            "started_at": started_at.isoformat(),
            "completed_at": completed_at.isoformat(),
            "duration_seconds": (completed_at - started_at).total_seconds(),
            "stages": results,
        }
        logger.log(
            logging.WARNING if has_failures else logging.INFO,
            "Pipeline execution finished",
            extra={
                "event": "pipeline_finished",
                "execution_id": execution_id,
                "status": result["status"],
                "duration_seconds": result["duration_seconds"],
            },
        )
        return result


def run_pipeline() -> dict:
    configure_logging()
    return PipelineOrchestrator().run()
