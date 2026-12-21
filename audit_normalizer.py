import json

from app.services.osm_normalizer import normalize_osm_element

with open("data/raw/bansko_overpass.json", encoding="utf-8") as file:
    data = json.load(file)

for element in data["elements"]:
    tags = element.get("tags", {})
    business = normalize_osm_element(element)

    used_fallback_name = not tags.get("name") and business.name is not None

    used_contact_website = not tags.get("website") and bool(tags.get("contact:website"))

    used_contact_email = not tags.get("email") and bool(tags.get("contact:email"))

    used_contact_phone = not tags.get("phone") and bool(tags.get("contact:phone"))

    if any(
        (
            used_fallback_name,
            used_contact_website,
            used_contact_email,
            used_contact_phone,
        )
    ):
        print(f"\nOSM {element['type']}/{element['id']}")
        print("Original tags:", tags)
        print("Normalized:", business.model_dump(exclude={"raw_tags"}))
