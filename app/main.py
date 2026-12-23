from datetime import UTC, datetime

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy import and_, func, select, text
from sqlalchemy.exc import SQLAlchemyError

from app.core.logging_config import configure_logging
from app.db.models import AIAnalysisResult, BusinessRecord, QualificationResult
from app.db.session import SessionLocal, engine
from app.services.business_exporter import export_businesses_csv

configure_logging()

app = FastAPI(
    title="Autonomous Lead Discovery",
    description="API for inspecting discovered businesses and their qualification results.",
    version="0.1.0",
)


@app.get("/businesses/export.csv", tags=["businesses"])
def export_businesses() -> Response:
    """Download all discovered businesses and their latest analysis as CSV."""
    with SessionLocal() as session:
        csv_content = export_businesses_csv(session)

    filename = f"lead-discovery-{datetime.now(UTC):%Y%m%d-%H%M%S}.csv"
    return Response(
        content=csv_content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/health", tags=["system"])
def health_check() -> dict[str, str]:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database is unavailable") from exc

    return {"status": "ok", "database": "connected"}


@app.get("/businesses", tags=["businesses"])
def list_businesses(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> dict:
    latest_qualification = select(
        QualificationResult.business_id.label("business_id"),
        QualificationResult.status.label("status"),
        QualificationResult.score.label("score"),
        QualificationResult.reasons.label("reasons"),
        func.row_number()
        .over(
            partition_by=QualificationResult.business_id,
            order_by=QualificationResult.analyzed_at.desc(),
        )
        .label("row_number"),
    ).subquery()

    latest_ai_analysis = select(
        AIAnalysisResult.business_id.label("business_id"),
        AIAnalysisResult.status.label("status"),
        AIAnalysisResult.provider.label("provider"),
        AIAnalysisResult.model.label("model"),
        AIAnalysisResult.analysis.label("analysis"),
        AIAnalysisResult.error_message.label("error_message"),
        func.row_number()
        .over(
            partition_by=AIAnalysisResult.business_id,
            order_by=AIAnalysisResult.analyzed_at.desc(),
        )
        .label("row_number"),
    ).subquery()

    statement = (
        select(
            BusinessRecord,
            latest_qualification.c.status,
            latest_qualification.c.score,
            latest_qualification.c.reasons,
            latest_ai_analysis.c.status,
            latest_ai_analysis.c.provider,
            latest_ai_analysis.c.model,
            latest_ai_analysis.c.analysis,
            latest_ai_analysis.c.error_message,
        )
        .outerjoin(
            latest_qualification,
            and_(
                BusinessRecord.id == latest_qualification.c.business_id,
                latest_qualification.c.row_number == 1,
            ),
        )
        .outerjoin(
            latest_ai_analysis,
            and_(
                BusinessRecord.id == latest_ai_analysis.c.business_id,
                latest_ai_analysis.c.row_number == 1,
            ),
        )
        .order_by(BusinessRecord.name)
        .limit(limit)
        .offset(offset)
    )

    with SessionLocal() as session:
        rows = session.execute(statement).all()
        total = session.scalar(select(func.count()).select_from(BusinessRecord)) or 0

    items = []
    for row in rows:
        business = row[0]
        items.append(
            {
                "id": str(business.id),
                "name": business.name,
                "category": business.category,
                "city": business.city,
                "address": business.address,
                "website": business.website,
                "email": business.email,
                "phone": business.phone,
                "qualification": (
                    {
                        "status": row[1],
                        "score": row[2],
                        "reasons": row[3],
                    }
                    if row[1] is not None
                    else None
                ),
                "ai_analysis": (
                    {
                        "status": row[4],
                        "provider": row[5],
                        "model": row[6],
                        "result": row[7],
                        "error": row[8],
                    }
                    if row[4] is not None
                    else None
                ),
            }
        )

    return {"total": total, "limit": limit, "offset": offset, "items": items}


@app.post("/pipeline/run", tags=["pipeline"])
def trigger_pipeline() -> dict:
    """Run the complete pipeline synchronously (intended for manual MVP use)."""
    try:
        from app.services.pipeline_orchestrator import run_pipeline

        return run_pipeline()
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Pipeline execution failed: {type(exc).__name__}: {exc}",
        ) from exc
