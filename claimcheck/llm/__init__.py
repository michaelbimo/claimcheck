"""LLM stages, rulebook loading, and RAG retrieval."""

from claimcheck.llm.baseline import run_baseline
from claimcheck.llm.client import CallLog, LlmClient, ReplayCacheMiss
from claimcheck.llm.extract import extract_claim
from claimcheck.llm.judge import judge_claim, retrieve_for_claim
from claimcheck.llm.rag import RulebookRAG, default_rag, judge_k_for_config
from claimcheck.llm.rulebook import (
    Clause,
    load_reading_rules,
    load_rulebook,
    parse_rulebook_text,
    reading_rules_prompt_block,
)

__all__ = [
    "CallLog",
    "Clause",
    "LlmClient",
    "ReplayCacheMiss",
    "RulebookRAG",
    "default_rag",
    "extract_claim",
    "judge_claim",
    "judge_k_for_config",
    "load_reading_rules",
    "load_rulebook",
    "parse_rulebook_text",
    "reading_rules_prompt_block",
    "retrieve_for_claim",
    "run_baseline",
]
