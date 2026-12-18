# Role 4: integration and delivery runbook

## Independent workstreams

1. **Evidence UI** — `app/streamlit_app.py`. Read-only result explorer with findings, quotes, judgments, errors, configuration counts and metrics. It never reads claim documents or ground truth.
2. **Blind audit** — `claimcheck/evaluation/blind_audit.py`. Builds a CSV reviewer worksheet from result evidence only. Test-split audit is blocked until `docs/settings_freeze.yaml` explicitly records approval.
3. **Run orchestration and output QA** — `scripts/run_configs.py` is a guarded runner scaffold; `scripts/validate_outputs.py` validates the output contract. The runner intentionally stops while `pipeline.run_claim` is a stub.
4. **Experiment freeze** — copy `docs/settings_freeze_template.yaml` to `docs/settings_freeze.yaml`; complete model, prompt hashes, retrieval, runtime, repo SHA and approvers. Keep approval false until signed off.

## Commands

```bash
# Install dependencies from the project root
pip install -r requirements.txt

# Dashboard
streamlit run app/streamlit_app.py

# Blind audit on development results only
python -m claimcheck.evaluation.blind_audit --split dev --sample-size 50 --seed 5250

# Validate dev result artifacts
python -m scripts.validate_outputs --split dev

# Prepare the freeze record
cp docs/settings_freeze_template.yaml docs/settings_freeze.yaml
```

Only after all owners approve the freeze record:

```bash
# These flags are explicit safeguards; do not use before approval.
python -m scripts.run_configs --split test --allow-test-after-freeze
python -m scripts.validate_outputs --split test --allow-test-after-freeze
python -m claimcheck.evaluation.blind_audit --split test --freeze-file docs/settings_freeze.yaml
```

## Handoffs required before end-to-end execution

- **Role 1:** confirm claim folder count/IDs and output schema; confirm dev/test split boundaries.
- **Role 2:** deliver working extraction, judge/baseline, retrieval and pipeline interfaces; confirm model settings, prompts, caching and LLM telemetry.
- **Role 3:** confirm decision/citation/attack-pair behavior and any required attack-result file contract.
- **Role 4:** run the orchestration, validate every output file, produce audit worksheet, and present evidence/results in Streamlit.

## Safety boundaries

- Never inspect `data/answer_key/` for runtime or prompt work.
- Do not open `data/claims/test/` or execute test runs until settings are frozen and approved.
- Do not change `claimcheck/schemas.py` or shared config definitions without team agreement.
- Do not commit `.env`, credentials, cache secrets, or private keys.
- The Streamlit app and audit generator intentionally avoid answer files and ground-truth metadata.
