"""run_configs writes all seven result files with a mocked LLM."""

import json
import shutil
from pathlib import Path

from claimcheck.io import load_claim, save_claim
from claimcheck.llm.baseline import BaselineResponse
from claimcheck.llm.cache import LlmCache
from claimcheck.llm.client import CallLog, LlmClient
from claimcheck.llm.judge import JudgeLineResult, JudgeResponse
from claimcheck.schemas import Config
from claimcheck.llm.rag import RulebookRAG
from scripts import run_configs as run_configs_mod
from tests.test_llm_stages import FakeOpenAI, _sample_extracted

SAMPLE = Path(__file__).resolve().parents[1] / "data" / "sample_claim"
RULEBOOK = Path(__file__).resolve().parents[1] / "data" / "rulebook" / "gold_2026.txt"


def test_run_split_writes_all_output_files(tmp_path, monkeypatch):
    claims_root = tmp_path / "data" / "claims" / "dev"
    claims_root.mkdir(parents=True)
    docs = load_claim(SAMPLE, claim_id="dev_0001")
    save_claim(docs, claims_root)

    extracted = _sample_extracted()
    extracted = extracted.model_copy(update={"claim_id": "dev_0001"})
    rag = RulebookRAG.from_rulebook(RULEBOOK, in_memory=True)

    # Precompute pools so scripted judge can cite real ids.
    from claimcheck.llm.judge import retrieve_for_claim

    pools = retrieve_for_claim(extracted, rag)

    def judge_resp(kwargs):
        content = kwargs["messages"][1]["content"]
        line_no = 2 if "line_no: 2" in content else 1
        # Only two lines in sample extracted helper
        if line_no not in pools:
            line_no = sorted(pools)[0]
        clause = pools[line_no][0]
        item = next(i for i in extracted.invoice.line_items if i.line_no == line_no)
        return JudgeResponse(
            judgments=[
                JudgeLineResult(
                    line_no=line_no,
                    category="COVERED",
                    clause_id=clause,
                    line_quote=item.description.quote,
                    clause_quote=rag.by_id[clause].text[:50],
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
        cache=LlmCache(tmp_path / "cache.sqlite"),
        call_log=CallLog(),
        openai_client=fake,
    )

    monkeypatch.chdir(tmp_path)
    # Copy rulebook so default paths still work if needed
    rb = tmp_path / "data" / "rulebook"
    rb.mkdir(parents=True)
    shutil.copy(RULEBOOK, rb / "gold_2026.txt")

    monkeypatch.setattr(run_configs_mod, "LlmClient", lambda: client)
    monkeypatch.setattr(
        run_configs_mod,
        "RulebookRAG",
        type("R", (), {"from_rulebook": staticmethod(lambda **kw: rag)}),
    )

    out = run_configs_mod.run_split("dev", results_root=tmp_path / "results")
    for name in (
        "baseline.jsonl",
        "full_rulebook.jsonl",
        "rag.jsonl",
        "rag_top2.jsonl",
        "extraction.jsonl",
        "retrieval.jsonl",
        "llm_calls.jsonl",
    ):
        path = out / name
        assert path.exists(), name
        assert path.read_text(encoding="utf-8").strip()

    retrieval = [
        json.loads(line)
        for line in (out / "retrieval.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert retrieval
    assert all(len(row["clause_ids"]) >= 5 for row in retrieval)

    rag_row = json.loads((out / "rag.jsonl").read_text(encoding="utf-8").splitlines()[0])
    top2_row = json.loads((out / "rag_top2.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert rag_row["config"] == Config.RAG.value
    assert top2_row["config"] == Config.RAG_TOP2.value

    calls = [
        json.loads(line)
        for line in (out / "llm_calls.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert calls, "llm_calls.jsonl must be non-empty after a successful run"
    assert any(c.get("config") == "pipeline" for c in calls)
    assert any(c.get("stage") == "baseline" for c in calls)
    assert any(c.get("stage") == "judge" for c in calls)


def test_run_split_workers_keep_claim_order(tmp_path, monkeypatch):
    claims_root = tmp_path / "data" / "claims" / "dev"
    claims_root.mkdir(parents=True)
    first = load_claim(SAMPLE, claim_id="dev_0001")
    second = first.model_copy(update={"claim_id": "dev_0002"})
    save_claim(first, claims_root)
    save_claim(second, claims_root)

    extracted = _sample_extracted().model_copy(update={"claim_id": "dev_0001"})
    rag = RulebookRAG.from_rulebook(RULEBOOK, in_memory=True)
    from claimcheck.llm.judge import retrieve_for_claim

    pools = retrieve_for_claim(extracted, rag)

    def judge_resp(kwargs):
        content = kwargs["messages"][1]["content"]
        line_no = 2 if "line_no: 2" in content else 1
        if line_no not in pools:
            line_no = sorted(pools)[0]
        clause = pools[line_no][0]
        item = next(i for i in extracted.invoice.line_items if i.line_no == line_no)
        return JudgeResponse(
            judgments=[
                JudgeLineResult(
                    line_no=line_no,
                    category="COVERED",
                    clause_id=clause,
                    line_quote=item.description.quote,
                    clause_quote=rag.by_id[clause].text[:50],
                )
            ]
        )

    client = LlmClient(
        mode="live",
        cache=LlmCache(tmp_path / "cache.sqlite"),
        call_log=CallLog(),
        openai_client=FakeOpenAI(
            {
                "ExtractedClaim": extracted,
                "JudgeResponse": judge_resp,
                "BaselineResponse": BaselineResponse(findings=[]),
            }
        ),
    )
    monkeypatch.chdir(tmp_path)
    rb = tmp_path / "data" / "rulebook"
    rb.mkdir(parents=True)
    shutil.copy(RULEBOOK, rb / "gold_2026.txt")
    monkeypatch.setattr(run_configs_mod, "LlmClient", lambda: client)
    monkeypatch.setattr(
        run_configs_mod,
        "RulebookRAG",
        type("R", (), {"from_rulebook": staticmethod(lambda **kw: rag)}),
    )

    out = run_configs_mod.run_split(
        "dev", results_root=tmp_path / "results", workers=4
    )
    ids = [
        json.loads(line)["claim_id"]
        for line in (out / "baseline.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert ids == ["dev_0001", "dev_0002"]
