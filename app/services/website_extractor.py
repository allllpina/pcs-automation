import re
from urllib.parse import urljoin, urlparse, urlsplit

import httpx
from bs4 import BeautifulSoup

MAX_PAGE_TEXT_CHARS = 5000

CONTACT_KEYWORDS = ("contact", "contacts", "about", "impressum", "kontakt")

BOOKING_KEYWORDS = (
    "booking",
    "reservation",
    "reserve",
    "book",
    "availability",
    "rooms",
    "accommodation",
)

EMAIL_PATTERN = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")

PHONE_PATTERN = re.compile(r"\+?\d[\d\s()./-]{6,}\d")

MAX_EXTRA_PAGES = 3


BOOKING_URL_KEYWORDS = {
    "booking",
    "reservation",
    "reserve",
    "book-now",
    "booknow",
    "make-reservation",
    "online-booking",
}

BOOKING_LABEL_KEYWORDS = {
    "book now",
    "book a room",
    "make a reservation",
    "check availability",
    "reserve a room",
    "online booking",
}


def is_booking_url(url: str, label: str = "") -> bool:
    parsed = urlparse(url.lower())

    searchable_url = f"{parsed.path} {parsed.query}".replace("_", "-")
    searchable_label = label.lower().strip()

    url_match = any(keyword in searchable_url for keyword in BOOKING_URL_KEYWORDS)

    label_match = any(keyword in searchable_label for keyword in BOOKING_LABEL_KEYWORDS)

    return url_match or label_match


def normalize_url(url: str) -> str:
    url = url.strip()

    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"

    return url


def extract_page_data(
    html: str,
    page_url: str,
) -> dict:
    soup = BeautifulSoup(html, "html.parser")

    for element in soup(["script", "style", "noscript"]):
        element.decompose()

    title = soup.title.get_text(strip=True) if soup.title else None
    text = soup.get_text(" ", strip=True)
    text = re.sub(r"\s+", " ", text).strip()
    text = text[:MAX_PAGE_TEXT_CHARS]

    emails = set(EMAIL_PATTERN.findall(text))
    phones = set(PHONE_PATTERN.findall(text))

    booking_urls = set()
    contact_urls = set()
    links = set()

    for anchor in soup.find_all("a", href=True):
        href = anchor["href"].strip()
        label = anchor.get_text(" ", strip=True).lower()

        if href.startswith("mailto:"):
            emails.add(href[7:].split("?")[0])
            continue

        if href.startswith("tel:"):
            phones.add(href[4:])
            continue

        absolute_url = urljoin(page_url, href)
        links.add(absolute_url)

        if is_booking_url(absolute_url, label):
            booking_urls.add(absolute_url)

        searchable = f"{href} {label}".lower()
        if any(word in searchable for word in CONTACT_KEYWORDS):
            contact_urls.add(absolute_url)

    forms = []

    for form in soup.find_all("form"):
        fields = []

        for field in form.find_all(["input", "select", "textarea"]):
            field_data = {
                "name": field.get("name"),
                "type": field.get("type"),
                "placeholder": field.get("placeholder"),
            }

            if any(field_data.values()):
                fields.append(field_data)

        submit_buttons = [
            button.get_text(" ", strip=True) or button.get("value", "")
            for button in form.find_all(
                ["button", "input"],
                attrs={"type": ["submit", "button"]},
            )
        ]

        labels = [label.get_text(" ", strip=True) for label in form.find_all("label")]

        forms.append(
            {
                "page_url": page_url,
                "action": urljoin(page_url, form.get("action") or page_url),
                "method": (form.get("method") or "get").lower(),
                "fields": fields,
                "submit_buttons": submit_buttons,
                "labels": labels,
            }
        )

    return {
        "title": title,
        "text": text,
        "emails": list(emails),
        "phones": list(phones),
        "booking_urls": list(booking_urls),
        "contact_urls": list(contact_urls),
        "links": list(links),
        "forms": forms,
    }


def extract_website(website_url: str) -> dict:
    website_url = normalize_url(website_url)

    parsed_url = urlsplit(website_url)
    base_domain = parsed_url.netloc.lower()

    result = {
        "requested_url": website_url,
        "final_url": None,
        "pages": [],
        "emails": set(),
        "phones": set(),
        "booking_urls": set(),
        "contact_urls": set(),
        "links": set(),
        "forms": [],
    }

    with httpx.Client(
        timeout=15.0,
        follow_redirects=True,
        headers={"User-Agent": "LeadDiscoveryBot/1.0"},
    ) as client:
        response = client.get(website_url)
        result["final_url"] = str(response.url)

        if response.status_code >= 400 or "text/html" not in response.headers.get(
            "content-type", ""
        ):
            return {
                **result,
                "emails": [],
                "phones": [],
                "booking_urls": [],
                "contact_urls": [],
                "links": [],
                "forms": [],
                "http_status": response.status_code,
            }

        homepage_data = extract_page_data(response.text, str(response.url))
        result["pages"].append(
            {
                "url": str(response.url),
                "title": homepage_data["title"],
                "http_status": response.status_code,
                "text": homepage_data["text"],
                "links": sorted(homepage_data["links"]),
                "booking_urls": sorted(homepage_data["booking_urls"]),
                "contact_urls": sorted(homepage_data["contact_urls"]),
                "emails": sorted(homepage_data["emails"]),
                "phones": sorted(homepage_data["phones"]),
            }
        )

        for key in ("emails", "phones", "booking_urls", "contact_urls", "links"):
            result[key].update(homepage_data[key])

        result["forms"].extend(homepage_data["forms"])

        candidate_urls = set(homepage_data["contact_urls"]) | set(
            homepage_data["booking_urls"]
        )
        visited = {str(response.url)}

        for page_url in candidate_urls:
            if len(visited) > MAX_EXTRA_PAGES:
                break

            parsed_page = urlsplit(page_url)
            if parsed_page.netloc.lower() != base_domain or page_url in visited:
                continue

            visited.add(page_url)

            try:
                page_response = client.get(page_url)
                if (
                    page_response.status_code >= 400
                    or "text/html" not in page_response.headers.get("content-type", "")
                ):
                    continue

                page_data = extract_page_data(
                    page_response.text, str(page_response.url)
                )
                result["pages"].append(
                    {
                        "url": str(page_response.url),
                        "title": page_data["title"],
                        "http_status": page_response.status_code,
                        "text": page_data["text"],
                        "links": sorted(page_data["links"]),
                        "booking_urls": sorted(page_data["booking_urls"]),
                        "contact_urls": sorted(page_data["contact_urls"]),
                        "emails": sorted(page_data["emails"]),
                        "phones": sorted(page_data["phones"]),
                    }
                )

                for key in (
                    "emails",
                    "phones",
                    "booking_urls",
                    "contact_urls",
                    "links",
                ):
                    result[key].update(page_data[key])

                result["forms"].extend(page_data["forms"])

            except httpx.RequestError:
                continue

    result["http_status"] = response.status_code

    for key in ("emails", "phones", "booking_urls", "contact_urls", "links"):
        result[key] = sorted(result[key])

    return result
