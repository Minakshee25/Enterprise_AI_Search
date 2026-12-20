# Foundation evaluation suite v0.1

A 50-case **development/regression** set for the current LangGraph workflow. It is not a held-out benchmark. No chatbot code is changed.

## Setup

Copy `evaluations/` into `backend/`. Start the existing Ollama, Milvus and Redis services. Run from `backend/` with your existing virtual environment and `.env`.

```powershell
python -m evaluations.run_evals --list
python -m evaluations.run_evals --case S03 --case R03 --label smoke
python -m app.retrieval.test_search "What is the standard accidental-damage excess?"
```

Check that the indexed document is the five-page fictional Northstar `sample_motor_insurance_policy.pdf` and that it contains the GBP 350 standard excess. If the same PDF was indexed under another filename, use `--policy-filename "your_actual_filename.pdf"`. If the document is different, update the relevant evidence and reference answers before using knowledge scores. Do not ingest or delete documents just to make the evaluation pass.

```powershell
python -m evaluations.run_evals --category routing --label baseline_routing
python -m evaluations.run_evals --case K01 --case M01 --label baseline_smoke
python -m evaluations.run_evals --label baseline
```

A nonzero exit code is expected if a regression test fails. Reports are still written. Each case gets an isolated LangGraph thread. The multi-turn cases seed an independently verified reference history, rather than depending on a possibly incorrect first answer. The runner uses existing configuration and writes to the existing retrieval cache, but does not modify PostgreSQL, ingest data or call live web tools. For routing cases it stops after routing. Live web execution, HTTP, authentication, persistence and streaming are separate integration tests.

## Reports

`results/<timestamp>_<label>/`:
- `summary.json`: per-check counts and rates (route, language, execution, evidence hit, etc.).
- `results.json`: per-case actual route, query rewrites, node sequence, latency, sources and response.
- `answer_review.csv`: manually compare the answer against the reference. Fill correctness and faithfulness as 0 or 1; leave uncertain cases blank. This version does not automatically aggregate those manual scores or claim answer accuracy.

`REVIEW` means the automatic checks passed but answer correctness still requires review. `FAIL` means at least one automated check failed. Page evidence hit@5 is a simple retrieval proxy, not full labelled chunk recall. Keyword checks for translation/context are proxies, not semantic judges. The exact model and embedding model are recorded. Cache state and hardware are not standardised, so latency is diagnostic only.

## Optional LangSmith tracing

Local reports work without LangSmith. For synthetic data only, set your LangSmith key as a local environment variable (never commit it), then run `python -m evaluations.run_evals --case K01 --trace --label traced_smoke`. This enables tracing, not hosted LangSmith dataset evaluation. Do not enable tracing against confidential data until trace redaction is implemented. Use a LangSmith project named `enterprise-ai-search-evals` or set `LANGSMITH_PROJECT` yourself.

## Dataset maintenance

`datasets/foundation_v1.jsonl` is the checked-in dataset. `build_dataset.py` is its reproducible generator. Modify the generator when updating labels, or add a new dataset version. The source is the five-page fictional Northstar sample policy: pp. 1–2 cover insurance terms; p. 3 exclusions and claims; p. 4 cancellation and complaints; p. 5 example scenarios. The retrieved page labels are acceptable evidence alternatives, not exhaustive relevant chunk annotations. Unanswerable labels apply only to that corpus. Keep evaluation results local (`evaluations/results/` in `.gitignore`). Add a held-out set after expanding ingestion. Future CI should run deterministic pytest tests, not this full live-model suite by default.
