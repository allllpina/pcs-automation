from app.services import pipeline_stages as module


class FakeSession:
    def __init__(self, businesses, scans):
        self.businesses = businesses
        self.scans = scans
        self.commits = 0

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def scalars(self, _statement):
        values = self.businesses if not hasattr(self, "_businesses_read") else self.scans
        self._businesses_read = True
        return type("ScalarResult", (), {"all": lambda self: values})()

    def commit(self):
        self.commits += 1


def test_successful_scan_for_same_url_is_skipped(monkeypatch, business, successful_scan):
    session = FakeSession([business], [successful_scan])
    monkeypatch.setattr(module, "SessionLocal", lambda: session)

    def unexpected_fetch(_url):
        raise AssertionError("A completed scan should not be fetched again")

    monkeypatch.setattr(module, "extract_website", unexpected_fetch)

    result = module.run_website_extraction_stage()

    assert result["skipped"] == 1
    assert result["businesses_with_websites"] == 1
    assert session.commits == 0


def test_failed_scan_is_retried(monkeypatch, business):
    failed_scan = type("Scan", (), {
        "business_id": business.id,
        "website_url": business.website,
        "status": "failed",
        "started_at": None,
    })()
    session = FakeSession([business], [failed_scan])
    monkeypatch.setattr(module, "SessionLocal", lambda: session)

    created = type("NewScan", (), {
        "business_id": business.id,
        "website_url": business.website,
        "status": "pending",
        "http_status": None,
        "extracted_data": None,
        "error_message": None,
        "completed_at": None,
    })()

    monkeypatch.setattr(module, "create_website_scan", lambda _session, _business: created)
    monkeypatch.setattr(module, "extract_website", lambda _url: {
        "http_status": 200,
        "pages": [{"url": "https://example.test", "text": "ok"}],
    })

    result = module.run_website_extraction_stage()

    assert result["completed"] == 1
    assert result.get("skipped", 0) == 0
    assert created.status == "completed"
    assert session.commits == 1


def test_changed_website_url_is_rescanned(monkeypatch, business, successful_scan):
    successful_scan.website_url = "https://old.example.test"
    session = FakeSession([business], [successful_scan])
    monkeypatch.setattr(module, "SessionLocal", lambda: session)

    created = type("NewScan", (), {
        "business_id": business.id,
        "website_url": business.website,
        "status": "pending",
        "http_status": None,
        "extracted_data": None,
        "error_message": None,
        "completed_at": None,
    })()
    monkeypatch.setattr(module, "create_website_scan", lambda _session, _business: created)
    monkeypatch.setattr(module, "extract_website", lambda _url: {
        "http_status": 200,
        "pages": [],
    })

    result = module.run_website_extraction_stage()

    assert result["completed"] == 1
    assert result.get("skipped", 0) == 0
