import argparse
import time
from collections import Counter

from sqlalchemy import select

from app.core.config import get_ai_settings
from app.db.models import (
    AIAnalysisResult,
    BusinessRecord,
    WebsiteScan,
)
from app.db.session import SessionLocal
from app.repositories.ai_analysis_repository import (
    save_ai_analysis,
    save_ai_analysis_failure,
)
from app.services.ai_analyzer import (
    analyze_business,
    validate_evidence_references,
)
from app.services.lead_qualifier import qualify_business


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--force",
        action="store_true",
        help="Run analysis again even if a completed result exists.",
    )
    args = parser.parse_args()

    settings = get_ai_settings()
    provider = "groq"
    model_name = settings.groq_model

    statistics = Counter()
    last_request_started = None
    minimum_request_interval = 45.0  # seconds; keeps usage below the 8k TPM tier

    with SessionLocal() as session:
        statement = (
            select(BusinessRecord, WebsiteScan)
            .join(
                WebsiteScan,
                WebsiteScan.business_id == BusinessRecord.id,
            )
            .where(WebsiteScan.status == "completed")
            .order_by(WebsiteScan.started_at.desc())
        )

        rows = session.execute(statement).all()

        # Keep only the latest successful scan for each business.
        latest_scans = {}

        for business, scan in rows:
            if business.id not in latest_scans:
                latest_scans[business.id] = (business, scan)

        print(f"Businesses with successful scans: {len(latest_scans)}")
        print(f"LLM provider: {provider}")
        print(f"LLM model: {model_name}")

        for business, scan in latest_scans.values():
            if not isinstance(scan.extracted_data, dict):
                statistics["skipped"] += 1
                print(f"[skipped] {business.name}: no extracted data")
                continue

            if not scan.extracted_data.get("pages"):
                statistics["skipped"] += 1
                print(f"[skipped] {business.name}: no extracted pages")
                continue

            existing_result = session.scalar(
                select(AIAnalysisResult.id).where(
                    AIAnalysisResult.website_scan_id == scan.id,
                    AIAnalysisResult.provider == provider,
                    AIAnalysisResult.model == model_name,
                    AIAnalysisResult.status == "completed",
                )
            )

            if existing_result is not None and not args.force:
                statistics["skipped"] += 1
                print(f"[skipped] {business.name}: already analyzed")
                continue

            qualification = qualify_business(business, scan)

            # Groq enforces a rolling tokens-per-minute limit. Space out calls
            # instead of immediately retrying requests that exceed the budget.
            if last_request_started is not None:
                elapsed = time.monotonic() - last_request_started
                wait_seconds = minimum_request_interval - elapsed
                if wait_seconds > 0:
                    print(f"[throttled] Waiting {wait_seconds:.1f}s for Groq TPM budget")
                    time.sleep(wait_seconds)

            last_request_started = time.monotonic()

            try:
                analysis = analyze_business(
                    business=business,
                    extracted_data=scan.extracted_data,
                    qualification=qualification,
                )

                validate_evidence_references(
                    analysis=analysis,
                    extracted_data=scan.extracted_data,
                )

            except Exception as exc:
                error_message = (f"{type(exc).__name__}: {exc}")[:2000]

                save_ai_analysis_failure(
                    session=session,
                    business_id=business.id,
                    website_scan_id=scan.id,
                    provider=provider,
                    model=model_name,
                    error_message=error_message,
                )

                session.commit()

                statistics["failed"] += 1
                print(f"[failed] {business.name}: {error_message}")
                continue

            save_ai_analysis(
                session=session,
                business_id=business.id,
                website_scan_id=scan.id,
                provider=provider,
                model=model_name,
                analysis=analysis,
            )

            session.commit()

            statistics["completed"] += 1

            print(
                f"[completed] {business.name} | "
                f"fit={analysis.business_fit.value} | "
                f"booking={analysis.booking_status.value} | "
                f"confidence={analysis.confidence:.2f}"
            )

    print("\nAI analysis summary:")
    print(f"Completed: {statistics['completed']}")
    print(f"Failed: {statistics['failed']}")
    print(f"Skipped: {statistics['skipped']}")


if __name__ == "__main__":
    main()
