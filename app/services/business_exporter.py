import csv
import io
import json
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import (
    AIAnalysisResult,
    BusinessRecord,
    QualificationResult,
    WebsiteScan,
)


EXPORT_COLUMNS = (
    "business_id",
    "name",
    "category",
    "city",
    "address",
    "postcode",
    "website",
    "email",
    "phone",
    "latitude",
    "longitude",
    "qualification_status",
    "qualification_score",
    "qualification_reasons",
    "qualification_evidence",
    "website_scan_status",
    "website_scan_http_status",
    "website_scan_error",
    "website_scan_started_at",
    "website_scan_completed_at",
    "ai_analysis_status",
    "ai_provider",
    "ai_model",
    "ai_business_fit",
    "ai_fit_explanation",
    "ai_booking_status",
    "ai_summary",
    "ai_confidence",
    "ai_digital_gaps",
    "ai_uncertainty_reasons",
    "ai_evidence",
    "ai_error",
    "ai_analyzed_at",
)


def _json_cell(value) -> str:
    if value is None:
        return ""
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), default=str)


def _timestamp(value: datetime | None) -> str:
    return value.isoformat() if value is not None else ""


def _safe_csv_value(value):
    """Prevent spreadsheet formula execution for untrusted text fields."""
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def export_businesses_csv(session: Session) -> str:
    """Export one row per business, including records without analysis."""
    latest_qualification = (
        select(
            QualificationResult.business_id.label("business_id"),
            QualificationResult.status.label("status"),
            QualificationResult.score.label("score"),
            QualificationResult.reasons.label("reasons"),
            QualificationResult.evidence.label("evidence"),
            QualificationResult.analyzed_at.label("analyzed_at"),
            func.row_number()
            .over(
                partition_by=QualificationResult.business_id,
                order_by=QualificationResult.analyzed_at.desc(),
            )
            .label("row_number"),
        )
        .subquery()
    )

    latest_scan = (
        select(
            WebsiteScan.business_id.label("business_id"),
            WebsiteScan.status.label("status"),
            WebsiteScan.http_status.label("http_status"),
            WebsiteScan.error_message.label("error_message"),
            WebsiteScan.started_at.label("started_at"),
            WebsiteScan.completed_at.label("completed_at"),
            func.row_number()
            .over(
                partition_by=WebsiteScan.business_id,
                order_by=WebsiteScan.started_at.desc(),
            )
            .label("row_number"),
        )
        .subquery()
    )

    latest_ai = (
        select(
            AIAnalysisResult.business_id.label("business_id"),
            AIAnalysisResult.provider.label("provider"),
            AIAnalysisResult.model.label("model"),
            AIAnalysisResult.status.label("status"),
            AIAnalysisResult.analysis.label("analysis"),
            AIAnalysisResult.error_message.label("error_message"),
            AIAnalysisResult.analyzed_at.label("analyzed_at"),
            func.row_number()
            .over(
                partition_by=AIAnalysisResult.business_id,
                order_by=AIAnalysisResult.analyzed_at.desc(),
            )
            .label("row_number"),
        )
        .subquery()
    )

    statement = (
        select(
            BusinessRecord,
            latest_qualification.c.status.label("qualification_status"),
            latest_qualification.c.score.label("qualification_score"),
            latest_qualification.c.reasons.label("qualification_reasons"),
            latest_qualification.c.evidence.label("qualification_evidence"),
            latest_scan.c.status.label("website_scan_status"),
            latest_scan.c.http_status.label("website_scan_http_status"),
            latest_scan.c.error_message.label("website_scan_error"),
            latest_scan.c.started_at.label("website_scan_started_at"),
            latest_scan.c.completed_at.label("website_scan_completed_at"),
            latest_ai.c.status.label("ai_analysis_status"),
            latest_ai.c.provider.label("ai_provider"),
            latest_ai.c.model.label("ai_model"),
            latest_ai.c.analysis.label("ai_analysis"),
            latest_ai.c.error_message.label("ai_error"),
            latest_ai.c.analyzed_at.label("ai_analyzed_at"),
        )
        .outerjoin(
            latest_qualification,
            (BusinessRecord.id == latest_qualification.c.business_id)
            & (latest_qualification.c.row_number == 1),
        )
        .outerjoin(
            latest_scan,
            (BusinessRecord.id == latest_scan.c.business_id)
            & (latest_scan.c.row_number == 1),
        )
        .outerjoin(
            latest_ai,
            (BusinessRecord.id == latest_ai.c.business_id)
            & (latest_ai.c.row_number == 1),
        )
        .order_by(BusinessRecord.name)
    )

    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=EXPORT_COLUMNS, extrasaction="ignore")
    writer.writeheader()

    for result in session.execute(statement):
        mapping = result._mapping
        business = result[0]
        analysis = mapping["ai_analysis"] or {}
        row = {
            "business_id": str(business.id),
            "name": business.name,
            "category": business.category,
            "city": business.city,
            "address": business.address,
            "postcode": business.postcode,
            "website": business.website,
            "email": business.email,
            "phone": business.phone,
            "latitude": business.latitude,
            "longitude": business.longitude,
            "qualification_status": mapping["qualification_status"] or "",
            "qualification_score": mapping["qualification_score"] if mapping["qualification_score"] is not None else "",
            "qualification_reasons": _json_cell(mapping["qualification_reasons"]),
            "qualification_evidence": _json_cell(mapping["qualification_evidence"]),
            "website_scan_status": mapping["website_scan_status"] or "",
            "website_scan_http_status": mapping["website_scan_http_status"] if mapping["website_scan_http_status"] is not None else "",
            "website_scan_error": mapping["website_scan_error"] or "",
            "website_scan_started_at": _timestamp(mapping["website_scan_started_at"]),
            "website_scan_completed_at": _timestamp(mapping["website_scan_completed_at"]),
            "ai_analysis_status": mapping["ai_analysis_status"] or "",
            "ai_provider": mapping["ai_provider"] or "",
            "ai_model": mapping["ai_model"] or "",
            "ai_business_fit": analysis.get("business_fit", ""),
            "ai_fit_explanation": analysis.get("fit_explanation", ""),
            "ai_booking_status": analysis.get("booking_status", ""),
            "ai_summary": analysis.get("summary", ""),
            "ai_confidence": analysis.get("confidence", ""),
            "ai_digital_gaps": _json_cell(analysis.get("digital_gaps")),
            "ai_uncertainty_reasons": _json_cell(analysis.get("uncertainty_reasons")),
            "ai_evidence": _json_cell(analysis.get("evidence")),
            "ai_error": mapping["ai_error"] or "",
            "ai_analyzed_at": _timestamp(mapping["ai_analyzed_at"]),
        }
        writer.writerow({key: _safe_csv_value(value) for key, value in row.items()})

    # UTF-8 BOM improves compatibility with spreadsheet applications.
    return "\ufeff" + output.getvalue()
