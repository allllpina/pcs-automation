from sqlalchemy.orm import Session

from app.db.models import BusinessRecord, WebsiteScan


def create_website_scan(
    session: Session,
    business: BusinessRecord,
) -> WebsiteScan:
    scan = WebsiteScan(
        business_id=business.id,
        website_url=business.website,
        status="pending",
    )

    session.add(scan)
    session.flush()

    return scan
