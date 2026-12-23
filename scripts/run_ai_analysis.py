import argparse

from app.services.pipeline_stages import run_ai_analysis_stage


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--force",
        action="store_true",
        help="Run analysis again even if a completed result exists.",
    )
    args = parser.parse_args()

    statistics = run_ai_analysis_stage(force=args.force)
    print("\nAI analysis summary:")
    print(f"Completed: {statistics.get('completed', 0)}")
    print(f"Failed: {statistics.get('failed', 0)}")
    print(f"Skipped: {statistics.get('skipped', 0)}")


if __name__ == "__main__":
    main()
