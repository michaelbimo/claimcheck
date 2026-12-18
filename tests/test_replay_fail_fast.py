"""Replay cache misses must abort the run, not write silent empty outputs."""

import pytest

from claimcheck.io import load_claim, save_claim
from claimcheck.llm.cache import LlmCache
from claimcheck.llm.client import CallLog, LlmClient, ReplayCacheMiss
from claimcheck.pipeline import extract_and_check
from pathlib import Path
from scripts import run_configs as run_configs_mod

SAMPLE = Path(__file__).resolve().parents[1] / "data" / "sample_claim"


def test_extract_and_check_propagates_replay_miss(tmp_path):
    docs = load_claim(SAMPLE, claim_id="dev_0001")
    client = LlmClient(
        mode="replay",
        cache=LlmCache(tmp_path / "empty.sqlite"),
        call_log=CallLog(),
    )
    with pytest.raises(ReplayCacheMiss):
        extract_and_check(docs, client)


def test_run_split_aborts_on_replay_miss(tmp_path, monkeypatch):
    claims_root = tmp_path / "data" / "claims" / "dev"
    claims_root.mkdir(parents=True)
    docs = load_claim(SAMPLE, claim_id="dev_0001")
    save_claim(docs, claims_root)

    client = LlmClient(
        mode="replay",
        cache=LlmCache(tmp_path / "empty.sqlite"),
        call_log=CallLog(),
    )
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(run_configs_mod, "LlmClient", lambda: client)
    monkeypatch.setattr(
        run_configs_mod,
        "RulebookRAG",
        type(
            "R",
            (),
            {
                "from_rulebook": staticmethod(
                    lambda **kw: __import__(
                        "claimcheck.llm.rag", fromlist=["RulebookRAG"]
                    ).RulebookRAG.from_rulebook(in_memory=True)
                )
            },
        ),
    )

    with pytest.raises(SystemExit, match="Replay cache miss"):
        run_configs_mod.run_split("dev", results_root=tmp_path / "results")
