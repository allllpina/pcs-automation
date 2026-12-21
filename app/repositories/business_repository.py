from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db.models import BusinessRecord
from app.models.business import Business


def save_businesses(
    session: Session,
    businesses: list[Business],
) -> int:
    if not businesses:
        return 0

    records = [business.model_dump(exclude={"id"}) for business in businesses]

    statement = (
        insert(BusinessRecord)
        .values(records)
        .on_conflict_do_nothing(constraint="uq_business_source_identity")
        .returning(BusinessRecord.id)
    )

    inserted_ids = session.scalars(statement).all()
    session.commit()

    return len(inserted_ids)
