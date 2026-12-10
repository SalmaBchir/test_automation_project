"""Command line of the performance campaign (``python -m tools.performance <command>``)."""

from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import io
import json
import re
import subprocess  # nosec B404 - runs the GitHub CLI
import sys
import tarfile
from pathlib import Path

from tools.performance import campaign, profiles, report, seed

DEFAULT_RESULTS = profiles.REPO_ROOT / "performance" / "results"
# GitHub cuts the message of an annotation at 4 096 characters and shows ten notices per step.
ANNOTATION_LIMIT = 3_000
MAX_ANNOTATIONS = 9
PAYLOAD = "results.tar.gz.b64"
_TITLE = re.compile(r"^" + re.escape(PAYLOAD) + r" \[(\d+)/(\d+)\] sha256 ([0-9a-f]{64})$")


def _escape(text: str) -> str:
    return text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def pack(paths: list[Path]) -> bytes:
    """The files in one compressed archive (the same files always give the same bytes)."""
    buffer = io.BytesIO()
    with (
        gzip.GzipFile(fileobj=buffer, mode="wb", mtime=0) as compressed,
        tarfile.open(fileobj=compressed, mode="w") as archive,
    ):
        for path in sorted(paths):
            info = tarfile.TarInfo(path.name)
            data = path.read_bytes()
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
    return buffer.getvalue()


def workflow_annotations(payload: bytes) -> list[str]:
    """The workflow commands that carry ``payload`` out of a run, in order.

    A job shows what it prints as annotations of its check, which can be read without downloading
    the artifacts of the run. The archive is sent as text in parts; each title holds the part
    number and the SHA-256 of the whole, so that :func:`unpack` can tell a complete copy.
    """
    text = base64.b64encode(payload).decode("ascii")
    chunks = [text[i : i + ANNOTATION_LIMIT] for i in range(0, len(text), ANNOTATION_LIMIT)]
    if len(chunks) > MAX_ANNOTATIONS:
        raise SystemExit(f"the results need {len(chunks)} annotations, at most {MAX_ANNOTATIONS}")
    digest = hashlib.sha256(payload).hexdigest()
    return [
        f"::notice title={PAYLOAD} [{i}/{len(chunks)}] sha256 {digest}::{_escape(chunk)}"
        for i, chunk in enumerate(chunks, start=1)
    ]


def unpack(annotations: list[dict[str, str]], output: Path) -> list[str]:
    """Rebuild the files from the annotations of a run, after checking the SHA-256 of the whole."""
    parts: dict[int, str] = {}
    expected: tuple[int, str] | None = None
    for annotation in annotations:
        match = _TITLE.match(annotation["title"])
        if match:
            expected = (int(match.group(2)), match.group(3))
            parts[int(match.group(1))] = annotation["message"]
    if expected is None:
        raise SystemExit("no results in these annotations")
    count, digest = expected
    if sorted(parts) != list(range(1, count + 1)):
        raise SystemExit(f"incomplete results: parts {sorted(parts)} of {count}")
    payload = base64.b64decode("".join(parts[i] for i in range(1, count + 1)))
    if hashlib.sha256(payload).hexdigest() != digest:
        raise SystemExit("the checksum of the results does not match")
    output.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(payload), mode="r:gz") as archive:
        archive.extractall(output, filter="data")
        return sorted(archive.getnames())


def _fetch(repository: str, job: str, output: Path) -> list[str]:
    """Read the annotations of a job with the GitHub CLI and rebuild the files."""
    shown = subprocess.run(  # noqa: S603  # nosec B603 - fixed command, arguments are not shell-parsed
        [  # noqa: S607  # nosec B607 - gh is the GitHub CLI
            "gh",
            "api",
            f"repos/{repository}/check-runs/{job}/annotations",
            "--paginate",
            "--jq",
            ".[] | {title, message}",
        ],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    return unpack([json.loads(line) for line in shown.splitlines() if line.strip()], output)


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

    fetch = commands.add_parser("fetch", help="get the files published by a run from its job")
    fetch.add_argument("--job", required=True, help="id of the job (the number in its URL)")
    fetch.add_argument("--repository", default="SalmaBchir/test_automation_project")
    fetch.add_argument("--output", type=Path, default=DEFAULT_RESULTS)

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
    elif args.command == "publish":
        for command in workflow_annotations(pack(args.files)):
            print(command)
    else:
        for name in _fetch(args.repository, args.job, args.output):
            print(f"Wrote {args.output / name}")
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
