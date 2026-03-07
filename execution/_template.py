#!/usr/bin/env python3
"""
Deterministic execution script template.

Usage:
    python execution/_template.py --input <value>
"""

from __future__ import annotations

import argparse
import json
import sys


def run(input_value: str) -> dict:
    # Keep business logic deterministic and side-effect aware.
    result = {
        "status": "ok",
        "input": input_value,
    }
    return result


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Deterministic execution template")
    parser.add_argument("--input", required=True, help="Required input value")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    output = run(args.input)
    print(json.dumps(output, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

