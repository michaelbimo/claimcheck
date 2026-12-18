"""Build a blinded paired audit of Full Rulebook and RAG judgments.

Selects 10 invoice lines that have both a full_rulebook and rag judgment.
Exports 20 independently shuffled judgments, with configuration hidden.

Never reads answers.jsonl or attack ground-truth files.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import re
from pathlib import Path
from typing import Any

CONFIGS = ("full_rulebook", "rag")

REVIEW_COLUMNS = [
    "blind_id",
    "invoice_line_number",
    "invoice_line_text",
    "system_judgment",
    "clause_id",
    "cited_policy_quote",
    "full_policy_clause_text",
    "evidence_accurate",
    "citation_correct",
    "judgment_valid",
    "reviewer_comments",
]

KEY_COLUMNS = [
    "blind_id",
    "pair_id",
    "claim_id",
    "config",
    "line_no",
    "category",
    "clause_id",
    "citation_validated_by_system",
]


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []

    with path.open(encoding="utf-8") as fh:
        for line_no, line in enumerate(fh, 1):
            if not line.strip():
                continue

            try:
                value = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Invalid JSON in {path}:{line_no}: {exc}"
                ) from exc

            if not isinstance(value, dict):
                raise ValueError(
                    f"Expected JSON object in {path}:{line_no}"
                )

            rows.append(value)

    return rows


def extract_clause_text(files: list[Path]) -> dict[str, str]:
    """Extract complete multiline Markdown clauses and fallback formats."""

    clauses: dict[str, str] = {}

    for path in files:
        text = path.read_text(
            encoding="utf-8",
            errors="replace"
        )

        # Markdown rulebook format:
        # ### C-001 | FAMILY
        # Full clause body...
        pattern = re.compile(
            r"(?ms)^###\s+(C-\d{3})\s*\|\s*(.*?)\s*\n"
            r"(.*?)(?=^###\s+C-\d{3}\s*\||\Z)"
        )

        matches = list(pattern.finditer(text))

        for match in matches:
            clause_id = match.group(1)
            family = match.group(2).strip()
            body = match.group(3).strip()

            if body:
                clauses[clause_id] = (
                    f"{clause_id} | {family}\n{body}"
                )

        # Fallback for paragraph-oriented or JSON/YAML files.
        blocks = re.split(r"\n\s*\n", text)

        for block in blocks:
            ids = set(re.findall(r"\bC-\d{3}\b", block))
            cleaned = re.sub(r"\s+", " ", block).strip()

            for clause_id in ids:
                if cleaned and clause_id not in clauses:
                    clauses[clause_id] = cleaned

    return clauses


def find_policy_files(
    root: Path,
    explicit: Path | None
) -> list[Path]:

    if explicit:
        if not explicit.is_file():
            raise FileNotFoundError(
                f"Rulebook not found: {explicit}"
            )
        return [explicit]

    data_dir = root / "data"

    if not data_dir.exists():
        return []

    candidates = []

    for path in data_dir.rglob("*"):
        if not path.is_file():
            continue

        if path.suffix.lower() not in {
            ".txt", ".md", ".json", ".yaml", ".yml"
        }:
            continue

        lower = str(path).lower()

        if any(token in lower for token in (
            "rulebook", "rule_book", "policy", "clauses"
        )):
            candidates.append(path)

    return candidates


def build_judgment_map(
    result_file: Path,
    clauses: dict[str, str]
) -> dict[tuple[str, str], dict[str, Any]]:

    result: dict[tuple[str, str], dict[str, Any]] = {}

    for record in load_jsonl(result_file):
        claim_id = str(record.get("claim_id", ""))

        for judgment in record.get("judgments") or []:
            line_no = judgment.get("line_no")

            if line_no is None:
                continue

            key = (claim_id, str(line_no))

            clause_id = str(
                judgment.get("clause_id") or ""
            )

            clause_quote = str(
                judgment.get("clause_quote") or ""
            )

            full_clause = clauses.get(clause_id, "")

            result[key] = {
                "claim_id": claim_id,
                "line_no": line_no,
                "invoice_line_text": str(
                    judgment.get("line_quote") or ""
                ),
                "system_judgment": str(
                    judgment.get("category") or ""
                ),
                "clause_id": clause_id,
                "cited_policy_quote": clause_quote,
                "full_policy_clause_text": (
                    full_clause or clause_quote
                ),
                "citation_validated_by_system": (
                    judgment.get("citation_valid", "")
                ),
            }

    return result


def build_pairs(
    result_dir: Path,
    clauses: dict[str, str],
    sample_size: int,
    seed: int,
) -> list[dict[str, Any]]:

    full_path = result_dir / "full_rulebook.jsonl"
    rag_path = result_dir / "rag.jsonl"

    for path in (full_path, rag_path):
        if not path.is_file():
            raise FileNotFoundError(
                f"Required result file missing: {path}"
            )

    full_map = build_judgment_map(full_path, clauses)
    rag_map = build_judgment_map(rag_path, clauses)

    common_keys = sorted(set(full_map) & set(rag_map))

    if len(common_keys) < sample_size:
        raise ValueError(
            f"Only {len(common_keys)} matching invoice lines "
            f"exist between Full Rulebook and RAG. "
            f"Cannot select {sample_size}."
        )

    rng = random.Random(seed)
    selected_keys = rng.sample(common_keys, sample_size)

    pairs = []

    for index, key in enumerate(selected_keys, 1):
        full = full_map[key]
        rag = rag_map[key]

        # Both configurations must refer to the same invoice line.
        if (
            full["invoice_line_text"]
            and rag["invoice_line_text"]
            and full["invoice_line_text"] != rag["invoice_line_text"]
        ):
            raise ValueError(
                f"Invoice line mismatch for {key}"
            )

        invoice_text = (
            full["invoice_line_text"]
            or rag["invoice_line_text"]
        )

        for config, judgment in (
            ("full_rulebook", full),
            ("rag", rag),
        ):
            row = dict(judgment)
            row["config"] = config
            row["pair_id"] = f"PAIR-{index:02d}"
            row["invoice_line_text"] = invoice_text
            pairs.append(row)

    return pairs


def write_outputs(
    rows: list[dict[str, Any]],
    output: Path,
    seed: int,
) -> tuple[Path, Path]:

    output.parent.mkdir(parents=True, exist_ok=True)

    key_path = output.with_name(
        output.stem + "_private_key.csv"
    )

    # Shuffle all 20 answers independently.
    shuffled = list(rows)
    random.Random(seed + 1).shuffle(shuffled)

    with (
        output.open("w", newline="", encoding="utf-8-sig") as review_fh,
        key_path.open("w", newline="", encoding="utf-8-sig") as key_fh,
    ):
        review_writer = csv.DictWriter(
            review_fh,
            fieldnames=REVIEW_COLUMNS
        )

        key_writer = csv.DictWriter(
            key_fh,
            fieldnames=KEY_COLUMNS
        )

        review_writer.writeheader()
        key_writer.writeheader()

        for index, row in enumerate(shuffled, 1):
            blind_id = f"AUD-{index:02d}"

            # Reviewer-facing export: NO config or pair ID.
            review_writer.writerow({
                "blind_id": blind_id,
                "invoice_line_number": row["line_no"],
                "invoice_line_text": row["invoice_line_text"],
                "system_judgment": row["system_judgment"],
                "clause_id": row["clause_id"],
                "cited_policy_quote": row["cited_policy_quote"],
                "full_policy_clause_text": (
                    row["full_policy_clause_text"]
                ),
                "evidence_accurate": "",
                "citation_correct": "",
                "judgment_valid": "",
                "reviewer_comments": "",
            })

            # Private mapping: coordinator only.
            key_writer.writerow({
                "blind_id": blind_id,
                "pair_id": row["pair_id"],
                "claim_id": row["claim_id"],
                "config": row["config"],
                "line_no": row["line_no"],
                "category": row["system_judgment"],
                "clause_id": row["clause_id"],
                "citation_validated_by_system": (
                    row["citation_validated_by_system"]
                ),
            })

    return output, key_path


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__
    )

    parser.add_argument(
        "--split",
        choices=("dev", "test", "attacks"),
        default="dev",
    )

    parser.add_argument(
        "--results-root",
        type=Path,
        default=Path("results"),
    )

    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path("."),
    )

    parser.add_argument(
        "--rulebook",
        type=Path,
        default=None,
    )

    parser.add_argument(
        "--sample-size",
        type=int,
        default=10,
        help="Number of unique invoice lines; exports twice this many rows.",
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=5250,
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=None,
    )

    args = parser.parse_args()

    if args.sample_size <= 0:
        parser.error("--sample-size must be positive")

    repo_root = args.repo_root.resolve()
    result_dir = args.results_root / args.split

    policy_files = find_policy_files(
        repo_root,
        args.rulebook,
    )

    if not policy_files:
        raise SystemExit(
            "No policy/rulebook files found. "
            "Specify --rulebook explicitly."
        )

    clauses = extract_clause_text(policy_files)

    if not clauses:
        raise SystemExit(
            "No rulebook clauses could be extracted."
        )

    rows = build_pairs(
        result_dir,
        clauses,
        args.sample_size,
        args.seed,
    )

    output = args.output or (
        result_dir / f"blind_audit_{args.sample_size * 2}.csv"
    )

    review_path, key_path = write_outputs(
        rows,
        output,
        args.seed,
    )

    print(f"Unique invoice lines: {args.sample_size}")
    print(f"Full Rulebook judgments: {args.sample_size}")
    print(f"RAG judgments: {args.sample_size}")
    print(f"Total blinded rows: {len(rows)}")
    print(f"Reviewer file: {review_path}")
    print(f"Private mapping: {key_path}")
    print(f"Rulebook clauses extracted: {len(clauses)}")
    print("Configuration labels are hidden from the reviewer.")
    print("Keep the private mapping confidential.")


if __name__ == "__main__":
    main()
