from collections import Counter

from sqlalchemy import select

from app.db.models import BusinessRecord, WebsiteScan
from app.db.session import SessionLocal
from app.repositories.qualification_repository import save_qualification
from app.services.lead_qualifier import qualify_business


def main() -> None:
    with SessionLocal() as session:
        statement = (
            select(BusinessRecord, WebsiteScan)
            .outerjoin(
                WebsiteScan,
                WebsiteScan.business_id == BusinessRecord.id,
            )
            .order_by(WebsiteScan.started_at.desc().nullslast())
        )

        rows = session.execute(statement).all()

        # Keep the latest scan for each business.
        businesses = {}

        for business, scan in rows:
            if business.id not in businesses:
                businesses[business.id] = (business, scan)

        print(f"Businesses to qualify: {len(businesses)}")

        statistics = Counter()

        for business, scan in businesses.values():
            qualification = qualify_business(business, scan)

            save_qualification(
                session,
                business.id,
                qualification,
            )

            status = qualification["status"]
            statistics[status] += 1

            print(f"[{status}] {business.name} (score: {qualification['score']})")

        session.commit()

        print("\nQualification summary:")

        for status in (
            "qualified",
            "potential",
            "not_qualified",
            "insufficient_information",
        ):
            print(f"{status}: {statistics[status]}")


if __name__ == "__main__":
    main()
