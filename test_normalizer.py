import json
from collections import Counter

from app.services.osm_normalizer import normalize_osm_element

with open("data/raw/bansko_overpass.json", encoding="utf-8") as file:
    data = json.load(file)

businesses = [normalize_osm_element(element) for element in data["elements"]]

print(f"Total normalized: {len(businesses)}")

print("\nCategories:")
print(Counter(b.category for b in businesses))

print("\nMissing names:")
for business in businesses:
    if not business.name:
        print(business.source_type, business.source_id, business.raw_tags)

print("\nMissing coordinates:")
for business in businesses:
    if business.latitude is None or business.longitude is None:
        print(business.source_type, business.source_id)

print("\nData availability:")
for field in ("name", "website", "email", "phone", "city", "street"):
    count = sum(getattr(b, field) is not None for b in businesses)
    print(f"{field}: {count}/{len(businesses)}")

print("\nSample:")
for business in businesses[:3]:
    print(business.model_dump())
