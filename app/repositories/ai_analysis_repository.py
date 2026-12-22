from uuid import UUID

from sqlalchemy.orm import Session

from app.db.models import AIAnalysisResult
from app.models.ai_analysis import AIAnalysis


def save_ai_analysis(
    session: Session,
    business_id: UUID,
    website_scan_id: UUID,
    provider: str,
    model: str,
    analysis: AIAnalysis,
) -> AIAnalysisResult:
    result = AIAnalysisResult(
        business_id=business_id,
        website_scan_id=website_scan_id,
        provider=provider,
        model=model,
        status="completed",
        analysis=analysis.model_dump(mode="json"),
    )

    session.add(result)
    session.flush()

    return result


def save_ai_analysis_failure(
    session: Session,
    business_id: UUID,
    website_scan_id: UUID,
    provider: str,
    model: str,
    error_message: str,
) -> AIAnalysisResult:
    result = AIAnalysisResult(
        business_id=business_id,
        website_scan_id=website_scan_id,
        provider=provider,
        model=model,
        status="failed",
        error_message=error_message,
    )

    session.add(result)
    session.flush()

    return result
