# Role 4 integration contract and current blockers

The output files and shapes remain defined by `docs/pipeline_output_files.md`.
Role 4 does not redefine those schemas.

## Required interfaces from Role 2

Before `scripts/run_configs.py` can perform real work, Role 2 needs to expose:

- A working extraction function returning `ExtractedClaim` and a verified/unverified field list.
- Deterministic checks callable independently of the coverage judge.
- A baseline runner returning `ClaimResult` without a coverage judge.
- A coverage-judge interface accepting `Config`, verified extraction, findings and the correct clause context.
- A retrieval call returning one ranked pool of at least five clause IDs per invoice line, reused for both `rag` and `rag_top2`.
- LLM telemetry for every live call, including retries, tokens, latency, model and cache status.

## Output completeness

For each split, the four config JSONL files must contain one row per claim and identical claim ID sets. The auxiliary files must contain one extraction per claim, one retrieval row per invoice line, and one LLM-call row per actual call. Missing artifacts must be treated as incomplete, not silently inferred.

## Known upstream blockers from the inspected main-branch snapshot

- `claimcheck.pipeline.run_claim()` and `run_coverage_agent()` raise `NotImplementedError`.
- `scripts/run_configs.py` was a stub.
- `app/streamlit_app.py` and `claimcheck/evaluation/audit.py` were empty.
- `claimcheck.results_io` imports metric constants from `claimcheck.evaluation.metrics`; the RAG module's import chain was observed to reach generator modules that load service-table data at import time. The team should isolate runtime constants from generator/ground-truth modules before enabling a production run.
- ADK dependency status conflicts: `requirements.txt` includes `google-adk`, while `docs/adk-overview.md` says it is not a project dependency. Role 2 should resolve this before selecting the execution path.

This document is based on the inspected repository snapshot. Recheck these interfaces against the latest branch before merging.
