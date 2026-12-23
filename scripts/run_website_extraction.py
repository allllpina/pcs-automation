import argparse

from app.services.pipeline_stages import run_website_extraction_stage


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-scan websites even when the latest scan completed successfully.",
    )
    args = parser.parse_args()

    statistics = run_website_extraction_stage(force=args.force)
    print("\nExtraction summary:")
    print(f"Completed: {statistics.get('completed', 0)}")
    print(f"Failed: {statistics.get('failed', 0)}")
    print(f"Skipped: {statistics.get('skipped', 0)}")


if __name__ == "__main__":
    main()
