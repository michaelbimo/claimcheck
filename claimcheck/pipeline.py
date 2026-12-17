"""Connect the four stages for ClaimCheck.

Flow:
    ClaimDocuments
        -> ExtractedClaim          (stage 1: LLM extraction + quote verify)
        -> list[Finding]           (stage 2: deterministic checks)
        -> list[CoverageJudgment]  (stage 3: LLM judge + RAG / full rulebook)
        -> ClaimResult             (stage 4: decision policy in code)

Baseline uses a single prompt and empty judgments.
Result file shapes: docs/pipeline_output_files.md
"""

from __future__ import annotations

from claimcheck.checks.citations import validate_coverage_judgments
from claimcheck.checks.decision import coverage_findings, decide_label
from claimcheck.checks.quotes import verify_extraction
from claimcheck.checks.rules import run_checks
from claimcheck.llm.baseline import baseline_label, run_baseline
from claimcheck.llm.client import LlmClient
from claimcheck.llm.extract import extract_claim
from claimcheck.llm.judge import citation_inputs, judge_claim, retrieve_for_claim
from claimcheck.llm.rag import RulebookRAG, default_rag
from claimcheck.schemas import (
    ClaimDocuments,
    ClaimResult,
    Config,
    CoverageJudgment,
    ExtractedClaim,
    Finding,
    Label,
)


def expected_line_nos(extracted: ExtractedClaim) -> list[int]:
    """Invoice line numbers the decision policy must see judgments for."""
    return [item.line_no for item in extracted.invoice.line_items]


def build_agent_state(
    *,
    claim_id: str,
    config: Config,
    extracted: ExtractedClaim,
    findings: list[Finding],
    unverified_fields: list[str],
) -> dict:
    """Claim-scoped state for the ADK stretch ToolContext (or a plain dict)."""
    from claimcheck.adk.state import (
        STATE_CLAIM_ID,
        STATE_CONFIG,
        STATE_EXTRACTED,
        STATE_FINDINGS,
        STATE_UNVERIFIED_FIELDS,
    )

    return {
        STATE_CLAIM_ID: claim_id,
        STATE_CONFIG: config.value if isinstance(config, Config) else config,
        STATE_EXTRACTED: extracted.model_dump(),
        STATE_FINDINGS: [f.model_dump() for f in findings],
        STATE_UNVERIFIED_FIELDS: list(unverified_fields),
    }


def extract_and_check(
    docs: ClaimDocuments,
    client: LlmClient,
) -> tuple[ExtractedClaim, list[str], list[Finding], list[str]]:
    """Stage 1+2: extract, verify quotes, run deterministic checks.

    ReplayCacheMiss propagates so run_configs can abort with a clear message
    instead of writing empty retrieval/llm_calls and all-NEEDS_REVIEW rows.
    """
    from claimcheck.llm.client import ReplayCacheMiss

    errors: list[str] = []
    try:
        extracted = extract_claim(docs, client)
    except ReplayCacheMiss:
        raise
    except Exception as exc:  # noqa: BLE001 — surface as claim error
        empty = _empty_extracted(docs.claim_id)
        return empty, [], [], [f"extraction failed: {exc}"]

    unverified = verify_extraction(extracted, docs)
    findings = run_checks(extracted)
    return extracted, unverified, findings, errors


def run_pipeline_config(
    docs: ClaimDocuments,
    config: Config,
    client: LlmClient,
    *,
    extracted: ExtractedClaim | None = None,
    unverified_fields: list[str] | None = None,
    check_findings: list[Finding] | None = None,
    extraction_errors: list[str] | None = None,
    rag: RulebookRAG | None = None,
    retrieval_pools: dict[int, list[str]] | None = None,
) -> tuple[ClaimResult, dict[int, list[str]] | None]:
    """Run one evaluation config. Returns (result, retrieval_pools or None)."""
    errors = list(extraction_errors or [])
    rag = rag or default_rag()

    if extracted is None:
        extracted, unverified_fields, check_findings, extract_errors = extract_and_check(
            docs, client
        )
        errors.extend(extract_errors)

    unverified_fields = list(unverified_fields or [])
    check_findings = list(check_findings or [])

    from claimcheck.llm.client import ReplayCacheMiss

    if config == Config.BASELINE:
        try:
            result = run_baseline(
                docs,
                client,
                unverified_fields=unverified_fields,
                extra_findings=check_findings,
                errors=errors,
            )
        except ReplayCacheMiss:
            raise
        except Exception as exc:  # noqa: BLE001
            result = ClaimResult(
                claim_id=docs.claim_id,
                config=Config.BASELINE,
                label=Label.NEEDS_REVIEW,
                findings=check_findings,
                judgments=[],
                unverified_fields=unverified_fields,
                errors=errors + [f"baseline failed: {exc}"],
            )
        return result, None

    pools = retrieval_pools
    if pools is None and config in (Config.RAG, Config.RAG_TOP2):
        pools = retrieve_for_claim(extracted, rag)

    try:
        judgments, supplied, pools = judge_claim(
            extracted,
            config=config,
            client=client,
            rag=rag,
            retrieval_pools=pools,
        )
        invoice_text, clause_text = citation_inputs(extracted, rag, supplied)
        judgments = validate_coverage_judgments(
            judgments,
            supplied_clauses=supplied,
            invoice_line_text=invoice_text,
            clause_text=clause_text,
        )
    except ReplayCacheMiss:
        raise
    except Exception as exc:  # noqa: BLE001
        return (
            ClaimResult(
                claim_id=docs.claim_id,
                config=config,
                label=Label.NEEDS_REVIEW,
                findings=check_findings,
                judgments=[],
                unverified_fields=unverified_fields,
                errors=errors + [f"judge failed: {exc}"],
            ),
            pools,
        )

    result = apply_decision_policy(
        claim_id=docs.claim_id,
        config=config,
        findings=check_findings,
        judgments=judgments,
        unverified_fields=unverified_fields,
        errors=errors,
        expected_line_nos=expected_line_nos(extracted),
    )
    return result, pools


def run_claim(docs: ClaimDocuments, config: Config, client: LlmClient | None = None) -> ClaimResult:
    """Run the full pipeline for one claim under one evaluation config."""
    client = client or LlmClient()
    result, _ = run_pipeline_config(docs, config, client)
    return result


def apply_decision_policy(
    *,
    claim_id: str,
    config: Config,
    findings: list[Finding],
    judgments: list[CoverageJudgment],
    unverified_fields: list[str],
    errors: list[str],
    expected_line_nos: list[int] | None = None,
) -> ClaimResult:
    """Stage 4: code sets the label; agent/LLM output is evidence only."""
    if config == Config.BASELINE:
        all_findings = list(findings)
        label = baseline_label(
            findings=all_findings,
            unverified_fields=unverified_fields,
            errors=errors,
        )
        return ClaimResult(
            claim_id=claim_id,
            config=config,
            label=label,
            findings=all_findings,
            judgments=[],
            unverified_fields=unverified_fields,
            errors=errors,
        )

    line_nos = list(expected_line_nos) if expected_line_nos is not None else []
    coverage = coverage_findings(judgments)
    all_findings = list(findings) + coverage
    label = decide_label(
        findings=all_findings,
        judgments=judgments,
        unverified_fields=unverified_fields,
        errors=errors,
        expected_line_nos=line_nos,
    )
    return ClaimResult(
        claim_id=claim_id,
        config=config,
        label=label,
        findings=all_findings,
        judgments=judgments,
        unverified_fields=unverified_fields,
        errors=errors,
    )


def _empty_extracted(claim_id: str) -> ExtractedClaim:
    from claimcheck.schemas import (
        ClaimFormFields,
        ExtractedValue,
        InvoiceFields,
        PlanFields,
    )

    empty = ExtractedValue(value=None, quote="", verified=False)
    return ExtractedClaim(
        claim_id=claim_id,
        claim_form=ClaimFormFields(
            plan_id=empty,
            member_id=empty,
            member_name=empty,
            date_of_birth=empty,
            provider_name=empty,
            service_from=empty,
            service_to=empty,
            total_claimed=empty,
        ),
        invoice=InvoiceFields(
            invoice_number=empty,
            patient_name=empty,
            patient_dob=empty,
            total_charges=empty,
            line_items=[],
        ),
        plan=PlanFields(
            plan_id=empty,
            member_id=empty,
            member_name=empty,
            coverage_start=empty,
            coverage_end=empty,
            limits=[],
        ),
    )
