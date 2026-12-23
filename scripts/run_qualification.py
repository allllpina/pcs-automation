from app.services.pipeline_stages import run_qualification_stage


def main() -> None:
    statistics = run_qualification_stage()
    print("\nQualification summary:")
    for status in (
        "qualified",
        "potential",
        "not_qualified",
        "insufficient_information",
    ):
        print(f"{status}: {statistics.get(status, 0)}")


if __name__ == "__main__":
    main()
