"""Read-only ClaimCheck evidence and results viewer.

Run from repository root:
    streamlit run app/streamlit_app.py
This app never loads answers.jsonl, meta.jsonl, or data/answer_key/.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
SPLITS = ("dev", "test")
CONFIG_FILES = {
    "baseline": "baseline.jsonl",
    "full_rulebook": "full_rulebook.jsonl",
    "rag": "rag.jsonl",
    "rag_top2": "rag_top2.jsonl",
}


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            st.error(f"Invalid JSON in {path.name}, line {line_no}: {exc}")
            return []
    return rows


def read_json(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        st.error(f"Invalid JSON in {path.name}: {exc}")
        return None


def safe_split_path(split: str) -> Path:
    if split not in SPLITS:
        raise ValueError("Unsupported split")
    return RESULTS / split


st.set_page_config(page_title="ClaimCheck | Evidence Review", layout="wide")
st.title("ClaimCheck")
st.caption("Evidence review and experiment results · Read-only · No answer-key access")

split = st.sidebar.selectbox("Results split", SPLITS, index=0)
if split == "test":
    st.sidebar.warning(
        "Test results are shown only if the experiment freeze has been approved. "
        "This viewer does not open test claim documents or answer keys."
    )

base = safe_split_path(split)
tabs = st.tabs(["Evidence Review", "Results", "Run Artifacts"])

with tabs[0]:
    config = st.selectbox("Configuration", list(CONFIG_FILES), key="evidence_config")
    rows = read_jsonl(base / CONFIG_FILES[config])
    if not rows:
        st.info(f"No rows found: results/{split}/{CONFIG_FILES[config]}")
    else:
        ids = [str(r.get("claim_id", f"row-{i+1}")) for i, r in enumerate(rows)]
        selected_id = st.selectbox("Claim", ids)
        row = next(r for r in rows if str(r.get("claim_id")) == selected_id)
        c1, c2, c3 = st.columns(3)
        c1.metric("Decision", row.get("label", "Unknown"))
        c2.metric("Findings", len(row.get("findings", [])))
        c3.metric("Coverage judgments", len(row.get("judgments", [])))

        st.subheader("Findings")
        findings = row.get("findings", [])
        if findings:
            for idx, finding in enumerate(findings, 1):
                with st.expander(
                    f"{idx}. {finding.get('fault_type', 'Finding')} "
                    f"· line {finding.get('line_no') or '—'}",
                    expanded=True,
                ):
                    st.write(finding.get("message", ""))
                    evidence = finding.get("evidence", [])
                    if evidence:
                        st.markdown("**Supporting evidence**")
                        for ev in evidence:
                            st.markdown(f"- `{ev.get('source', 'unknown')}`: “{ev.get('quote', '')}”")
                    else:
                        st.warning("No evidence attached.")
        else:
            st.write("No deterministic findings recorded.")

        st.subheader("Coverage judgments")
        judgments = row.get("judgments", [])
        if judgments:
            st.dataframe(
                [{
                    "Line": j.get("line_no"),
                    "Category": j.get("category"),
                    "Clause": j.get("clause_id"),
                    "Citation valid": j.get("citation_valid", False),
                    "Invoice quote": j.get("line_quote", ""),
                    "Clause quote": j.get("clause_quote", ""),
                } for j in judgments],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.write("No coverage judgments recorded (expected for baseline).")

        st.subheader("Verification and errors")
        st.write("Unverified fields", row.get("unverified_fields", []))
        errors = row.get("errors", [])
        if errors:
            for error in errors:
                st.error(error)
        else:
            st.success("No pipeline errors recorded.")

with tabs[1]:
    st.subheader(f"Results summary · {split}")
    summary = []
    for config_name, filename in CONFIG_FILES.items():
        data = read_jsonl(base / filename)
        labels = [r.get("label") for r in data]
        summary.append({
            "Configuration": config_name,
            "Rows": len(data),
            "Needs review": labels.count("NEEDS_REVIEW"),
            "No issues detected": labels.count("NO_ISSUES_DETECTED"),
            "Errors": sum(bool(r.get("errors")) for r in data),
        })
    st.dataframe(summary, use_container_width=True, hide_index=True)
    metrics = read_json(base / "metrics.json")
    if metrics:
        st.subheader("Computed metrics")
        st.json(metrics)
    else:
        st.info("metrics.json not found. Run scripts.compute_metrics after all required output files exist.")

with tabs[2]:
    st.subheader("Pipeline artifacts")
    for filename in ("extraction.jsonl", "retrieval.jsonl", "llm_calls.jsonl"):
        path = base / filename
        with st.expander(f"{filename} · {'present' if path.exists() else 'missing'}"):
            data = read_jsonl(path)
            st.caption(f"{len(data)} rows")
            if data:
                st.dataframe(data[:500], use_container_width=True, hide_index=True)
    st.caption(
        "This application reads only result artifacts. It does not read claim folders, "
        "answers.jsonl, meta.jsonl, or data/answer_key/."
    )
