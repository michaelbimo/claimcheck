"""SQLite replay cache for LLM calls.

Path: cache/llm_cache.sqlite (committed so replay mode works without an API key).
Key = sha256 of model + messages + response schema name/JSON.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

DEFAULT_CACHE_PATH = Path(__file__).resolve().parents[2] / "cache" / "llm_cache.sqlite"


@dataclass
class CacheEntry:
    response_json: str
    input_tokens: int
    output_tokens: int
    latency_s: float
    model: str


def make_cache_key(
    *,
    model: str,
    messages: list[dict[str, Any]],
    schema_name: str,
    schema_json: str,
    temperature: float | None = None,
) -> str:
    payload = {
        "model": model,
        "messages": messages,
        "schema_name": schema_name,
        "schema_json": schema_json,
    }
    # Part of the key, so answers made at another temperature are not reused.
    if temperature is not None:
        payload["temperature"] = temperature
    blob = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


class LlmCache:
    """Persistent SQLite cache for structured LLM responses (thread-safe)."""

    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path) if path else DEFAULT_CACHE_PATH
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(str(self.path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_db()

    def _init_db(self) -> None:
        with self._lock:
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS llm_cache (
                    cache_key TEXT PRIMARY KEY,
                    model TEXT NOT NULL,
                    response_json TEXT NOT NULL,
                    input_tokens INTEGER NOT NULL,
                    output_tokens INTEGER NOT NULL,
                    latency_s REAL NOT NULL
                )
                """
            )
            self._conn.commit()

    def get(self, cache_key: str) -> Optional[CacheEntry]:
        with self._lock:
            row = self._conn.execute(
                "SELECT model, response_json, input_tokens, output_tokens, latency_s "
                "FROM llm_cache WHERE cache_key = ?",
                (cache_key,),
            ).fetchone()
        if row is None:
            return None
        return CacheEntry(
            response_json=row["response_json"],
            input_tokens=int(row["input_tokens"]),
            output_tokens=int(row["output_tokens"]),
            latency_s=float(row["latency_s"]),
            model=row["model"],
        )

    def put(
        self,
        cache_key: str,
        *,
        model: str,
        response_json: str,
        input_tokens: int,
        output_tokens: int,
        latency_s: float,
    ) -> None:
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO llm_cache
                    (cache_key, model, response_json, input_tokens, output_tokens, latency_s)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(cache_key) DO UPDATE SET
                    model=excluded.model,
                    response_json=excluded.response_json,
                    input_tokens=excluded.input_tokens,
                    output_tokens=excluded.output_tokens,
                    latency_s=excluded.latency_s
                """,
                (cache_key, model, response_json, input_tokens, output_tokens, latency_s),
            )
            self._conn.commit()

    def close(self) -> None:
        with self._lock:
            self._conn.close()
