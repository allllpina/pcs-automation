import logging
import time
from collections import Counter
from datetime import UTC, datetime

import httpx
from sqlalchemy import select

from app.core.config import get_ai_settings
from app.db.models import AIAnalysisResult, BusinessRecord, WebsiteScan
from app.db.session import SessionLocal
from app.repositories.ai_analysis_repository import (
    save_ai_analysis,
    save_ai_analysis_failure,
)
from app.repositories.business_repository import save_businesses
from app.repositories.qualification_repository import save_qualification
from app.repositories.website_scan_repository import create_website_scan
from app.services.ai_analyzer import analyze_business, validate_evidence_references
from app.services.business_builder import build_business
from app.services.lead_qualifier import qualify_business
from app.services.osm_discovery import discover_bansko
from app.services.osm_normalizer import normalize_osm_element
from app.services.website_extractor import extract_website

logger = logging.getLogger(__name__)


def run_discovery_stage() -> dict[str, int]:
    elements = discover_bansko()
    features = [normalize_osm_element(element) for element in elements]
    businesses = [
        business
        for feature in features
        if (business := build_business(feature)) is not None
    ]

    with SessionLocal() as session:
        inserted = save_businesses(session, businesses)

    return {
        "osm_features": len(features),
        "businesses_prepared": len(businesses),
        "businesses_inserted": inserted,
        "duplicates_skipped": len(businesses) - inserted,
    }


def run_website_extraction_stage(force: bool = False) -> dict[str, int]:
    statistics = Counter()

    with SessionLocal() as session:
        businesses = session.scalars(
            select(BusinessRecord).where(
                BusinessRecord.website.is_not(None),
                BusinessRecord.website != "",
            )
        ).all()

        latest_scans = {}
        scans = session.scalars(
            select(WebsiteScan).order_by(WebsiteScan.started_at.desc())
        ).all()
        for scan in scans:
            latest_scans.setdefault(scan.business_id, scan)

        for business in businesses:
            latest_scan = latest_scans.get(business.id)

            # A successful scan of the current website is reusable. Failed scans
            # and changed website URLs are retried on the next pipeline run.
            if (
                not force
                and latest_scan is not None
                and latest_scan.status == "completed"
                and latest_scan.website_url == business.website
            ):
                statistics["skipped"] += 1
                continue

            scan = create_website_scan(session, business)
            scan.status = "running"

            try:
                data = extract_website(business.website)
                scan.http_status = data["http_status"]
                scan.extracted_data = data

                if data["http_status"] is not None and data["http_status"] < 400:
                    scan.status = "completed"
                    statistics["completed"] += 1
                else:
                    scan.status = "failed"
                    scan.error_message = f"HTTP {data['http_status']}"
                    statistics["failed"] += 1

            except Exception as exc:
                scan.status = "failed"
                scan.error_message = f"{type(exc).__name__}: {exc}"[:2000]
                statistics["failed"] += 1

            scan.completed_at = datetime.now(UTC)
            session.commit()
            latest_scans[business.id] = scan

            logger.log(
                logging.INFO if scan.status == "completed" else logging.WARNING,
                "Website scan finished",
                extra={
                    "event": "website_scan_finished",
                    "business": business.name,
                    "status": scan.status,
                    "http_status": scan.http_status,
                    "error": scan.error_message,
                },
            )

    statistics["businesses_with_websites"] = len(businesses)
    return dict(statistics)


def run_qualification_stage() -> dict[str, int]:
    statistics = Counter()

    with SessionLocal() as session:
        businesses = session.scalars(select(BusinessRecord)).all()
        latest_scans = {}
        scans = session.scalars(
            select(WebsiteScan).order_by(WebsiteScan.started_at.desc())
        ).all()
        for scan in scans:
            latest_scans.setdefault(scan.business_id, scan)

        for business in businesses:
            qualification = qualify_business(
                business,
                latest_scans.get(business.id),
            )
            save_qualification(session, business.id, qualification)
            statistics[qualification["status"]] += 1
            logger.info(
                "Business qualification finished",
                extra={
                    "event": "business_qualified",
                    "business": business.name,
                    "status": qualification["status"],
                    "statistics": {"score": qualification["score"]},
                },
            )

        session.commit()

    statistics["businesses_processed"] = sum(
        statistics[status]
        for status in (
            "qualified",
            "potential",
            "not_qualified",
            "insufficient_information",
        )
    )
    return dict(statistics)


def run_ai_analysis_stage(force: bool = False) -> dict[str, int]:
    settings = get_ai_settings()
    provider = "groq"
    model_name = settings.groq_model

    statistics = Counter()
    last_request_started = None
    minimum_request_interval = 45.0

    with SessionLocal() as session:
        statement = (
            select(BusinessRecord, WebsiteScan)
            .join(WebsiteScan, WebsiteScan.business_id == BusinessRecord.id)
            .where(WebsiteScan.status == "completed")
            .order_by(WebsiteScan.started_at.desc())
        )
        rows = session.execute(statement).all()

        latest_scans = {}
        for business, scan in rows:
            latest_scans.setdefault(business.id, (business, scan))

        logger.info(
            "AI analysis stage initialized",
            extra={
                "event": "ai_analysis_initialized",
                "statistics": {"businesses_with_successful_scans": len(latest_scans)},
            },
        )

        for business, scan in latest_scans.values():
            if not isinstance(scan.extracted_data, dict) or not scan.extracted_data.get("pages"):
                statistics["skipped"] += 1
                logger.info(
                    "AI analysis skipped: no extracted pages",
                    extra={"event": "ai_analysis_skipped", "business": business.name},
                )
                continue

            existing_result = session.scalar(
                select(AIAnalysisResult.id).where(
                    AIAnalysisResult.website_scan_id == scan.id,
                    AIAnalysisResult.provider == provider,
                    AIAnalysisResult.model == model_name,
                    AIAnalysisResult.status == "completed",
                )
            )
            if existing_result is not None and not force:
                statistics["skipped"] += 1
                logger.info(
                    "AI analysis skipped: existing result",
                    extra={"event": "ai_analysis_skipped", "business": business.name},
                )
                continue

            qualification = qualify_business(business, scan)

            if last_request_started is not None:
                elapsed = time.monotonic() - last_request_started
                wait_seconds = minimum_request_interval - elapsed
                if wait_seconds > 0:
                    logger.info(
                        "Waiting for LLM rate-limit interval",
                        extra={
                            "event": "llm_throttled",
                            "duration_seconds": round(wait_seconds, 2),
                        },
                    )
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
                error_message = f"{type(exc).__name__}: {exc}"[:2000]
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
                logger.warning(
                    "AI analysis failed for business",
                    extra={
                        "event": "ai_analysis_failed",
                        "business": business.name,
                        "status": "failed",
                        "error": error_message,
                    },
                )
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
            logger.info(
                "AI analysis completed for business",
                extra={
                    "event": "ai_analysis_completed",
                    "business": business.name,
                    "status": "completed",
                    "statistics": {
                        "business_fit": analysis.business_fit.value,
                        "booking_status": analysis.booking_status.value,
                        "confidence": analysis.confidence,
                    },
                },
            )

    return dict(statistics)
