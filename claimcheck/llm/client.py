"""OpenAI structured-output client with SQLite replay cache.

CLAIMCHECK_MODE=replay  -> cache only; miss raises (no API key needed)
CLAIMCHECK_MODE=live    -> call API and upsert cache
"""

from __future__ import annotations

import json
import os
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Optional, Type, TypeVar

from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel, ValidationError

from claimcheck.llm.cache import LlmCache, make_cache_key
from claimcheck.results_io import LlmCallRow

# Always load the repo-root .env (not whatever the process cwd happens to be).
_REPO_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(_REPO_ROOT / ".env")

T = TypeVar("T", bound=BaseModel)

DEFAULT_MODEL = "gpt-4o-mini"
TEMPERATURE = 0.0  # fixed, so a run varies as little as possible
DEFAULT_TIMEOUT_S = 90.0
DEFAULT_MAX_RETRIES = 4


class ReplayCacheMiss(RuntimeError):
    """Raised in replay mode when the cache has no entry for this call."""


@dataclass
class CallLog:
    """Thread-safe in-memory llm_calls.jsonl rows for one pipeline run."""

    rows: list[dict] = field(default_factory=list)
    _lock: threading.Lock = field(
        default_factory=threading.Lock, init=False, repr=False, compare=False
    )

    def add(
        self,
        *,
        claim_id: str,
        config: str,
        input_tokens: int,
        output_tokens: int,
        latency_s: float,
        stage: str | None = None,
        model: str | None = None,
        cached: bool | None = None,
    ) -> None:
        row = LlmCallRow(
            claim_id=claim_id,
            config=config,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_s=latency_s,
            stage=stage,
            model=model,
            cached=cached,
        )
        dumped = row.model_dump(mode="json", exclude_none=True)
        with self._lock:
            self.rows.append(dumped)

    def clear(self) -> None:
        with self._lock:
            self.rows.clear()


def claimcheck_mode() -> str:
    return os.getenv("CLAIMCHECK_MODE", "replay").strip().lower() or "replay"


def resolve_model(explicit: str | None = None) -> str:
    return (explicit or os.getenv("OPENAI_MODEL") or DEFAULT_MODEL).strip()


def resolve_api_key() -> str:
    """Return OPENAI_API_KEY from the environment / .env, or ''."""
    return (os.getenv("OPENAI_API_KEY") or "").strip()


def api_key_looks_invalid(key: str | None = None) -> str | None:
    """Return a short reason if the key is missing or still a placeholder."""
    key = (key if key is not None else resolve_api_key()).strip()
    if not key:
        return "OPENAI_API_KEY is empty"
    upper = key.upper()
    if "YOUR" in upper or "PASTE" in upper or key.endswith("_HERE"):
        return (
            "OPENAI_API_KEY looks like a placeholder (e.g. sk-YOUR_..._HERE). "
            "Put your real key in the repo .env and unset any old shell export: "
            "unset OPENAI_API_KEY"
        )
    if not key.startswith("sk-"):
        return "OPENAI_API_KEY does not look like an OpenAI key (expected sk-...)"
    return None


class LlmClient:
    """Structured chat completions with cache + call logging."""

    def __init__(
        self,
        *,
        model: str | None = None,
        mode: str | None = None,
        cache: LlmCache | None = None,
        call_log: CallLog | None = None,
        openai_client: Any = None,
    ) -> None:
        self.model = resolve_model(model)
        self.mode = (mode or claimcheck_mode()).lower()
        if self.mode not in {"replay", "live"}:
            raise ValueError(f"CLAIMCHECK_MODE must be replay or live, got {self.mode!r}")
        self.cache = cache if cache is not None else LlmCache()
        self.call_log = call_log if call_log is not None else CallLog()
        self._openai = openai_client  # lazy or injected for tests
        self._openai_lock = threading.Lock()

    def _get_openai(self) -> Any:
        if self._openai is not None:
            return self._openai
        with self._openai_lock:
            if self._openai is not None:
                return self._openai
            from openai import OpenAI

            # Prefer the current env (after .env load). Do not reuse a stale key.
            api_key = resolve_api_key()
            bad = api_key_looks_invalid(api_key)
            if bad:
                raise RuntimeError(bad + f" (see {_REPO_ROOT / '.env'})")
            self._openai = OpenAI(
                api_key=api_key,
                timeout=DEFAULT_TIMEOUT_S,
                max_retries=DEFAULT_MAX_RETRIES,
            )
            return self._openai

    def complete_structured(
        self,
        *,
        messages: list[dict[str, Any]],
        response_model: Type[T],
        claim_id: str,
        config: str,
        stage: str,
        schema_name: str | None = None,
    ) -> T:
        """Return a parsed Pydantic model; one retry on validation failure."""
        name = schema_name or response_model.__name__
        schema_json = json.dumps(response_model.model_json_schema(), sort_keys=True)
        last_error: Exception | None = None

        for attempt in range(2):
            try:
                return self._complete_once(
                    messages=messages,
                    response_model=response_model,
                    claim_id=claim_id,
                    config=config,
                    stage=stage,
                    schema_name=name,
                    schema_json=schema_json,
                    attempt=attempt,
                )
            except (ValidationError, json.JSONDecodeError, ValueError) as exc:
                last_error = exc
                if attempt == 0:
                    messages = list(messages) + [
                        {
                            "role": "user",
                            "content": (
                                "Your previous reply was invalid JSON for the schema. "
                                f"Error: {exc}. Reply again with valid structured output only."
                            ),
                        }
                    ]
                    continue
                raise
        assert last_error is not None
        raise last_error

    def _complete_once(
        self,
        *,
        messages: list[dict[str, Any]],
        response_model: Type[T],
        claim_id: str,
        config: str,
        stage: str,
        schema_name: str,
        schema_json: str,
        attempt: int,
    ) -> T:
        key = make_cache_key(
            model=self.model,
            messages=messages,
            schema_name=schema_name,
            schema_json=schema_json,
            temperature=TEMPERATURE,
        )
        cached = self.cache.get(key)
        if cached is not None:
            parsed = response_model.model_validate_json(cached.response_json)
            self.call_log.add(
                claim_id=claim_id,
                config=config,
                input_tokens=cached.input_tokens,
                output_tokens=cached.output_tokens,
                latency_s=cached.latency_s,
                stage=stage,
                model=cached.model or self.model,
                cached=True,
            )
            return parsed

        if self.mode == "replay":
            raise ReplayCacheMiss(
                f"cache miss in replay mode for claim_id={claim_id!r} "
                f"stage={stage!r} schema={schema_name!r} (attempt {attempt})"
            )

        bad = api_key_looks_invalid()
        if bad:
            raise RuntimeError(bad)

        client = self._get_openai()
        t0 = time.perf_counter()
        # openai>=1.40: beta.chat.completions.parse or responses.parse
        completion = client.beta.chat.completions.parse(
            model=self.model,
            messages=messages,
            response_format=response_model,
            temperature=TEMPERATURE,
        )
        latency_s = time.perf_counter() - t0
        usage = getattr(completion, "usage", None)
        input_tokens = int(getattr(usage, "prompt_tokens", 0) or 0)
        output_tokens = int(getattr(usage, "completion_tokens", 0) or 0)
        message = completion.choices[0].message
        if getattr(message, "refusal", None):
            raise ValueError(f"model refused: {message.refusal}")
        parsed = message.parsed
        if parsed is None:
            # Fall back to raw content
            content = message.content or "{}"
            parsed = response_model.model_validate_json(content)
        response_json = parsed.model_dump_json()
        self.cache.put(
            key,
            model=self.model,
            response_json=response_json,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_s=latency_s,
        )
        self.call_log.add(
            claim_id=claim_id,
            config=config,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_s=latency_s,
            stage=stage,
            model=self.model,
            cached=False,
        )
        return parsed
