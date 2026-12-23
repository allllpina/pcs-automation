from app.services.lead_qualifier import is_internal_url
from app.services.website_extractor import is_booking_url


def main():
    booking_tests = [
        ("https://book.luckybansko.bg/", "", True),
        ("https://luckybansko.bg/", "Резервирай", True),
        ("https://luckybansko.bg/", "Провери наличност", True),
        ("https://example.com/booking", "", True),
        ("https://example.com/facebook", "", False),
        ("https://example.com/rooms", "", False),
    ]

    domain_tests = [
        (
            "https://book.luckybansko.bg/",
            "https://luckybansko.bg/",
            True,
        ),
        (
            "https://www.luckybansko.bg/",
            "https://luckybansko.bg/",
            True,
        ),
        (
            "https://booking.com/hotel/example",
            "https://luckybansko.bg/",
            False,
        ),
        (
            "https://evil-luckybansko.bg/",
            "https://luckybansko.bg/",
            False,
        ),
    ]

    for url, label, expected in booking_tests:
        actual = is_booking_url(url, label)
        assert actual == expected, (
            f"Booking detection failed: {url}, {label!r}, "
            f"expected={expected}, actual={actual}"
        )

    for url, website, expected in domain_tests:
        actual = is_internal_url(url, website)
        assert actual == expected, (
            f"Domain detection failed: {url}, {website}, "
            f"expected={expected}, actual={actual}"
        )

    print("All booking detection tests passed.")


if __name__ == "__main__":
    main()
