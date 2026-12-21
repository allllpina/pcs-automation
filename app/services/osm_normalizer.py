from app.models.osm_feature import OSMFeature


def get_first_value(tags: dict, *keys: str) -> str | None:
    """Return the first non-empty value from the provided OSM tags."""

    for key in keys:
        value = tags.get(key)

        if isinstance(value, str) and value.strip():
            return value.strip()

    return None


def extract_coordinates(element: dict) -> tuple[float | None, float | None]:
    """Extract approximate coordinates from an OSM element."""

    # Nodes have direct coordinates.
    if "lat" in element and "lon" in element:
        return element["lat"], element["lon"]

    # Ways and relations may have a center.
    center = element.get("center")

    if center and "lat" in center and "lon" in center:
        return center["lat"], center["lon"]

    # Fallback for elements containing geometry only.
    geometry = element.get("geometry")

    if geometry:
        points = [
            (point["lat"], point["lon"])
            for point in geometry
            if "lat" in point and "lon" in point
        ]

        if points:
            latitude = sum(point[0] for point in points) / len(points)
            longitude = sum(point[1] for point in points) / len(points)

            return latitude, longitude

    return None, None


def normalize_osm_element(element: dict) -> OSMFeature:
    """Convert a raw OSM element into our internal OSMFeature model."""

    tags = element.get("tags", {})

    latitude, longitude = extract_coordinates(element)

    return OSMFeature(
        source_id=str(element["id"]),
        source_type=element["type"],
        name=get_first_value(
            tags,
            "name",
            "name:en",
            "name:bg",
        ),
        category=tags.get("tourism"),
        website=get_first_value(
            tags,
            "website",
            "contact:website",
        ),
        email=get_first_value(
            tags,
            "email",
            "contact:email",
        ),
        phone=get_first_value(
            tags,
            "phone",
            "contact:phone",
        ),
        city=get_first_value(tags, "addr:city"),
        street=get_first_value(tags, "addr:street"),
        house_number=get_first_value(tags, "addr:housenumber"),
        postcode=get_first_value(tags, "addr:postcode"),
        latitude=latitude,
        longitude=longitude,
        raw_tags=tags.copy(),
    )
