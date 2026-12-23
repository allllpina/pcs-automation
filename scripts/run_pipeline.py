import json
import sys

from app.services.pipeline_orchestrator import run_pipeline


def main() -> None:
    result = run_pipeline()

    print("\n=== Pipeline summary ===")
    print(json.dumps(result, ensure_ascii=False, indent=2))

    if result["status"] != "completed":
        sys.exit(1)


if __name__ == "__main__":
    main()
