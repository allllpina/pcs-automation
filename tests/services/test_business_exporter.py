import csv
import io
from types import SimpleNamespace
from uuid import uuid4

from app.services.business_exporter import EXPORT_COLUMNS, export_businesses_csv


class FakeSession:
    def __init__(self, rows):
        self.rows = rows
        self.statement = None

    def execute(self, statement):
        self.statement = statement
        return self.rows


def test_export_writes_header_for_empty_database():
    output = export_businesses_csv(FakeSession([]))

    assert output.startswith("\ufeff")
    rows = list(csv.DictReader(io.StringIO(output.lstrip("\ufeff"))))
    assert rows == []
    assert len(EXPORT_COLUMNS) == 33


def test_export_includes_business_and_analysis_fields():
    business = SimpleNamespace(
        id=uuid4(),
        name="=1+1",
        category="guest_house",
        city="Bansko",
        address="Main street",
        postcode=None,
        website="https://example.test",
        email=None,
        phone="+3591234567",
        latitude=None,
        longitude=None,
    )
    mapping = {
        "qualification_status": "potential",
        "qualification_score": 65,
        "qualification_reasons": ["No direct booking link detected"],
        "qualification_evidence": {"booking_path_detected": False},
        "website_scan_status": "completed",
        "website_scan_http_status": 200,
        "website_scan_error": None,
        "website_scan_started_at": None,
        "website_scan_completed_at": None,
        "ai_analysis_status": "completed",
        "ai_provider": "groq",
        "ai_model": "test-model",
        "ai_analysis": {
            "business_fit": "fits",
            "fit_explanation": "Independent accommodation",
            "booking_status": "no_booking_signal_detected",
            "summary": "Contact details available",
            "confidence": 0.9,
            "digital_gaps": [],
            "uncertainty_reasons": [],
            "evidence": [],
        },
        "ai_error": None,
        "ai_analyzed_at": None,
    }
    row = SimpleNamespace(_mapping=mapping)
    row.__getitem__ = lambda index: business
    # SQLAlchemy Row supports positional access; emulate it for the exporter.
    class FakeRow:
        _mapping = mapping
        def __getitem__(self, index):
            assert index == 0
            return business

    output = export_businesses_csv(FakeSession([FakeRow()]))
    parsed = list(csv.DictReader(io.StringIO(output.lstrip("\ufeff"))))

    assert len(parsed) == 1
    assert parsed[0]["name"] == "'=1+1"
    assert parsed[0]["phone"] == "'+3591234567"
    assert parsed[0]["qualification_status"] == "potential"
    assert parsed[0]["ai_business_fit"] == "fits"
    assert parsed[0]["ai_confidence"] == "0.9"
