from app.db.session import SessionLocal
from app.repositories.business_repository import save_businesses
from app.services.business_builder import build_business
from app.services.osm_discovery import discover_bansko
from app.services.osm_normalizer import normalize_osm_element


def main() -> None:
    elements = discover_bansko()

    features = [normalize_osm_element(element) for element in elements]

    businesses = [
        business
        for feature in features
        if (business := build_business(feature)) is not None
    ]

    with SessionLocal() as session:
        inserted = save_businesses(session, businesses)

    print(f"OSM features: {len(features)}")
    print(f"Businesses prepared: {len(businesses)}")
    print(f"Businesses inserted: {inserted}")
    print(f"Duplicates skipped: {len(businesses) - inserted}")


if __name__ == "__main__":
    main()
