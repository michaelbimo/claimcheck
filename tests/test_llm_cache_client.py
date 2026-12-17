"""Replay cache and LLM client logging (no live API)."""

import json

import pytest
from pydantic import BaseModel

from claimcheck.llm.cache import LlmCache, make_cache_key
from claimcheck.llm.client import CallLog, LlmClient, ReplayCacheMiss


class Tiny(BaseModel):
    value: str


class FakeMessage:
    def __init__(self, parsed):
        self.parsed = parsed
        self.content = parsed.model_dump_json()
        self.refusal = None


class FakeChoice:
    def __init__(self, parsed):
        self.message = FakeMessage(parsed)


class FakeUsage:
    prompt_tokens = 11
    completion_tokens = 7


class FakeCompletion:
    def __init__(self, parsed):
        self.choices = [FakeChoice(parsed)]
        self.usage = FakeUsage()


class FakeCompletions:
    def __init__(self):
        self.calls = 0

    def parse(self, **kwargs):
        self.calls += 1
        return FakeCompletion(Tiny(value="ok"))


class FakeBeta:
    def __init__(self):
        self.chat = type("C", (), {"completions": FakeCompletions()})()


class FakeOpenAI:
    def __init__(self):
        self.beta = FakeBeta()


def test_cache_round_trip(tmp_path):
    cache = LlmCache(tmp_path / "llm_cache.sqlite")
    key = make_cache_key(
        model="m",
        messages=[{"role": "user", "content": "hi"}],
        schema_name="Tiny",
        schema_json="{}",
    )
    cache.put(
        key,
        model="m",
        response_json='{"value":"cached"}',
        input_tokens=3,
        output_tokens=2,
        latency_s=0.5,
    )
    hit = cache.get(key)
    assert hit is not None
    assert hit.response_json == '{"value":"cached"}'
    assert hit.latency_s == 0.5


def test_replay_miss_raises(tmp_path):
    client = LlmClient(
        mode="replay",
        cache=LlmCache(tmp_path / "c.sqlite"),
        call_log=CallLog(),
        openai_client=FakeOpenAI(),
    )
    with pytest.raises(ReplayCacheMiss):
        client.complete_structured(
            messages=[{"role": "user", "content": "x"}],
            response_model=Tiny,
            claim_id="dev_0001",
            config="pipeline",
            stage="extraction",
        )


def test_live_writes_cache_and_replay_hits(tmp_path):
    cache_path = tmp_path / "c.sqlite"
    fake = FakeOpenAI()
    live = LlmClient(
        mode="live",
        model="test-model",
        cache=LlmCache(cache_path),
        call_log=CallLog(),
        openai_client=fake,
    )
    out = live.complete_structured(
        messages=[{"role": "user", "content": "x"}],
        response_model=Tiny,
        claim_id="dev_0001",
        config="pipeline",
        stage="extraction",
    )
    assert out.value == "ok"
    assert fake.beta.chat.completions.calls == 1
    assert live.call_log.rows[0]["cached"] is False
    assert live.call_log.rows[0]["input_tokens"] == 11

    replay = LlmClient(
        mode="replay",
        model="test-model",
        cache=LlmCache(cache_path),
        call_log=CallLog(),
        openai_client=FakeOpenAI(),
    )
    out2 = replay.complete_structured(
        messages=[{"role": "user", "content": "x"}],
        response_model=Tiny,
        claim_id="dev_0001",
        config="pipeline",
        stage="extraction",
    )
    assert out2.value == "ok"
    assert replay.call_log.rows[0]["cached"] is True
    # Replay preserves recorded latency
    assert replay.call_log.rows[0]["latency_s"] == live.call_log.rows[0]["latency_s"]


def test_cache_key_depends_on_temperature():
    same = dict(
        model="m",
        messages=[{"role": "user", "content": "hi"}],
        schema_name="Tiny",
        schema_json="{}",
    )
    assert make_cache_key(**same, temperature=0.0) != make_cache_key(**same, temperature=1.0)
    assert make_cache_key(**same, temperature=0.0) != make_cache_key(**same)
    assert make_cache_key(**same, temperature=0.0) == make_cache_key(**same, temperature=0.0)
