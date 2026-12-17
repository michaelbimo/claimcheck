
"""Run each evaluation config and write results/<split>/*.jsonl.

Examples:
    python -m scripts.run_configs --split dev
    python -m scripts.run_configs --split dev --limit 0
    python -m scripts.run_configs --split attacks --limit 6
    python -m scripts.run_configs --split attacks --limit 0

By default only the first 20 claims run (API-cost guard). Pass --limit 0
for the full split.

Supported splits:
  dev      — data/claims/dev
  test     — data/claims/test
  attacks  — data/attacks

Writes the files listed in docs/pipeline_output_files.md:
  baseline.jsonl, full_rulebook.jsonl, rag.jsonl, rag_top2.jsonl,
  extraction.jsonl, retrieval.jsonl, llm_calls.jsonl

rag and rag_top2 share one ranked retrieval per invoice line (pool of
at least 5 clause ids); only the judge context size differs (5 vs 2).

Shared extraction uses llm_calls config="pipeline".

Modes (CLAIMCHECK_MODE):
  live   — call OpenAI and fill cache/llm_cache.sqlite
  replay — read only from the cache; a miss aborts the run (run live first)
"""

from __future__ import annotations

import argparse
from pathlib import Path

from dotenv import load_dotenv

# override=True so a stale shell OPENAI_API_KEY does not beat the repo .env
load_dotenv(Path(__file__).resolve().parents[1] / ".env", override=True)

from claimcheck.io import list_claims
from claimcheck.llm.client import LlmClient, ReplayCacheMiss, claimcheck_mode
from claimcheck.llm.judge import retrieve_for_claim
from claimcheck.llm.rag import RulebookRAG
from claimcheck.pipeline import extract_and_check, run_pipeline_config
from claimcheck.results_io import (
    CONFIG_RESULT_FILES,
    EXTRACTION_FILE,
    LLM_CALLS_FILE,
    RETRIEVAL_FILE,
    failed_claim_result,
    retrieval_row,
    write_claim_results,
    write_extractions,
    write_llm_calls,
    write_retrieval_rows,
)
from claimcheck.schemas import Config


PIPELINE_CONFIGS = (
    Config.RAG,
    Config.RAG_TOP2,
    Config.FULL_RULEBOOK,
)

DEFAULT_RUN_GUARD = 20  # first N claims; 0 = no guard (full split)


def get_claims_directory(split: str) -> Path:
    """Resolve the correct input directory for the requested split."""

    if split == "attacks":
        return Path("data/attacks")

    return Path("data/claims") / split


def run_split(
    split: str,
    *,
    results_root: str | Path = "results",
    limit: int = DEFAULT_RUN_GUARD,
) -> Path:

    if limit < 0:
        raise SystemExit("--limit must be >= 0")

    claims_dir = get_claims_directory(split)

    if not claims_dir.is_dir():
        raise SystemExit(f"missing claims split: {claims_dir}")

    mode = claimcheck_mode()
    client = LlmClient()
    rag = RulebookRAG.from_rulebook(in_memory=True)

    claims = list_claims(claims_dir)

    if not claims:
        raise SystemExit(f"no claims found under {claims_dir}")

    total = len(claims)

    if limit > 0:
        claims = claims[:limit]

    print(
        f"Running {len(claims)} of {total} {split} claims "
        f"(limit={limit if limit > 0 else 'none'}, "
        f"mode={mode}, model={client.model})"
    )

    extractions = []
    retrieval_rows: list[dict] = []

    results_by_config: dict[Config, list] = {
        config: [] for config in Config
    }

    try:
        for docs in claims:

            extracted, unverified, findings, extract_errors = (
                extract_and_check(docs, client)
            )

            extractions.append(extracted)

            # One ranked retrieval for both RAG configurations.
            try:
                pools = retrieve_for_claim(extracted, rag)

            except Exception as exc:  # noqa: BLE001
                print(
                    f"  warning: retrieval failed for "
                    f"{docs.claim_id}: {exc}"
                )
                pools = {}

            for line_no, clause_ids in sorted(pools.items()):
                if len(clause_ids) >= 5:
                    retrieval_rows.append(
                        retrieval_row(
                            docs.claim_id,
                            line_no,
                            clause_ids,
                        )
                    )

            for config in Config:
                try:
                    result, _ = run_pipeline_config(
                        docs,
                        config,
                        client,
                        extracted=extracted,
                        unverified_fields=unverified,
                        check_findings=findings,
                        extraction_errors=extract_errors,
                        rag=rag,
                        retrieval_pools=(
                            pools
                            if config in PIPELINE_CONFIGS
                            else None
                        ),
                    )

                except ReplayCacheMiss:
                    raise

                except Exception as exc:  # noqa: BLE001
                    result = failed_claim_result(
                        docs.claim_id,
                        config,
                        str(exc),
                    )

                results_by_config[config].append(result)

    except ReplayCacheMiss as exc:
        raise SystemExit(
            "Replay cache miss — the SQLite cache has no entry "
            "for this call.\n"
            "Fill the cache with a live run first, then replay:\n"
            "  CLAIMCHECK_MODE=live OPENAI_API_KEY=... "
            f"python -m scripts.run_configs --split {split} "
            f"--limit {limit}\n"
            "  CLAIMCHECK_MODE=replay "
            f"python -m scripts.run_configs --split {split} "
            f"--limit {limit}\n"
            f"Detail: {exc}"
        ) from exc

    out_dir = Path(results_root) / split

    write_extractions(
        extractions,
        split=split,
        root=results_root,
    )

    # Always write retrieval.jsonl, even if empty,
    # so the file is present.
    write_retrieval_rows(
        retrieval_rows,
        split=split,
        root=results_root,
    )

    for config, rows in results_by_config.items():
        write_claim_results(
            rows,
            split=split,
            config=config,
            root=results_root,
        )

    write_llm_calls(
        client.call_log.rows,
        split=split,
        root=results_root,
    )

    _print_output_summary(
        out_dir,
        n_calls=len(client.call_log.rows),
        n_retrieval=len(retrieval_rows),
    )

    if not client.call_log.rows:
        print(
            "warning: llm_calls.jsonl has 0 rows — "
            "no LLM calls were logged. "
            "Use CLAIMCHECK_MODE=live "
            "(or a warm replay cache)."
        )

    if not retrieval_rows:
        print(
            "warning: retrieval.jsonl has 0 rows — "
            "no invoice lines were retrieved. "
            "Extraction may have failed or returned no line items."
        )

    return out_dir


def _print_output_summary(
    out_dir: Path,
    *,
    n_calls: int,
    n_retrieval: int,
) -> None:

    expected = [
        EXTRACTION_FILE,
        RETRIEVAL_FILE,
        LLM_CALLS_FILE,
        *[
            CONFIG_RESULT_FILES[config]
            for config in Config
        ],
    ]

    print(f"Wrote results under {out_dir}")

    for name in expected:
        path = out_dir / name

        if not path.exists():
            print(f"  MISSING {name}")
            continue

        size = path.stat().st_size
        print(f"  {name} ({size} bytes)")

    print(
        f"  llm call rows: {n_calls}; "
        f"retrieval rows: {n_retrieval}"
    )


def main() -> None:

    parser = argparse.ArgumentParser(
        description=__doc__
    )

    parser.add_argument(
        "--split",
        choices=["dev", "test", "attacks"],
        required=True,
        help="Dataset split to run.",
    )

    parser.add_argument(
        "--results-root",
        default="results",
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=DEFAULT_RUN_GUARD,
        help=(
            f"Max claims to run (default: {DEFAULT_RUN_GUARD}). "
            "Pass 0 for the full split."
        ),
    )

    args = parser.parse_args()

    if args.limit < 0:
        raise SystemExit("--limit must be >= 0")

    run_split(
        args.split,
        results_root=args.results_root,
        limit=args.limit,
    )


if __name__ == "__main__":
    main()
