import argparse
import re
import shlex
import shutil
import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BEGIN_MARKER = "# BEGIN autonomous-lead-discovery"
END_MARKER = "# END autonomous-lead-discovery"


def read_crontab() -> str:
    if shutil.which("crontab") is None:
        raise RuntimeError("crontab command was not found. Install cron first.")

    result = subprocess.run(
        ["crontab", "-l"],
        capture_output=True,
        text=True,
        check=False,
    )

    if result.returncode == 0:
        return result.stdout
    if not result.stdout.strip() and "no crontab" in result.stderr.lower():
        return ""

    raise RuntimeError(result.stderr.strip() or "Could not read the current crontab.")


def write_crontab(content: str) -> None:
    result = subprocess.run(
        ["crontab", "-"],
        input=content,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "Could not update crontab.")


def remove_managed_block(content: str) -> str:
    lines = content.splitlines()
    result = []
    inside_block = False

    for line in lines:
        if line.strip() == BEGIN_MARKER:
            if inside_block:
                raise RuntimeError("Nested cron markers found; refusing to modify crontab.")
            inside_block = True
            continue

        if line.strip() == END_MARKER:
            if not inside_block:
                raise RuntimeError("Cron end marker found without a start marker.")
            inside_block = False
            continue

        if not inside_block:
            result.append(line)

    if inside_block:
        raise RuntimeError("Cron start marker has no matching end marker.")

    return "\n".join(result).rstrip()


def build_cron_entry(schedule: str) -> str:
    fields = schedule.split()
    if len(fields) != 5 or any(not re.fullmatch(r"[0-9*/,-]+", field) for field in fields):
        raise ValueError("Cron schedule must contain five numeric/wildcard fields.")

    uv_path = shutil.which("uv")
    if uv_path is None:
        raise RuntimeError("uv was not found in PATH. Install uv before configuring cron.")

    logs_dir = PROJECT_ROOT / "logs"
    logs_dir.mkdir(exist_ok=True)
    log_path = logs_dir / "pipeline.log"

    return (
        f"{schedule} cd {shlex.quote(str(PROJECT_ROOT))} && "
        f"{shlex.quote(uv_path)} run --project {shlex.quote(str(PROJECT_ROOT))} "
        f"python -u -m scripts.run_pipeline >> {shlex.quote(str(log_path))} 2>&1"
    )


def install(schedule: str) -> None:
    current = remove_managed_block(read_crontab())
    entry = build_cron_entry(schedule)
    managed_block = f"{BEGIN_MARKER}\n{entry}\n{END_MARKER}"
    updated = f"{current}\n\n{managed_block}" if current else managed_block
    write_crontab(updated + "\n")
    print("Cron schedule installed:")
    print(managed_block)


def show() -> None:
    content = read_crontab()
    lines = content.splitlines()
    try:
        start = next(index for index, line in enumerate(lines) if line.strip() == BEGIN_MARKER)
    except StopIteration:
        print("No Autonomous Lead Discovery cron job is installed.")
        return

    try:
        end = next(
            index
            for index in range(start + 1, len(lines))
            if lines[index].strip() == END_MARKER
        )
    except StopIteration as exc:
        raise RuntimeError("Cron start marker has no matching end marker.") from exc

    print("\n".join(lines[start : end + 1]))


def remove() -> None:
    current = read_crontab()
    updated = remove_managed_block(current)
    if updated == current.rstrip():
        print("No managed cron entry found; crontab was not changed.")
        return

    write_crontab(updated + ("\n" if updated else ""))
    print("Autonomous Lead Discovery cron entry removed.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Manage the pipeline cron schedule.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    install_parser = subparsers.add_parser("install", help="Install or replace the cron job.")
    install_parser.add_argument(
        "--schedule",
        default="0 3 * * *",
        help='Five-field cron schedule (default: "0 3 * * *").',
    )
    subparsers.add_parser("show", help="Show the managed cron entry.")
    subparsers.add_parser("remove", help="Remove the managed cron entry.")

    args = parser.parse_args()

    if args.command == "install":
        install(args.schedule)
    elif args.command == "show":
        show()
    elif args.command == "remove":
        remove()


if __name__ == "__main__":
    main()
