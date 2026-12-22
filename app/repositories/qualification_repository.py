from uuid import UUID

from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db.models import QualificationResult


def save_qualification(
    session: Session,
    business_id: UUID,
    qualification: dict,
) -> None:
    statement = insert(QualificationResult).values(
        business_id=business_id,
        status=qualification["status"],
        score=qualification["score"],
        reasons=qualification["reasons"],
        evidence=qualification["evidence"],
    )

    statement = statement.on_conflict_do_update(
        constraint="uq_qualification_business",
        set_={
            "status": statement.excluded.status,
            "score": statement.excluded.score,
            "reasons": statement.excluded.reasons,
            "evidence": statement.excluded.evidence,
            "analyzed_at": func.now(),
        },
    )

    session.execute(statement)
