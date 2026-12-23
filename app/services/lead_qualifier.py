from urllib.parse import urlparse

TARGET_CATEGORIES = {
    "hotel",
    "guest_house",
    "guesthouse",
    "hostel",
    "motel",
    "apartment_hotel",
}

BOOKING_TERMS = {
    "booking",
    "reservation",
    "reserve",
    "book_now",
    "make_reservation",
}

DATE_TERMS = {
    "checkin",
    "check_in",
    "checkout",
    "check_out",
    "arrival",
    "departure",
}

GUEST_TERMS = {
    "guest",
    "guests",
    "adults",
    "rooms",
    "room",
    "number_of_guests",
}


def normalize_category(category: str | None) -> str | None:
    if not category:
        return None

    normalized = category.strip().lower().replace("-", "_").replace(" ", "_")

    # Handle values such as "tourism=hotel".
    if "=" in normalized:
        normalized = normalized.split("=", 1)[1]

    return normalized or None


def get_domain(url: str | None) -> str | None:
    if not url:
        return None

    try:
        return (urlparse(url).hostname or "").lower().removeprefix("www.")
    except ValueError:
        return None


def is_internal_url(url: str, website_url: str) -> bool:
    url_domain = get_domain(url)
    website_domain = get_domain(website_url)

    if not url_domain or not website_domain:
        return False

    return (
        url_domain == website_domain
        or url_domain.endswith(f".{website_domain}")
        or website_domain.endswith(f".{url_domain}")
    )


def flatten_form_values(value) -> list[str]:
    """Collect strings from potentially nested form metadata."""
    if isinstance(value, str):
        return [value.lower()]

    if isinstance(value, dict):
        result = []
        for key, nested_value in value.items():
            result.extend(flatten_form_values(key))
            result.extend(flatten_form_values(nested_value))
        return result

    if isinstance(value, (list, tuple, set)):
        result = []
        for item in value:
            result.extend(flatten_form_values(item))
        return result

    return []


def is_booking_form(form) -> bool:
    values = flatten_form_values(form)

    normalized = {value.lower().replace("-", "_").replace(" ", "_") for value in values}

    has_booking_term = any(
        term in value for value in normalized for term in BOOKING_TERMS
    )

    has_date_field = any(term in value for value in normalized for term in DATE_TERMS)

    has_guest_field = any(term in value for value in normalized for term in GUEST_TERMS)

    return has_booking_term or (has_date_field and has_guest_field)


def qualify_business(business, scan) -> dict:
    """
    Evaluate a business using available discovery and website evidence.

    The score is a heuristic lead-priority score, not a probability
    of conversion or a guarantee that the business needs a solution.
    """
    category = normalize_category(business.category)

    base_evidence = {
        "category": business.category,
        "category_fit": category in TARGET_CATEGORIES if category else None,
        "website": business.website,
    }

    # We cannot assess a website-based digitalization gap without
    # a successful scan and extracted page data.
    if (
        scan is None
        or scan.status != "completed"
        or not isinstance(scan.extracted_data, dict)
        or not scan.extracted_data
    ):
        return {
            "status": "insufficient_information",
            "score": None,
            "reasons": ["No successful website extraction is available."],
            "evidence": {
                **base_evidence,
                "website_accessible": False,
                "data_quality": "insufficient",
            },
        }

    if category is None:
        return {
            "status": "insufficient_information",
            "score": None,
            "reasons": ["Business category is missing."],
            "evidence": {
                **base_evidence,
                "website_accessible": True,
                "data_quality": "insufficient",
            },
        }

    if category not in TARGET_CATEGORIES:
        return {
            "status": "not_qualified",
            "score": None,
            "reasons": [
                "The discovered business category is outside the target accommodation categories."
            ],
            "evidence": {
                **base_evidence,
                "website_accessible": True,
                "data_quality": "available",
            },
        }

    data = scan.extracted_data

    emails = data.get("emails") or []
    phones = data.get("phones") or []
    booking_urls = data.get("booking_urls") or []
    contact_urls = data.get("contact_urls") or []
    forms = data.get("forms") or []
    pages_scanned = data.get("pages_scanned") or 0

    internal_booking_urls = [
        url for url in booking_urls if is_internal_url(url, scan.website_url)
    ]

    external_booking_urls = [
        url for url in booking_urls if not is_internal_url(url, scan.website_url)
    ]

    booking_forms = [form for form in forms if is_booking_form(form)]

    generic_forms = [form for form in forms if not is_booking_form(form)]

    has_contact_details = bool(emails or phones)

    has_booking_path = bool(
        internal_booking_urls or external_booking_urls or booking_forms
    )

    score = 25
    reasons = ["The business belongs to the target accommodation category."]

    # Website availability.
    score += 20
    reasons.append("The business website was successfully accessed.")

    # Public contact information.
    if has_contact_details:
        score += 10
        reasons.append("Public email or phone contact information was found.")

    # Booking functionality signals.
    # Booking functionality signals.
    if internal_booking_urls:
        score -= 15
        reasons.append("An internal booking-related link was detected.")
    elif external_booking_urls:
        score -= 15
        reasons.append(
            "An external booking-related link was detected. "
            "The external booking process was not inspected."
        )
    elif booking_forms:
        score -= 15
        reasons.append("A form with likely booking-related fields was detected.")
    else:
        score += 20
        reasons.append("No booking path was detected in the scanned pages.")

    # A generic contact form is not proof of a booking system.
    if generic_forms:
        score += 5
        reasons.append(
            "A generic contact form was found; it does not confirm online booking."
        )

    if pages_scanned > 1:
        score += 5
        reasons.append(f"More than one page was scanned ({pages_scanned} pages).")

    score = max(0, min(100, score))

    evidence = {
        **base_evidence,
        "website_accessible": True,
        "data_quality": "available",
        "emails": emails,
        "phones": phones,
        "contact_urls": contact_urls,
        "booking_urls": booking_urls,
        "internal_booking_urls": internal_booking_urls,
        "external_booking_urls": external_booking_urls,
        "booking_forms_detected": len(booking_forms),
        "generic_forms_detected": len(generic_forms),
        "pages_scanned": pages_scanned,
        "booking_path_detected": has_booking_path,
        "direct_booking_path_detected": bool(internal_booking_urls or booking_forms),
        "no_booking_path_detected": not has_booking_path,
        "booking_assessment": (
            "internal_booking_link_detected"
            if internal_booking_urls
            else "external_booking_link_detected"
            if external_booking_urls
            else "booking_request_detected"
            if booking_forms
            else "no_booking_signal_detected"
        ),
        "score_type": "heuristic_priority_score",
    }

    return {
        "status": "potential",
        "score": score,
        "reasons": reasons,
        "evidence": evidence,
    }
