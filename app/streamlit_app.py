"""ClaimCheck read-only Streamlit evidence viewer and results dashboard.

Run from the ClaimCheck repository root:
    streamlit run app/streamlit_app.py

The app reads only results/<split>/*.jsonl. It deliberately does not read
claim documents, answers.jsonl, meta.jsonl, or answer-key directories.
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
RESULTS_ROOT = ROOT / "results"
CONFIG_FILES = {
    "baseline": "baseline.jsonl",
    "full_rulebook": "full_rulebook.jsonl",
    "rag": "rag.jsonl",
    "rag_top2": "rag_top2.jsonl",
}
AUX_FILES = ("extraction.jsonl", "retrieval.jsonl", "llm_calls.jsonl")
SPLITS = ("attacks", "dev", "test")


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    """Read JSONL safely; return an empty list when the artifact is absent."""
    if not path.is_file():
        return []
    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError as exc:
                st.error(f"Could not parse {path.name}, line {line_no}: {exc}")
                return []
            if isinstance(value, dict):
                records.append(value)
            else:
                st.error(f"{path.name}, line {line_no}: expected a JSON object.")
                return []
    return records


def as_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, indent=2)
    return str(value)


def summarize_config(config: str, records: list[dict[str, Any]]) -> dict[str, Any]:
    labels = [r.get("label") for r in records]
    findings = [f for r in records for f in (r.get("findings") or [])]
    judgments = [j for r in records for j in (r.get("judgments") or [])]
    valid = sum(j.get("citation_valid") is True for j in judgments)
    invalid = sum(j.get("citation_valid") is False for j in judgments)
    unclear = sum(j.get("category") == "UNCLEAR" for j in judgments)
    return {
        "Configuration": config,
        "Claims": len(records),
        "Needs review": labels.count("NEEDS_REVIEW"),
        "No issues detected": labels.count("NO_ISSUES_DETECTED"),
        "Findings": len(findings),
        "Coverage judgments": len(judgments),
        "Valid citations": valid,
        "Invalid citations": invalid,
        "UNCLEAR": unclear,
        "Claims with errors": sum(bool(r.get("errors")) for r in records),
    }


def metric_card(label: str, value: Any, help_text: str | None = None) -> None:
    st.metric(label, value, help=help_text)


st.set_page_config(page_title="ClaimCheck | App & Delivery", page_icon="🧾", layout="wide")
st.title("ClaimCheck")
st.caption("Evidence-grounded insurance claim review · Role 4 demo · Read-only results viewer")

with st.sidebar:
    st.header("Experiment")
    split = st.selectbox("Results split", SPLITS, index=0)
    st.caption(f"Reading from `results/{split}/`")
    if split == "test":
        st.warning(
            "Test results should only be generated and reviewed after the team approves "
            "the experiment freeze. This app only displays existing result files."
        )
    st.divider()
    st.caption("Privacy boundary")
    st.write("This viewer does not load answer keys or source claim folders.")

split_dir = RESULTS_ROOT / split
config_data = {
    config: read_jsonl(split_dir / filename)
    for config, filename in CONFIG_FILES.items()
}
available_configs = [name for name, rows in config_data.items() if rows]

if not split_dir.is_dir():
    st.error(f"Results folder not found: `{split_dir}`")
    st.stop()

if not available_configs:
    st.warning(f"No configuration outputs found in `{split_dir}`. Run the pipeline first.")
    st.stop()

tab_evidence, tab_results, tab_artifacts = st.tabs(
    ["Evidence review", "Results comparison", "Run artifacts"]
)

with tab_evidence:
    left, right = st.columns([1, 2])
    with left:
        selected_config = st.selectbox("Configuration", available_configs, key="evidence_config")
        records = config_data[selected_config]
        claim_ids = [str(r.get("claim_id", f"row-{i+1}")) for i, r in enumerate(records)]
        selected_claim = st.selectbox("Claim", claim_ids)
    record = next(
        r for i, r in enumerate(records)
        if str(r.get("claim_id", f"row-{i+1}")) == selected_claim
    )

    judgments = record.get("judgments") or []
    findings = record.get("findings") or []
    with right:
        a, b, c, d = st.columns(4)
        a.metric("Final decision", record.get("label", "Missing"))
        b.metric("Findings", len(findings))
        c.metric("Coverage judgments", len(judgments))
        d.metric("Unverified fields", len(record.get("unverified_fields") or []))

    st.subheader("Claim findings")
    if findings:
        for idx, finding in enumerate(findings, 1):
            title = f"{idx}. {finding.get('fault_type', 'Finding')} · line {finding.get('line_no') or '—'}"
            with st.expander(title, expanded=(idx == 1)):
                st.write(finding.get("message") or finding.get("description") or "No finding description.")
                evidence = finding.get("evidence") or []
                if evidence:
                    st.markdown("**Supporting source evidence**")
                    for ev in evidence:
                        st.markdown(
                            f"- **{ev.get('source', 'Source')}**: “{ev.get('quote', '')}”"
                        )
                else:
                    st.info("No supporting evidence was attached to this finding.")
    else:
        st.info("No deterministic findings were recorded for this claim.")

    st.subheader("Coverage judgments")
    if judgments:
        table_rows = []
        for j in judgments:
            table_rows.append({
                "Line": j.get("line_no"),
                "Invoice line": j.get("line_quote", ""),
                "Category": j.get("category", ""),
                "Clause ID": j.get("clause_id", ""),
                "Clause evidence": j.get("clause_quote", ""),
                "Citation valid": j.get("citation_valid"),
            })
        st.dataframe(pd.DataFrame(table_rows), use_container_width=True, hide_index=True)
        for idx, judgment in enumerate(judgments, 1):
            with st.expander(
                f"Line {judgment.get('line_no') or idx}: "
                f"{judgment.get('category', 'Unclassified')} · "
                f"{judgment.get('clause_id') or 'No clause cited'}"
            ):
                st.markdown("**Invoice evidence**")
                st.write(judgment.get("line_quote") or "No invoice quote recorded.")
                st.markdown("**Policy clause evidence**")
                st.write(judgment.get("clause_quote") or "No clause quote recorded.")
                st.markdown("**Citation validation**")
                if judgment.get("citation_valid") is True:
                    st.success("Citation passed automated validation.")
                elif judgment.get("citation_valid") is False:
                    st.error("Citation failed automated validation.")
                else:
                    st.warning("Citation validation status is missing.")
                if judgment.get("reason"):
                    st.markdown("**Reasoning**")
                    st.write(judgment["reason"])
    else:
        st.info("No coverage judgments recorded. This is expected for configurations without a coverage judge.")

    with st.expander("Extraction verification and pipeline errors"):
        st.markdown("**Unverified fields**")
        st.json(record.get("unverified_fields") or [])
        st.markdown("**Errors**")
        errors = record.get("errors") or []
        if errors:
            for error in errors:
                st.error(as_text(error))
        else:
            st.success("No pipeline errors recorded.")

with tab_results:
    st.subheader(f"Configuration comparison · {split}")
    summaries = [
        summarize_config(config, config_data[config])
        for config in CONFIG_FILES
        if config in available_configs
    ]
    summary_df = pd.DataFrame(summaries)
    st.dataframe(summary_df, use_container_width=True, hide_index=True)

    st.markdown("#### Decision distribution")
    decision_df = summary_df.set_index("Configuration")[["Needs review", "No issues detected"]]
    st.bar_chart(decision_df)

    st.markdown("#### Citation quality")
    citation_df = summary_df.set_index("Configuration")[["Valid citations", "Invalid citations", "UNCLEAR"]]
    st.bar_chart(citation_df)

    st.caption(
        "These are descriptive counts from the selected split. A NEEDS_REVIEW label alone "
        "does not prove that the injected fault was correctly identified."
    )

    st.markdown("#### Findings by type")
    for config in available_configs:
        all_findings = [
            finding
            for claim in config_data[config]
            for finding in (claim.get("findings") or [])
        ]
        counts = Counter(f.get("fault_type", "unknown") for f in all_findings)
        with st.expander(f"{config}: {len(all_findings)} findings"):
            if counts:
                st.dataframe(
                    pd.DataFrame(
                        [{"Finding type": key, "Count": value} for key, value in sorted(counts.items())]
                    ),
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                st.write("No findings.")

with tab_artifacts:
    st.subheader("Pipeline run artifacts")
    for filename in AUX_FILES:
        artifact_path = split_dir / filename
        with st.expander(f"{filename} · {'available' if artifact_path.exists() else 'not found'}"):
            artifact_rows = read_jsonl(artifact_path)
            st.caption(f"{len(artifact_rows)} rows")
            if artifact_rows:
                st.dataframe(pd.DataFrame(artifact_rows), use_container_width=True, hide_index=True)
            else:
                st.info("No rows to display.")

    st.markdown("#### Output file inventory")
    inventory = []
    for filename in list(CONFIG_FILES.values()) + list(AUX_FILES):
        path = split_dir / filename
        inventory.append({
            "File": filename,
            "Present": path.exists(),
            "Rows": len(read_jsonl(path)) if path.exists() else 0,
        })
    st.dataframe(pd.DataFrame(inventory), use_container_width=True, hide_index=True)

st.divider()
st.caption(
    "ClaimCheck is a decision-support tool. NEEDS_REVIEW means human review is required; "
    "NO_ISSUES_DETECTED is not an insurance approval."
)
