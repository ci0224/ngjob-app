"""Search Greenhouse job boards and store structured postings in DynamoDB."""

from __future__ import annotations

import argparse
import os
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, timedelta
from typing import Any
from urllib.parse import urlparse

import boto3
import requests

from config import (
    EXCLUDED_SENIOR_TERMS,
    JOBS_TABLE_NAME,
    MAX_REQUESTS_PER_TITLE,
    MAX_RESULTS_PER_TITLE,
    RESULTS_PER_REQUEST,
    SEARCH_QUERY_TEMPLATE,
)
from job_extractor import JobExtractor
from utils.logging_config import setup_logger, setup_summary_logger

logger = setup_logger(__name__, "logs/collector.log")

GOOGLE_CSE_URL = "https://www.googleapis.com/customsearch/v1"
REQUEST_TIMEOUT_SECONDS = 20
MAX_WORKERS = 10
EXTRACTED_FIELD = "extracted"

_dynamodb = None


def _get_jobs_table():
    """Create the DynamoDB table handle lazily so importing this module is cheap."""
    global _dynamodb
    if _dynamodb is None:
        _dynamodb = boto3.resource("dynamodb")
    return _dynamodb.Table(JOBS_TABLE_NAME)


class SearchStats:
    def __init__(self) -> None:
        self.total_results = 0
        self.filtered_senior = 0
        self.existing_jobs = 0
        self.new_jobs = 0
        self.failed_jobs = 0
        self.not_found_jobs = 0
        self.lock = threading.Lock()

    def increment(self, name: str, value: int = 1) -> None:
        with self.lock:
            setattr(self, name, getattr(self, name) + value)

    def decrement(self, name: str, value: int = 1) -> None:
        self.increment(name, -value)


search_stats = SearchStats()


def parse_greenhouse_url(url: str) -> tuple[str, str]:
    """Return (company, job_id) for a Greenhouse job-board URL, or ("", "")."""
    parsed = urlparse(url)
    if "job-boards.greenhouse.io" not in parsed.netloc:
        return "", ""
    parts = [part for part in parsed.path.split("/") if part]
    if len(parts) >= 3 and parts[1] == "jobs":
        return parts[0], parts[2]
    return "", ""


def normalize_search_result(result: dict[str, Any]) -> dict[str, Any]:
    url = result.get("link", "")
    company, job_id = parse_greenhouse_url(url)
    return {
        "id": f"{company}_{job_id}" if company and job_id else str(uuid.uuid4()),
        "title": result.get("title", ""),
        "url": url,
        "company": company,
    }


def exclude_senior_titles(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    kept = []
    for result in results:
        title = result.get("title", "").lower()
        if any(term in title for term in EXCLUDED_SENIOR_TERMS):
            logger.debug("Filtered senior title: %s", result.get("title"))
            continue
        kept.append(result)

    with search_stats.lock:
        search_stats.total_results = len(results)
        search_stats.filtered_senior = len(results) - len(kept)
    logger.info(
        "Filtered out %d senior positions from %d total results",
        search_stats.filtered_senior,
        len(results),
    )
    return kept


def get_existing_jobs(formatted_results: list[dict[str, Any]]) -> dict[str, bool]:
    job_ids = list(dict.fromkeys(item["id"] for item in formatted_results))
    existing: dict[str, bool] = {}

    for start in range(0, len(job_ids), 100):
        request_items = {
            JOBS_TABLE_NAME: {
                "Keys": [{"id": job_id} for job_id in job_ids[start : start + 100]]
            }
        }
        while request_items:
            response = _get_jobs_table().meta.client.batch_get_item(
                RequestItems=request_items
            )
            for item in response.get("Responses", {}).get(JOBS_TABLE_NAME, []):
                existing[item["id"]] = item.get(EXTRACTED_FIELD, False)
            request_items = response.get("UnprocessedKeys") or {}

    return existing


def extract_and_save_jobs(formatted_results: list[dict[str, Any]]) -> None:
    existing_jobs = get_existing_jobs(formatted_results)
    extractor = JobExtractor(os.getenv("OPENAI_API_KEY"))
    jobs_to_process: list[dict[str, Any]] = []

    for job in formatted_results:
        job_id = job["id"]
        if job_id not in existing_jobs or not existing_jobs[job_id]:
            jobs_to_process.append(job)
            search_stats.increment("new_jobs")
        else:
            search_stats.increment("existing_jobs")

    unique_jobs: dict[str, dict[str, Any]] = {}
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {
            executor.submit(extractor.extract, job["url"]): job
            for job in jobs_to_process
        }
        for future in as_completed(futures):
            job = futures[future]
            try:
                job_info = future.result()
                job.update(job_info)
                job[EXTRACTED_FIELD] = True
                job["info_extract_date"] = date.today().isoformat()
                unique_jobs[job["id"]] = job
            except ValueError as exc:
                if "Job listing not found" in str(exc):
                    logger.error("Job listing not found: %s: %s", job["id"], exc)
                    search_stats.increment("not_found_jobs")
                else:
                    logger.error(
                        "Failed to process job %s: %s",
                        job["id"],
                        exc,
                        exc_info=True,
                    )
                    search_stats.increment("failed_jobs")
                search_stats.decrement("new_jobs")
            except Exception as exc:
                logger.error(
                    "Failed to process job %s: %s", job["id"], exc, exc_info=True
                )
                search_stats.increment("failed_jobs")
                search_stats.decrement("new_jobs")

    with _get_jobs_table().batch_writer() as batch:
        for job in unique_jobs.values():
            batch.put_item(Item=job)


def process_search_results(results: list[dict[str, Any]]) -> None:
    results = exclude_senior_titles(results)
    logger.info("Processing %d non-senior positions", len(results))
    formatted_results = [normalize_search_result(item) for item in results]
    extract_and_save_jobs(formatted_results)


def get_date_string(days_ago: int = 0) -> str:
    return (date.today() - timedelta(days=days_ago)).isoformat()


def _request_with_retry(
    session: requests.Session,
    url: str,
    params: dict[str, Any],
    max_retries: int = 3,
) -> requests.Response:
    last_response = None
    for attempt in range(max_retries):
        response = session.get(url, params=params, timeout=REQUEST_TIMEOUT_SECONDS)
        last_response = response
        if response.status_code == 429 or 500 <= response.status_code < 600:
            time.sleep(2**attempt)
            continue
        response.raise_for_status()
        return response

    if last_response is not None:
        last_response.raise_for_status()
    raise RuntimeError("Google CSE request failed")


def search_jobs(
    query: str,
    api_key: str | None,
    engine_id: str | None,
    num_results: int = MAX_RESULTS_PER_TITLE,
) -> list[dict[str, Any]]:
    if not api_key or not engine_id:
        raise ValueError("GOOGLE_CSE_API_KEY and GOOGLE_CSE_ENGINE_ID must be set")

    logger.info("Fetching up to %d job listings", num_results)
    session = requests.Session()
    results: list[dict[str, Any]] = []
    requests_to_make = min(
        (num_results + RESULTS_PER_REQUEST - 1) // RESULTS_PER_REQUEST,
        MAX_REQUESTS_PER_TITLE,
    )

    for index in range(requests_to_make):
        params = {
            "key": api_key,
            "cx": engine_id,
            "q": query,
            "start": index * RESULTS_PER_REQUEST + 1,
        }
        logger.debug("Request %d/%d", index + 1, requests_to_make)
        response = _request_with_retry(session, GOOGLE_CSE_URL, params)
        payload = response.json()

        if "error" in payload:
            logger.error("Google CSE error: %s", payload["error"])
            break

        items = payload.get("items", [])
        if not items:
            logger.warning("No items returned for start index %d", params["start"])
            break

        results.extend(items)
        logger.debug("Retrieved %d results", len(items))

    logger.info("Total results retrieved: %d", len(results))
    return results


def log_summary(job_title: str = "") -> None:
    lines = [
        f"\n=== Search Summary for '{job_title}' ===",
        f"Total search results: {search_stats.total_results}",
        f"Senior positions filtered out: {search_stats.filtered_senior}",
        f"Existing jobs found: {search_stats.existing_jobs}",
        f"New jobs added to DB: {search_stats.new_jobs}",
        f"Jobs not found: {search_stats.not_found_jobs}",
        f"Other failed jobs: {search_stats.failed_jobs}",
        f"Total failed jobs: {search_stats.not_found_jobs + search_stats.failed_jobs}",
        "===================\n",
    ]
    for line in lines:
        logger.info(line)

    if os.getenv("AWS_LAMBDA_FUNCTION_NAME") is None:
        summary_logger = setup_summary_logger()
        if summary_logger is not None:
            for line in lines:
                summary_logger.info(line)


def reset_stats() -> None:
    global search_stats
    search_stats = SearchStats()


def run_job_search(
    job_title: str = "software engineer",
    num_results: int = MAX_RESULTS_PER_TITLE,
    recent_days: int = 1,
) -> None:
    reset_stats()
    query = SEARCH_QUERY_TEMPLATE.format(job_title=job_title)
    query += f" -after:{get_date_string(recent_days)}"

    results = search_jobs(
        query,
        os.getenv("GOOGLE_CSE_API_KEY"),
        os.getenv("GOOGLE_CSE_ENGINE_ID"),
        num_results,
    )
    process_search_results(results)
    log_summary(job_title)
    logger.info("Search executed at %s", time.strftime("%H:%M:%S"))


def main() -> None:
    parser = argparse.ArgumentParser(description="Run one NG Job search")
    parser.add_argument("--job_title", default="software engineer")
    parser.add_argument("--num_results", type=int, default=MAX_RESULTS_PER_TITLE)
    parser.add_argument("--recent_days", type=int, default=1)
    args = parser.parse_args()
    run_job_search(args.job_title, args.num_results, args.recent_days)


if __name__ == "__main__":
    main()
