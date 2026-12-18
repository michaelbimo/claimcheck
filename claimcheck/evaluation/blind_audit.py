"""Create blinded reviewer worksheets from ClaimResult JSONL only.

No answer key, ground truth, claim metadata, or label is loaded into the worksheet.
Default split is dev. Test mode requires an explicit freeze approval file.
"""
from __future__ import annotations

import argparse
import csv
import json
import random
from pathlib import Path
from typing import Any

COLUMNS = [
    "blind_id", "fault_type", "line_no", "finding_message",
    "evidence_source", "evidence_quote", "reviewer_supported", "reviewer_notes",
]
KEY_COLUMNS = ["blind_id", "claim_id", "config", "finding_index"]


def _freeze_approved(path: Path) -> bool:
    if not path.exists():
        return False
    try:
        import yaml
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except ImportError:
        # Minimal safe parser for the single approval key.
        text = path.read_text(encoding="utf-8")
        return "test_evaluation_approved: true" in text.lower()
    return bool(data.get("test_evaluation_approved", False))


def create_audit(
    result_files: list[Path],
    output: Path,
    *,
    sample_size: int,
    seed: int,
    split: str,
) -> int:
    records: list[dict[str, Any]] = []
    for result_file in result_files:
        config = result_file.stem
        for line_no, line in enumerate(result_file.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            row = json.loads(line)
            # Intentionally exclude final label, judgments, and any truth metadata.
            for i, finding in enumerate(row.get("findings", []), 1):
                evidence = finding.get("evidence") or [{}]
                for ev in evidence:
                    records.append({
                        "claim_id": str(row.get("claim_id", "")),
                        "config": config,
                        "finding_index": i,
                        "fault_type": finding.get("fault_type", ""),
                        "line_no": finding.get("line_no", ""),
                        "finding_message": finding.get("message", ""),
                        "evidence_source": ev.get("source", ""),
                        "evidence_quote": ev.get("quote", ""),
                    })

    rng = random.Random(seed)
    rng.shuffle(records)
    if sample_size > 0:
        records = records[:sample_size]

    output.parent.mkdir(parents=True, exist_ok=True)
    key_path = output.with_name(output.stem + "_key.csv")
    with output.open("w", newline="", encoding="utf-8") as fh, key_path.open(
        "w", newline="", encoding="utf-8"
    ) as key_fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS)
        key_writer = csv.DictWriter(key_fh, fieldnames=KEY_COLUMNS)
        writer.writeheader()
        key_writer.writeheader()
        for index, record in enumerate(records, 1):
            blind_id = f"AUD-{index:04d}"
            writer.writerow({
                "blind_id": blind_id,
                "fault_type": record["fault_type"],
                "line_no": record["line_no"],
                "finding_message": record["finding_message"],
                "evidence_source": record["evidence_source"],
                "evidence_quote": record["evidence_quote"],
                "reviewer_supported": "",
                "reviewer_notes": "",
            })
            key_writer.writerow({
                "blind_id": blind_id,
                "claim_id": record["claim_id"],
                "config": record["config"],
                "finding_index": record["finding_index"],
            })
    print(f"Blinding key written separately to {key_path}; restrict access to the coordinator.")
    return len(records)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=("dev", "test"), default="dev")
    parser.add_argument("--results-root", type=Path, default=Path("results"))
    parser.add_argument("--output", type=Path)
    parser.add_argument("--sample-size", type=int, default=50,
                        help="Maximum evidence rows; 0 means all.")
    parser.add_argument("--seed", type=int, default=5250)
    parser.add_argument("--freeze-file", type=Path, default=Path("docs/settings_freeze.yaml"))
    args = parser.parse_args()

    if args.sample_size < 0:
        parser.error("--sample-size must be >= 0")
    if args.split == "test" and not _freeze_approved(args.freeze_file):
        raise SystemExit(
            "Refusing to create a test audit: docs/settings_freeze.yaml must contain "
            "test_evaluation_approved: true after team sign-off."
        )

    folder = args.results_root / args.split
    if not folder.is_dir():
        raise SystemExit(f"Results directory not found: {folder}")
    files = [folder / f"{name}.jsonl" for name in ("baseline", "full_rulebook", "rag", "rag_top2")]
    files = [p for p in files if p.exists()]
    if not files:
        raise SystemExit(f"No result JSONL files found under {folder}")

    output = args.output or folder / "blind_audit.csv"
    count = create_audit(files, output, sample_size=args.sample_size, seed=args.seed, split=args.split)
    print(f"Wrote {count} blinded evidence rows to {output}")


if __name__ == "__main__":
    main()
