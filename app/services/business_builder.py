from app.models.business import Business, BusinessCategory
from app.models.osm_feature import OSMFeature

CATEGORY_MAPPING: dict[str, BusinessCategory] = {
    "hotel": "hotel",
    "guest_house": "guest_house",
    "hostel": "hostel",
}


def build_business(feature: OSMFeature) -> Business | None:
    if not feature.name:
        return None

    category = CATEGORY_MAPPING.get(feature.category or "", "other")

    address_parts = [
        feature.street,
        feature.house_number,
    ]
    address = " ".join(part for part in address_parts if part) or None

    return Business(
        source_id=feature.source_id,
        source_type=feature.source_type,
        name=feature.name,
        category=category,
        website=feature.website,
        email=feature.email,
        phone=feature.phone,
        city=feature.city,
        address=address,
        postcode=feature.postcode,
        latitude=feature.latitude,
        longitude=feature.longitude,
        source=feature.source,
    )
