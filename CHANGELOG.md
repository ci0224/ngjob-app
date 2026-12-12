# Changelog

## 2026-12-12 — Initial clean release

This tree is a clean-room copy for the new open-source repository. It does not
use the old Git history.

### Layout

- `collector/` — Google Custom Search + OpenAI + DynamoDB collector.
- `api/` — GraphQL Yoga API (JSON snapshot or DynamoDB).
- `web/` — Next.js frontend.

### Renames

- Google Custom Search env vars renamed to `GOOGLE_CSE_API_KEY` / `GOOGLE_CSE_ENGINE_ID`.
- `localscript.py` → `collector.py`
- `local_runner.py` → `run_all.py`
- `extract_job_openai.py` → `job_extractor.py`
- `models.py` → `job_models.py`
- `setup_eventbridge_lambda.py` → `setup_schedules.py`
- `JobDescription` → `JobPosting`
- `format_result` → `normalize_search_result`
- `batch_check_existing_jobs` → `get_existing_jobs`
- `batch_process_jobs` → `extract_and_save_jobs`
- `run_search_query` → `run_job_search`
- Hard-coded AWS resource names and the old DynamoDB table name are gone; use
  `JOBS_TABLE_NAME`, `COLLECTOR_FUNCTION_ARN`, and `SCHEDULER_ROLE_ARN`.

### Removed

- `get_job_info_fc.py` (obsolete Firecrawl experiment)
- `functions/` (unused Agno experiments)
- `my_nginx_config.conf` (old deployment config)
- `querys.md` (duplicate query examples)
- `.cursorrules`, logs, caches, default Next.js SVG assets
- Personal attribution in the web header

### Fixed / improved

- Greenhouse URL parsing no longer crashes on short paths.
- `BatchGetItem` now drains `UnprocessedKeys`.
- DynamoDB reads paginate with `LastEvaluatedKey`.
- DynamoDB table handle is created lazily.
- Google CSE requests retry on 429 / 5xx.
- Removed the broken `handle_search_results` error path.
- Job titles live in one `config.py` list (15 titles).
- Scheduler setup now creates recurring EventBridge Scheduler schedules instead
  of the old one-time-rule chain.
- API supports a JSON snapshot or DynamoDB, and the JSON store persists writes.
- Frontend country filter is populated from the data (not only `US`).
- `extracted` is typed as a boolean and the incorrect render block was removed.
- `min_years_required` remains the core field: extraction retries and the UI
  filters by it.

### Verification

- Collector: `py_compile` + import check passed (15 titles).
- API: `node --check` passed; `getJob` / `listJobs` smoke test passed on a
  JSON snapshot.
- Web: `tsc --noEmit` and `next build` passed.
- Final grep: no old personal, domain, server, or AWS resource identifiers
  remain.
