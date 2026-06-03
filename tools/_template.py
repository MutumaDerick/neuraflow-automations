"""Template tool for the WAT framework.

Copy this to tools/<your_tool>.py and adapt it. A good tool is:
  - Deterministic: same inputs -> same outputs, no LLM reasoning inside.
  - Single-purpose: does one job well (one API call, one transform).
  - CLI-driven: takes args, prints a clear result, exits non-zero on failure.
  - Self-contained: loads its own secrets from .env.

Run:
    python tools/_template.py --name "World"
"""

import argparse
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

# Project root is the parent of tools/. Use it to locate .env and .tmp/.
ROOT = Path(__file__).resolve().parent.parent
TMP = ROOT / ".tmp"

load_dotenv(ROOT / ".env")


def run(name: str) -> dict:
    """Core logic. Keep this pure and testable; do the real work here."""
    # Example: read a secret if you need one.
    # api_key = os.environ["SOME_API_KEY"]  # raises if missing — fail loud
    return {"greeting": f"Hello, {name}!"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", required=True, help="Who to greet.")
    parser.add_argument(
        "--out",
        help="Optional path to write JSON result. Defaults to stdout.",
    )
    args = parser.parse_args()

    try:
        result = run(args.name)
    except Exception as exc:  # noqa: BLE001 — surface a clean error to the agent
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    payload = json.dumps(result, indent=2)
    if args.out:
        TMP.mkdir(exist_ok=True)
        out_path = Path(args.out)
        out_path.write_text(payload, encoding="utf-8")
        print(f"Wrote {out_path}")
    else:
        print(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
