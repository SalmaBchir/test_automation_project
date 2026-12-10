"""Command line of the performance campaign (``python -m tools.performance <command>``)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from tools.performance import campaign, profiles, report, seed

DEFAULT_RESULTS = profiles.REPO_ROOT / "performance" / "results"
ANNOTATION_LIMIT = 60_000  # GitHub shows at most 64 KB per annotation


def _escape(text: str, *, as_property: bool = False) -> str:
    escaped = text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    return escaped.replace(":", "%3A").replace(",", "%2C") if as_property else escaped


def workflow_annotations(path: Path, name: str) -> list[str]:
    """The workflow commands that carry a file, in order, cut in parts when it is long.

    A job can show its files in the annotations of its check: that is how the results of a run
    reach a person who cannot download the artifacts of the workflow.
    """
    chunks: list[str] = [""]
    for line in path.read_text(encoding="utf-8").splitlines(keepends=True):
        if len(chunks[-1]) + len(line) > ANNOTATION_LIMIT:
            chunks.append("")
        chunks[-1] += line
    count = len(chunks)
    return [
        f"::notice title={_escape(f'{name} [{i}/{count}]', as_property=True)}::{_escape(chunk)}"
        for i, chunk in enumerate(chunks, start=1)
    ]


def main() -> int:
    """Run the command named on the command line."""
    parser = argparse.ArgumentParser(prog="python -m tools.performance", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    users = commands.add_parser("users", help="write (or check) performance/data/test-users.csv")
    users.add_argument("--check", action="store_true", help="fail when the file is out of date")

    seed_command = commands.add_parser("seed", help="create the accounts in a running application")
    seed_command.add_argument("--base-url", default="http://127.0.0.1:5000")

    run = commands.add_parser("run", help="run the profiles with JMeter and record the figures")
    run.add_argument("--jmeter", type=Path, required=True, help="path of the jmeter script")
    run.add_argument("--profiles", default="smoke", help="comma-separated names, kinds or 'all'")
    run.add_argument("--repetitions", type=int, help="run every profile this many times")
    run.add_argument("--out", type=Path, default=DEFAULT_RESULTS)
    run.add_argument("--port", type=int, default=8000)
    run.add_argument("--html", action="store_true", help="also build JMeter's HTML dashboard")

    summary = commands.add_parser("report", help="write the summary of a results folder")
    summary.add_argument("--results", type=Path, default=DEFAULT_RESULTS)
    summary.add_argument("--output", type=Path)

    publish = commands.add_parser("publish", help="print files as workflow annotations")
    publish.add_argument("files", nargs="+", type=Path)

    args = parser.parse_args()
    if args.command == "users":
        text = seed.render_csv(seed.generate_users())
        if args.check:
            return 0 if seed.DATA_FILE.read_text(encoding="utf-8") == text else 1
        seed.DATA_FILE.write_text(text, encoding="utf-8")
        print(f"Wrote {seed.DATA_FILE}")
    elif args.command == "seed":
        seed.seed_users(args.base_url, seed.read_users())
        print(f"Created {len(seed.read_users())} accounts on {args.base_url}")
    elif args.command == "run":
        settings = campaign.Settings(args.jmeter, args.out, args.port, args.html)
        results = campaign.run_campaign(profiles.select(args.profiles), settings, args.repetitions)
        return _gate(results)
    elif args.command == "report":
        text = report.render_summary(report.read_figures(args.results))
        if args.output:
            args.output.write_text(text, encoding="utf-8")
        else:
            sys.stdout.write(text)
    else:
        for path in args.files:
            for command in workflow_annotations(path, path.name):
                print(command)
    return 0


def _gate(results: campaign.Results) -> int:
    """A smoke or baseline run with a failed request means the plan or the set-up is broken."""
    broken = [
        f"{run['profile']} #{run['repetition']}"
        for run in results.runs
        if run["kind"] in {"smoke", "baseline"}
        and any(
            float(m["errors"]) > 0
            for m in results.measures
            if m["profile"] == run["profile"]
            and m["repetition"] == run["repetition"]
            and m["scope"] == "all"
        )
    ]
    if broken:
        print(f"Failed requests in runs that must be clean: {', '.join(broken)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
