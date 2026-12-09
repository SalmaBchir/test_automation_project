"""Write the OpenAPI document of the demo API to ``docs/api/openapi.json``.

python -m tools.export_openapi            # regenerate the committed file
python -m tools.export_openapi --check    # fail when the committed file is out of date
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from demo_app.openapi import build_spec

TARGET = Path(__file__).resolve().parent.parent / "docs" / "api" / "openapi.json"


def rendered() -> str:
    """The document as it is committed."""
    return json.dumps(build_spec(), indent=2, ensure_ascii=False) + "\n"


def main() -> int:
    """Regenerate the file, or check that it is up to date."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else "")
    parser.add_argument("--check", action="store_true", help="do not write, fail when outdated")
    args = parser.parse_args()
    if args.check:
        if TARGET.read_text(encoding="utf-8") != rendered():
            print(f"{TARGET} is out of date: run python -m tools.export_openapi", file=sys.stderr)
            return 1
        return 0
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_text(rendered(), encoding="utf-8")
    print(f"Wrote {TARGET}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
