import json
from collections import Counter

from app.services.business_builder import build_business
from app.services.osm_normalizer import normalize_osm_element

with open("data/raw/bansko_overpass.json", encoding="utf-8") as file:
    data = json.load(file)

features = [normalize_osm_element(element) for element in data["elements"]]

businesses = [
    business
    for feature in features
    if (business := build_business(feature)) is not None
]

print(f"Total OSM features: {len(features)}")
print(f"Businesses created: {len(businesses)}")
print(f"Features skipped: {len(features) - len(businesses)}")

print("\nCategories:")
print(Counter(b.category for b in businesses))

print("\nMissing names:")
print(sum(not feature.name for feature in features))

print("\nMissing coordinates:")
print(
    sum(feature.latitude is None or feature.longitude is None for feature in features)
)

print("\nBusiness data availability:")
for field in ("website", "email", "phone", "city", "address"):
    count = sum(getattr(business, field) is not None for business in businesses)
    print(f"{field}: {count}/{len(businesses)}")

print("\nSample:")
for business in businesses[:3]:
    print(business.model_dump())
