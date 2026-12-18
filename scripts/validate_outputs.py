"""Validate Role 4 result artifacts against the documented output contract.

This is deliberately a validator, not a pipeline runner: Role 2's pipeline
entry points are still stubs in the current repository snapshot.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

CONFIGS = ("baseline", "full_rulebook", "rag", "rag_top2")
AUXILIARY = ("extraction.jsonl", "retrieval.jsonl", "llm_calls.jsonl")


def load_rows(path: Path) -> list[dict]:
    rows = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{n}: invalid JSON: {exc}") from exc
        if not isinstance(item, dict):
            raise ValueError(f"{path}:{n}: expected JSON object")
        rows.append(item)
    return rows


def validate(split_dir: Path) -> list[str]:
    errors: list[str] = []
    expected_ids: dict[str, set[str]] = {}
    for config in CONFIGS:
        path = split_dir / f"{config}.jsonl"
        if not path.exists():
            errors.append(f"missing {path.name}")
            continue
        seen = set()
        for n, row in enumerate(load_rows(path), 1):
            cid = row.get("claim_id")
            if not cid:
                errors.append(f"{path.name}:{n}: missing claim_id")
                continue
            if cid in seen:
                errors.append(f"{path.name}:{n}: duplicate claim_id {cid}")
            seen.add(cid)
            if row.get("config") != config:
                errors.append(f"{path.name}:{n}: config must be {config}")
            if row.get("label") not in ("NEEDS_REVIEW", "NO_ISSUES_DETECTED"):
                errors.append(f"{path.name}:{n}: invalid/missing label")
            if not isinstance(row.get("findings", []), list):
                errors.append(f"{path.name}:{n}: findings must be a list")
            if not isinstance(row.get("judgments", []), list):
                errors.append(f"{path.name}:{n}: judgments must be a list")
        expected_ids[config] = seen

    present = [v for v in expected_ids.values()]
    if len(present) > 1 and any(v != present[0] for v in present[1:]):
        errors.append("config result files do not contain identical claim_id sets")

    for filename in AUXILIARY:
        path = split_dir / filename
        if not path.exists():
            errors.append(f"missing auxiliary artifact {filename}")
            continue
        for n, row in enumerate(load_rows(path), 1):
            if filename == "retrieval.jsonl":
                ids = row.get("clause_ids")
                if not isinstance(ids, list) or len(ids) < 5:
                    errors.append(f"{filename}:{n}: clause_ids must contain at least 5 ranked IDs")
            elif filename == "llm_calls.jsonl":
                required = ("claim_id", "config", "input_tokens", "output_tokens", "latency_s")
                for key in required:
                    if key not in row:
                        errors.append(f"{filename}:{n}: missing {key}")
    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=("dev", "test"), required=True)
    parser.add_argument("--results-root", type=Path, default=Path("results"))
    parser.add_argument("--allow-test-after-freeze", action="store_true")
    args = parser.parse_args()
    if args.split == "test" and not args.allow_test_after_freeze:
        raise SystemExit("Test validation requires --allow-test-after-freeze after explicit team approval.")
    folder = args.results_root / args.split
    if not folder.is_dir():
        raise SystemExit(f"Not found: {folder}")
    errors = validate(folder)
    if errors:
        print("Validation failed:")
        for error in errors:
            print(f" - {error}")
        raise SystemExit(1)
    print(f"Output contract passed for {args.split}: {folder}")


if __name__ == "__main__":
    main()
