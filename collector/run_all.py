"""Run the collector for every configured job title (local batch mode)."""

import time

from collector import run_job_search
from config import JOB_TITLES, MAX_RESULTS_PER_TITLE
from utils.logging_config import setup_logger

logger = setup_logger(__name__, "logs/run_all.log")


def run_all(
    num_results: int = MAX_RESULTS_PER_TITLE,
    recent_days: int = 1,
    pause_seconds: int = 20,
) -> None:
    logger.info("Starting batch at %s", time.strftime("%Y-%m-%d %H:%M:%S"))
    logger.info("Searching %d titles, %d results each", len(JOB_TITLES), num_results)

    for index, job_title in enumerate(JOB_TITLES, 1):
        logger.info("Processing %d/%d: '%s'", index, len(JOB_TITLES), job_title)
        try:
            run_job_search(job_title, num_results, recent_days)
        except Exception:
            logger.exception("Error processing '%s'", job_title)

        if index < len(JOB_TITLES):
            time.sleep(pause_seconds)

    logger.info("Completed batch at %s", time.strftime("%Y-%m-%d %H:%M:%S"))


if __name__ == "__main__":
    run_all()
