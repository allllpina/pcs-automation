import logging
import time

import httpx

logger = logging.getLogger(__name__)

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
OVERPASS_URL = "https://overpass-api.de/api/interpreter"
OVERPASS_MAX_ATTEMPTS = 3
OVERPASS_RETRY_DELAYS = (2.0, 5.0)
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}

HEADERS = {"User-Agent": "autonomous-lead-discovery/0.1"}


def discover_bansko() -> list[dict]:
    with httpx.Client(
        timeout=httpx.Timeout(70.0),
        headers=HEADERS,
    ) as client:
        # Resolve Bansko to an administrative OSM relation.
        geocode_response = client.get(
            NOMINATIM_URL,
            params={
                "q": "Bansko, Bulgaria",
                "format": "jsonv2",
                "limit": 10,
            },
        )
        geocode_response.raise_for_status()

        results = geocode_response.json()

        relation = next(
            (
                result
                for result in results
                if result.get("osm_type") == "relation"
                and result.get("type") == "administrative"
            ),
            None,
        )

        if relation is None:
            raise RuntimeError("Could not resolve Bansko to an administrative relation")

        relation_id = relation["osm_id"]

        query = f"""
        [out:json][timeout:60];

        rel({relation_id});
        map_to_area -> .searchArea;

        (
            nwr["tourism"="hotel"](area.searchArea);
            nwr["tourism"="guest_house"](area.searchArea);
            nwr["tourism"="hostel"](area.searchArea);
            nwr["tourism"="motel"](area.searchArea);
        );

        out center tags;
        """

        for attempt in range(1, OVERPASS_MAX_ATTEMPTS + 1):
            try:
                response = client.post(
                    OVERPASS_URL,
                    data={"data": query},
                )
                response.raise_for_status()
                return response.json()["elements"]
            except httpx.HTTPStatusError as exc:
                status_code = exc.response.status_code
                if (
                    status_code not in RETRYABLE_STATUS_CODES
                    or attempt == OVERPASS_MAX_ATTEMPTS
                ):
                    raise
            except httpx.RequestError:
                if attempt == OVERPASS_MAX_ATTEMPTS:
                    raise

            delay = OVERPASS_RETRY_DELAYS[attempt - 1]
            logger.warning(
                "Overpass request failed; retrying",
                extra={"event": "overpass_retry", "status": "retrying",
                       "duration_seconds": delay,
                       "statistics": {"attempt": attempt,
                                      "max_attempts": OVERPASS_MAX_ATTEMPTS}},
            )
            time.sleep(delay)

        raise RuntimeError("Overpass request failed after all retry attempts")
