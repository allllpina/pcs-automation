from datetime import UTC, datetime

import httpx
from sqlalchemy import select

from app.db.models import BusinessRecord
from app.db.session import SessionLocal
from app.repositories.website_scan_repository import create_website_scan
from app.services.website_extractor import extract_website


def main() -> None:
    with SessionLocal() as session:
        businesses = session.scalars(
            select(BusinessRecord).where(
                BusinessRecord.website.is_not(None),
                BusinessRecord.website != "",
            )
        ).all()

        print(f"Businesses with websites: {len(businesses)}")

        completed = 0
        failed = 0

        for business in businesses:
            scan = create_website_scan(session, business)
            scan.status = "running"

            try:
                data = extract_website(business.website)

                scan.http_status = data["http_status"]
                scan.extracted_data = data

                if data["http_status"] < 400:
                    scan.status = "completed"
                    completed += 1
                else:
                    scan.status = "failed"
                    scan.error_message = f"HTTP {data['http_status']}"
                    failed += 1

            except httpx.RequestError as exc:
                scan.status = "failed"
                scan.error_message = str(exc)
                failed += 1

            scan.completed_at = datetime.now(UTC)
            session.commit()

            print(f"[{scan.status}] {business.name} ({scan.http_status})")

        print("\nExtraction summary:")
        print(f"Completed: {completed}")
        print(f"Failed: {failed}")


if __name__ == "__main__":
    main()
