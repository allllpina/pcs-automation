import json
from collections import defaultdict

from app.services.osm_normalizer import normalize_osm_element

with open("data/raw/bansko_overpass.json", encoding="utf-8") as file:
    data = json.load(file)

businesses = [normalize_osm_element(element) for element in data["elements"]]

by_name = defaultdict(list)

for business in businesses:
    if business.name:
        normalized_name = business.name.strip().casefold()
        by_name[normalized_name].append(business)

print("Potential duplicates by name:\n")

for name, matches in by_name.items():
    if len(matches) > 1:
        print(f"\n{name}")

        for business in matches:
            print(
                f"  {business.source_type}/{business.source_id}"
                f" — {business.latitude}, {business.longitude}"
            )

target_ids = {
    "1317447187",
    "1161278674",
    "542548484",
    "542548485",
}

print("\nDetailed duplicate inspection:\n")

for element in data["elements"]:
    if str(element["id"]) in target_ids:
        print(f"\n{element['type']}/{element['id']}")
        print(json.dumps(element, ensure_ascii=False, indent=2))
