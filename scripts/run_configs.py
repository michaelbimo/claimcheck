"""Run each evaluation config and write results/<split>/*.jsonl.

    python -m scripts.run_configs --split dev
    python -m scripts.run_configs --split dev --limit 0   # all claims

By default only the first 20 claims run (API-cost guard). Pass --limit 0
for the full split.

Writes the files listed in docs/pipeline_output_files.md:
  baseline.jsonl, full_rulebook.jsonl, rag.jsonl, rag_top2.jsonl,
  extraction.jsonl, retrieval.jsonl, llm_calls.jsonl

rag and rag_top2 share one ranked retrieval per invoice line (pool of
at least 5 clause ids); only the judge context size differs (5 vs 2).

Shared extraction uses llm_calls config=\"pipeline\".

Modes (CLAIMCHECK_MODE):
  live   — call OpenAI and fill cache/llm_cache.sqlite
  replay — read only from the cache; a miss aborts the run (run live first)

Claims run in a thread pool (default 8 workers). Result files stay in claim
order. A line is printed as each claim finishes.
"""

from __future__ import annotations

import argparse
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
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

PIPELINE_CONFIGS = (Config.RAG, Config.RAG_TOP2, Config.FULL_RULEBOOK)
DEFAULT_RUN_GUARD = 20  # first N claims; 0 = no guard (full split)
DEFAULT_WORKERS = 8


def _run_one_claim(docs, client: LlmClient, rag: RulebookRAG):
    """Extract, retrieve, and judge one claim. Safe to call from a worker."""
    extracted, unverified, findings, extract_errors = extract_and_check(docs, client)
    retrieval_error = None
    try:
        pools = retrieve_for_claim(extracted, rag)
    except Exception as exc:  # noqa: BLE001
        retrieval_error = str(exc)
        pools = {}

    rows = [
        retrieval_row(docs.claim_id, line_no, clause_ids)
        for line_no, clause_ids in sorted(pools.items())
        if len(clause_ids) >= 5
    ]
    results: dict[Config, object] = {}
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
                retrieval_pools=pools if config in PIPELINE_CONFIGS else None,
            )
        except ReplayCacheMiss:
            raise
        except Exception as exc:  # noqa: BLE001
            result = failed_claim_result(docs.claim_id, config, str(exc))
        results[config] = result
    return extracted, rows, results, retrieval_error


def _progress_line(index: int, total: int, claim_id: str, results, elapsed_s: float) -> str:
    labels = " ".join(
        f"{config.value}={results[config].label.value}" for config in Config
    )
    n_errors = sum(len(results[config].errors) for config in Config)
    suffix = f" errors={n_errors}" if n_errors else ""
    return f"[{index}/{total}] {claim_id} {elapsed_s:.1f}s  {labels}{suffix}"


def run_split(
    split: str,
    *,
    results_root: str | Path = "results",
    limit: int = DEFAULT_RUN_GUARD,
    workers: int = DEFAULT_WORKERS,
) -> Path:
    claims_dir = Path("data/claims") / split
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
    workers = max(1, workers)
    n_claims = len(claims)
    print(
        f"Running {n_claims} of {total} {split} claims "
        f"(limit={limit if limit > 0 else 'none'}, workers={workers}, "
        f"mode={mode}, model={client.model})",
        flush=True,
    )

    # Slots stay in claim order even when workers finish out of order.
    slots: list[tuple | None] = [None] * n_claims
    print_lock = threading.Lock()
    started = time.perf_counter()
    finished = 0

    def _record(index: int, docs, payload) -> None:
        nonlocal finished
        extracted, rows, results, retrieval_error = payload
        slots[index] = (extracted, rows, results)
        finished += 1
        elapsed = time.perf_counter() - started
        with print_lock:
            if retrieval_error:
                print(
                    f"  warning: retrieval failed for {docs.claim_id}: {retrieval_error}",
                    flush=True,
                )
            print(
                _progress_line(finished, n_claims, docs.claim_id, results, elapsed),
                flush=True,
            )

    try:
        if workers == 1:
            for index, docs in enumerate(claims):
                _record(index, docs, _run_one_claim(docs, client, rag))
        else:
            executor = ThreadPoolExecutor(max_workers=workers)
            futures = {
                executor.submit(_run_one_claim, docs, client, rag): (index, docs)
                for index, docs in enumerate(claims)
            }
            try:
                for future in as_completed(futures):
                    index, docs = futures[future]
                    _record(index, docs, future.result())
            finally:
                executor.shutdown(wait=True, cancel_futures=True)
    except ReplayCacheMiss as exc:
        raise SystemExit(
            "Replay cache miss — the SQLite cache has no entry for this call.\n"
            "Fill the cache with a live run first, then replay:\n"
            "  CLAIMCHECK_MODE=live OPENAI_API_KEY=... python -m scripts.run_configs "
            f"--split {split}\n"
            "  CLAIMCHECK_MODE=replay python -m scripts.run_configs "
            f"--split {split}\n"
            f"Detail: {exc}"
        ) from exc

    extractions = []
    retrieval_rows: list[dict] = []
    results_by_config: dict[Config, list] = {c: [] for c in Config}
    for slot in slots:
        extracted, rows, results = slot
        extractions.append(extracted)
        retrieval_rows.extend(rows)
        for config in Config:
            results_by_config[config].append(results[config])

    out_dir = Path(results_root) / split
    write_extractions(extractions, split=split, root=results_root)
    # Always write retrieval.jsonl (even if empty) so the file is present.
    write_retrieval_rows(retrieval_rows, split=split, root=results_root)
    for config, rows in results_by_config.items():
        write_claim_results(rows, split=split, config=config, root=results_root)
    write_llm_calls(client.call_log.rows, split=split, root=results_root)

    _print_output_summary(out_dir, n_calls=len(client.call_log.rows), n_retrieval=len(retrieval_rows))
    if not client.call_log.rows:
        print(
            "warning: llm_calls.jsonl has 0 rows — no LLM calls were logged. "
            "Use CLAIMCHECK_MODE=live (or a warm replay cache)."
        )
    if not retrieval_rows:
        print(
            "warning: retrieval.jsonl has 0 rows — no invoice lines were retrieved. "
            "Extraction may have failed or returned no line items."
        )
    return out_dir


def _print_output_summary(out_dir: Path, *, n_calls: int, n_retrieval: int) -> None:
    expected = [
        EXTRACTION_FILE,
        RETRIEVAL_FILE,
        LLM_CALLS_FILE,
        *[CONFIG_RESULT_FILES[c] for c in Config],
    ]
    print(f"Wrote results under {out_dir}")
    for name in expected:
        path = out_dir / name
        if not path.exists():
            print(f"  MISSING {name}")
            continue
        size = path.stat().st_size
        print(f"  {name} ({size} bytes)")
    print(f"  llm call rows: {n_calls}; retrieval rows: {n_retrieval}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=["dev", "test"], required=True)
    parser.add_argument("--results-root", default="results")
    parser.add_argument(
        "--limit",
        type=int,
        default=DEFAULT_RUN_GUARD,
        help=(
            f"Max claims to run (default: {DEFAULT_RUN_GUARD}). "
            "Pass 0 for the full split."
        ),
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=DEFAULT_WORKERS,
        help=f"Claims to run at once (default: {DEFAULT_WORKERS}).",
    )
    args = parser.parse_args()
    if args.limit < 0:
        raise SystemExit("--limit must be >= 0")
    if args.workers < 1:
        raise SystemExit("--workers must be >= 1")
    run_split(
        args.split,
        results_root=args.results_root,
        limit=args.limit,
        workers=args.workers,
    )


if __name__ == "__main__":
    main()
