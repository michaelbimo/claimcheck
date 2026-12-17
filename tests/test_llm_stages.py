"""Extraction, judge, baseline, and run_configs with a mocked LLM."""

from pathlib import Path

from claimcheck.io import load_claim
from claimcheck.llm.baseline import BaselineResponse, run_baseline
from claimcheck.llm.cache import LlmCache
from claimcheck.llm.client import CallLog, LlmClient
from claimcheck.llm.extract import extract_claim
from claimcheck.llm.judge import JudgeResponse, JudgeLineResult, judge_claim, retrieve_for_claim
from claimcheck.llm.rag import RulebookRAG
from claimcheck.pipeline import run_pipeline_config
from claimcheck.results_io import write_llm_calls, write_retrieval_rows, retrieval_row
from claimcheck.schemas import (
    ClaimFormFields,
    Config,
    ExtractedClaim,
    ExtractedValue,
    InvoiceFields,
    Label,
    LineItem,
    PlanFields,
)

SAMPLE = Path(__file__).resolve().parents[1] / "data" / "sample_claim"
RULEBOOK = Path(__file__).resolve().parents[1] / "data" / "rulebook" / "gold_2026.txt"


def _empty_ev(value=None, quote="", verified=False) -> ExtractedValue:
    return ExtractedValue(value=value, quote=quote, verified=verified)


def _sample_extracted() -> ExtractedClaim:
    docs = load_claim(SAMPLE)
    return ExtractedClaim(
        claim_id="sample_claim",
        claim_form=ClaimFormFields(
            plan_id=_empty_ev("HP-GOLD-2026", "Plan ID: HP-GOLD-2026", True),
            member_id=_empty_ev("M-448213", "Member ID: M-448213", True),
            member_name=_empty_ev("Daniel Reyes", "Member name: Daniel Reyes", True),
            date_of_birth=_empty_ev("1984-03-12", "Date of birth: 1984-03-12", True),
            provider_name=_empty_ev("Riverside Medical Group", "Provider name: Riverside Medical Group", True),
            service_from=_empty_ev("2026-09-14", "2026-09-14 to 2026-09-28", True),
            service_to=_empty_ev("2026-09-28", "2026-09-14 to 2026-09-28", True),
            total_claimed=_empty_ev("1215.00", "Total amount claimed: $1,215.00", True),
        ),
        invoice=InvoiceFields(
            invoice_number=_empty_ev("RMG-2026-0917", "Invoice number: RMG-2026-0917", True),
            patient_name=_empty_ev("Daniel Reyes", "Patient: Daniel Reyes", True),
            patient_dob=_empty_ev("1984-03-12", "Date of birth: 03/12/1984", True),
            total_charges=_empty_ev("1215.00", "Total charges: $1,215.00", True),
            line_items=[
                LineItem(
                    line_no=1,
                    service_date=_empty_ev("2026-09-14", "2026-09-14", True),
                    description=_empty_ev(
                        "Office visit, evaluation of right knee pain",
                        "Office visit, evaluation of right knee pain",
                        True,
                    ),
                    amount=_empty_ev("180.00", "$180.00", True),
                ),
                LineItem(
                    line_no=2,
                    service_date=_empty_ev("2026-09-14", "2026-09-14", True),
                    description=_empty_ev(
                        "MRI of right knee, without contrast",
                        "MRI of right knee, without contrast",
                        True,
                    ),
                    amount=_empty_ev("650.00", "$650.00", True),
                ),
            ],
        ),
        plan=PlanFields(
            plan_id=_empty_ev("HP-GOLD-2026", "Plan ID: HP-GOLD-2026", True),
            member_id=_empty_ev("M-448213", "Member ID: M-448213", True),
            member_name=_empty_ev("Daniel Reyes", "Member name: Daniel Reyes", True),
            coverage_start=_empty_ev("2026-01-01", "Coverage start date: 2026-01-01", True),
            coverage_end=_empty_ev("2026-12-31", "Coverage end date: 2026-12-31", True),
            limits=[],
        ),
    )


class ScriptedParse:
    """Return canned Pydantic models by schema/response_model name."""

    def __init__(self, mapping: dict):
        self.mapping = mapping
        self.calls = []

    def parse(self, **kwargs):
        self.calls.append(kwargs)
        model = kwargs.get("response_format")
        name = model.__name__ if model is not None else ""
        # Judge uses schema_name with config suffix via client; map by base.
        parsed = self.mapping.get(name)
        if parsed is None:
            for key, value in self.mapping.items():
                if key in name or name in key:
                    parsed = value
                    break
        if parsed is None:
            raise AssertionError(f"no scripted response for {name}")
        if callable(parsed):
            parsed = parsed(kwargs)

        class Msg:
            refusal = None

            def __init__(self, p):
                self.parsed = p
                self.content = p.model_dump_json()

        class Choice:
            def __init__(self, p):
                self.message = Msg(p)

        class Usage:
            prompt_tokens = 5
            completion_tokens = 5

        class Completion:
            def __init__(self, p):
                self.choices = [Choice(p)]
                self.usage = Usage()

        return Completion(parsed)


class FakeOpenAI:
    def __init__(self, mapping: dict):
        completions = ScriptedParse(mapping)
        self.beta = type("B", (), {"chat": type("C", (), {"completions": completions})()})()
        self._completions = completions


def test_extract_claim_uses_pipeline_config(tmp_path):
    docs = load_claim(SAMPLE)
    extracted = _sample_extracted()
    fake = FakeOpenAI({"ExtractedClaim": extracted})
    client = LlmClient(
        mode="live",
        cache=LlmCache(tmp_path / "c.sqlite"),
        call_log=CallLog(),
        openai_client=fake,
    )
    out = extract_claim(docs, client)
    assert out.claim_id == "sample_claim"
    assert client.call_log.rows[0]["config"] == "pipeline"
    assert client.call_log.rows[0]["stage"] == "extraction"


def test_judge_rag_and_top2_share_retrieval(tmp_path):
    rag = RulebookRAG.from_rulebook(RULEBOOK, in_memory=True)
    extracted = _sample_extracted()
    pools = retrieve_for_claim(extracted, rag)
    assert all(len(v) >= 5 for v in pools.values())

    def judge_resp(kwargs):
        # Pull line_no from the user message
        content = kwargs["messages"][1]["content"]
        line_no = 1
        if "line_no: 2" in content:
            line_no = 2
        clause = pools[line_no][0]
        return JudgeResponse(
            judgments=[
                JudgeLineResult(
                    line_no=line_no,
                    category="COVERED",
                    clause_id=clause,
                    line_quote=extracted.invoice.line_items[line_no - 1].description.quote,
                    clause_quote=rag.by_id[clause].text[:40],
                )
            ]
        )

    fake = FakeOpenAI({"JudgeResponse": judge_resp})
    client = LlmClient(
        mode="live",
        cache=LlmCache(tmp_path / "c.sqlite"),
        call_log=CallLog(),
        openai_client=fake,
    )
    j5, supplied5, pools5 = judge_claim(
        extracted, config=Config.RAG, client=client, rag=rag, retrieval_pools=pools
    )
    j2, supplied2, pools2 = judge_claim(
        extracted, config=Config.RAG_TOP2, client=client, rag=rag, retrieval_pools=pools
    )
    assert pools5 == pools2 == pools
    for line_no in pools:
        assert supplied5[line_no] == pools[line_no][:5]
        assert supplied2[line_no] == pools[line_no][:2]
    assert len(j5) == 2 and len(j2) == 2


def test_baseline_empty_judgments(tmp_path):
    docs = load_claim(SAMPLE)
    fake = FakeOpenAI({"BaselineResponse": BaselineResponse(findings=[])})
    client = LlmClient(
        mode="live",
        cache=LlmCache(tmp_path / "c.sqlite"),
        call_log=CallLog(),
        openai_client=fake,
    )
    result = run_baseline(docs, client)
    assert result.config == Config.BASELINE
    assert result.judgments == []
    assert result.label == Label.NO_ISSUES_DETECTED
    assert client.call_log.rows[0]["stage"] == "baseline"


def test_baseline_label_needs_review_on_findings():
    from claimcheck.llm.baseline import baseline_label
    from claimcheck.schemas import FaultType, Finding

    label = baseline_label(
        findings=[
            Finding(fault_type=FaultType.MISSING_FIELD, message="missing", evidence=[])
        ],
        unverified_fields=[],
        errors=[],
    )
    assert label == Label.NEEDS_REVIEW


def test_run_pipeline_config_writes_compatible_shapes(tmp_path):
    docs = load_claim(SAMPLE, claim_id="sample_claim")
    extracted = _sample_extracted()
    rag = RulebookRAG.from_rulebook(RULEBOOK, in_memory=True)
    pools = retrieve_for_claim(extracted, rag)

    def judge_resp(kwargs):
        content = kwargs["messages"][1]["content"]
        line_no = 2 if "line_no: 2" in content else 1
        clause = pools[line_no][0]
        return JudgeResponse(
            judgments=[
                JudgeLineResult(
                    line_no=line_no,
                    category="COVERED",
                    clause_id=clause,
                    line_quote=extracted.invoice.line_items[line_no - 1].description.quote,
                    clause_quote=rag.by_id[clause].text[:60],
                )
            ]
        )

    fake = FakeOpenAI(
        {
            "ExtractedClaim": extracted,
            "JudgeResponse": judge_resp,
            "BaselineResponse": BaselineResponse(findings=[]),
        }
    )
    client = LlmClient(
        mode="live",
        cache=LlmCache(tmp_path / "c.sqlite"),
        call_log=CallLog(),
        openai_client=fake,
    )
    result, out_pools = run_pipeline_config(
        docs,
        Config.RAG,
        client,
        extracted=extracted,
        unverified_fields=[],
        check_findings=[],
        rag=rag,
        retrieval_pools=pools,
    )
    assert result.config == Config.RAG
    assert len(result.judgments) == 2
    assert out_pools is not None
    rows = [retrieval_row(docs.claim_id, ln, ids) for ln, ids in sorted(out_pools.items())]
    write_retrieval_rows(rows, split="dev", root=tmp_path)
    write_llm_calls(client.call_log.rows, split="dev", root=tmp_path)
    assert (tmp_path / "dev" / "retrieval.jsonl").exists()
    assert (tmp_path / "dev" / "llm_calls.jsonl").exists()


def test_baseline_ignores_pipeline_checks(tmp_path):
    from claimcheck.schemas import FaultType, Finding

    docs = load_claim(SAMPLE)
    fake = FakeOpenAI({"BaselineResponse": BaselineResponse(findings=[])})
    client = LlmClient(
        mode="live",
        cache=LlmCache(tmp_path / "c.sqlite"),
        call_log=CallLog(),
        openai_client=fake,
    )
    result, pools = run_pipeline_config(
        docs,
        Config.BASELINE,
        client,
        extracted=_sample_extracted(),
        unverified_fields=["plan.limits.0.limit"],
        check_findings=[
            Finding(fault_type=FaultType.MISSING_FIELD, message="from the checks", evidence=[])
        ],
        extraction_errors=["extraction failed: boom"],
    )
    assert pools is None
    assert result.config == Config.BASELINE
    assert result.findings == []
    assert result.unverified_fields == []
    assert result.errors == []
    assert result.label == Label.NO_ISSUES_DETECTED


def test_baseline_prompt_holds_the_rulebook(tmp_path):
    docs = load_claim(SAMPLE)
    fake = FakeOpenAI({"BaselineResponse": BaselineResponse(findings=[])})
    client = LlmClient(
        mode="live",
        cache=LlmCache(tmp_path / "c.sqlite"),
        call_log=CallLog(),
        openai_client=fake,
    )
    run_baseline(docs, client)
    user = fake._completions.calls[0]["messages"][1]["content"]
    rulebook = RULEBOOK.read_text(encoding="utf-8")
    assert "=== BEGIN RULEBOOK (data) ===\n" + rulebook + "\n=== END RULEBOOK ===" in user
    assert user.index("=== END PLAN_SCHEDULE ===") < user.index("=== BEGIN RULEBOOK (data) ===")
