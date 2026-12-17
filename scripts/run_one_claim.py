"""Run one claim through all evaluation configs (smoke / integration).

Reads OPENAI_API_KEY, CLAIMCHECK_MODE, and OPENAI_MODEL from the repo .env
(copy .env.example to .env; .env is gitignored).

    python -m scripts.run_one_claim --claim-id dev_0001

Writes the same seven JSONL shapes as run_configs, under results/<out-split>/
(default out-split: smoke).

Modes (CLAIMCHECK_MODE in .env):
  live   — call OpenAI and fill cache/llm_cache.sqlite
  replay — read only from the cache; a miss aborts (run live first)
"""

from __future__ import annotations

import argparse
from pathlib import Path

from dotenv import load_dotenv

# Repo root .env (not cwd). override=True so a stale shell export cannot
# win over the file (common after copy-pasting sk-YOUR_..._HERE earlier).
_REPO_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(_REPO_ROOT / ".env", override=True)

from claimcheck.io import load_claim
from claimcheck.llm.client import (
    LlmClient,
    ReplayCacheMiss,
    api_key_looks_invalid,
    claimcheck_mode,
    resolve_api_key,
)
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


def _require_env_for_live() -> None:
    mode = claimcheck_mode()
    env_path = _REPO_ROOT / ".env"
    if mode != "live":
        return
    bad = api_key_looks_invalid(resolve_api_key())
    if bad:
        raise SystemExit(
            f"{bad}\n"
            f"Edit {env_path} (from .env.example), set a real OPENAI_API_KEY, "
            "CLAIMCHECK_MODE=live, then run:\n"
            "  unset OPENAI_API_KEY\n"
            "  python -m scripts.run_one_claim --claim-id dev_0001"
            + ("" if env_path.is_file() else f"\nNo .env found at {env_path}.")
        )


def run_one(
    *,
    claim_id: str,
    split: str = "dev",
    out_split: str = "smoke",
    results_root: str | Path = "results",
) -> Path:
    claim_dir = Path("data/claims") / split / claim_id
    if not claim_dir.is_dir():
        raise SystemExit(f"missing claim folder: {claim_dir}")

    _require_env_for_live()
    mode = claimcheck_mode()
    client = LlmClient()
    rag = RulebookRAG.from_rulebook(in_memory=True)
    docs = load_claim(claim_dir, claim_id=claim_id)

    env_path = _REPO_ROOT / ".env"
    print(
        f"Running {claim_id} from {split}/ "
        f"(mode={mode}, model={client.model}, env={env_path if env_path.is_file() else 'missing'})"
    )

    try:
        extracted, unverified, findings, extract_errors = extract_and_check(
            docs, client
        )
        try:
            pools = retrieve_for_claim(extracted, rag)
        except Exception as exc:  # noqa: BLE001
            print(f"  warning: retrieval failed: {exc}")
            pools = {}

        retrieval_rows = [
            retrieval_row(claim_id, line_no, clause_ids)
            for line_no, clause_ids in sorted(pools.items())
            if len(clause_ids) >= 5
        ]

        results_by_config: dict[Config, list] = {c: [] for c in Config}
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
                        pools if config in PIPELINE_CONFIGS else None
                    ),
                )
            except ReplayCacheMiss:
                raise
            except Exception as exc:  # noqa: BLE001
                result = failed_claim_result(claim_id, config, str(exc))
            results_by_config[config].append(result)
            print(
                f"  {config.value}: {result.label.value}"
                + (f" errors={result.errors}" if result.errors else "")
            )
    except ReplayCacheMiss as exc:
        raise SystemExit(
            "Replay cache miss — fill the cache with a live run first:\n"
            "  CLAIMCHECK_MODE=live OPENAI_API_KEY=... "
            f"python -m scripts.run_one_claim --claim-id {claim_id}\n"
            f"Detail: {exc}"
        ) from exc

    write_extractions([extracted], split=out_split, root=results_root)
    write_retrieval_rows(retrieval_rows, split=out_split, root=results_root)
    for config, rows in results_by_config.items():
        write_claim_results(rows, split=out_split, config=config, root=results_root)
    write_llm_calls(client.call_log.rows, split=out_split, root=results_root)

    out_dir = Path(results_root) / out_split
    expected = [
        EXTRACTION_FILE,
        RETRIEVAL_FILE,
        LLM_CALLS_FILE,
        *[CONFIG_RESULT_FILES[c] for c in Config],
    ]
    print(f"Wrote results under {out_dir}")
    for name in expected:
        path = out_dir / name
        size = path.stat().st_size if path.exists() else -1
        print(f"  {name} ({size} bytes)")
    print(
        f"  llm call rows: {len(client.call_log.rows)}; "
        f"retrieval rows: {len(retrieval_rows)}"
    )
    return out_dir


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--claim-id",
        default="dev_0001",
        help="Claim folder name under data/claims/<split>/ (default: dev_0001)",
    )
    parser.add_argument(
        "--split",
        choices=["dev", "test"],
        default="dev",
        help="Which claims split to read from (default: dev)",
    )
    parser.add_argument(
        "--out-split",
        default="smoke",
        help="Subfolder under results/ to write into (default: smoke)",
    )
    parser.add_argument("--results-root", default="results")
    args = parser.parse_args()
    run_one(
        claim_id=args.claim_id,
        split=args.split,
        out_split=args.out_split,
        results_root=args.results_root,
    )


if __name__ == "__main__":
    main()
