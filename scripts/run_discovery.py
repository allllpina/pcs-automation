from app.services.pipeline_stages import run_discovery_stage


def main() -> None:
    statistics = run_discovery_stage()
    print(f"OSM features: {statistics['osm_features']}")
    print(f"Businesses prepared: {statistics['businesses_prepared']}")
    print(f"Businesses inserted: {statistics['businesses_inserted']}")
    print(f"Duplicates skipped: {statistics['duplicates_skipped']}")


if __name__ == "__main__":
    main()
