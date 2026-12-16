"""Safe Role 4 run orchestrator.

The current upstream claimcheck.pipeline.run_claim is a NotImplementedError
stub. This script detects that condition and exits clearly; it does not pretend
to execute a model or produce results. It can be enabled once Role 2 supplies
a working pipeline and stable extraction/retrieval interfaces.
"""
from __future__ import annotations

import argparse
import inspect
from pathlib import Path

from claimcheck.schemas import Config


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=("dev", "test"), required=True)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--allow-test-after-freeze", action="store_true")
    args = parser.parse_args()

    if args.split == "test" and not args.allow_test_after_freeze:
        raise SystemExit("Refusing test run without explicit --allow-test-after-freeze.")
    claims_dir = Path("data/claims") / args.split
    if not claims_dir.is_dir():
        raise SystemExit(f"Missing claims split: {claims_dir}")

    from claimcheck.pipeline import run_claim
    source = inspect.getsource(run_claim)
    if "raise NotImplementedError" in source:
        raise SystemExit(
            "Pipeline not ready: claimcheck.pipeline.run_claim is still a stub. "
            "Role 2 must provide extraction, retrieval and config-specific judge interfaces."
        )

    from claimcheck.io import list_claims
    claims = list_claims(claims_dir)
    print(f"Found {len(claims)} claim folders in {claims_dir}")
    if args.dry_run:
        for config in Config:
            print(f"Would run {config.value} on {len(claims)} claims")
        return

    raise SystemExit(
        "Pipeline entry point exists, but the shared extraction/retrieval reuse "
        "contract has not been implemented here. Coordinate with Role 2 before enabling live runs."
    )


if __name__ == "__main__":
    main()
