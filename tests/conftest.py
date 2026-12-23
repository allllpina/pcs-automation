from types import SimpleNamespace
from uuid import uuid4

import pytest


@pytest.fixture
def business():
    return SimpleNamespace(
        id=uuid4(),
        name="Test Guesthouse",
        category="guest_house",
        website="https://example.test",
        email=None,
        phone=None,
        city="Bansko",
        address=None,
        postcode=None,
        latitude=None,
        longitude=None,
    )


@pytest.fixture
def successful_scan(business):
    return SimpleNamespace(
        id=uuid4(),
        business_id=business.id,
        website_url=business.website,
        status="completed",
        http_status=200,
        extracted_data={"pages": [{"url": business.website, "text": "Welcome"}]},
        error_message=None,
        completed_at=None,
    )
