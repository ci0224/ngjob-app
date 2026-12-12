import json

from collector import run_job_search
from config import MAX_RESULTS_PER_TITLE
from utils.logging_config import setup_logger

logger = setup_logger(__name__, "logs/lambda.log")


def lambda_handler(event, context):
    try:
        job_title = event.get("job_title", "software engineer")
        num_results = int(event.get("num_results", MAX_RESULTS_PER_TITLE))
        recent_days = int(event.get("recent_days", 1))

        run_job_search(job_title, num_results, recent_days)

        return {
            "statusCode": 200,
            "body": json.dumps(
                {"status": "ok", "job_title": job_title},
                ensure_ascii=False,
            ),
        }
    except Exception as exc:
        logger.exception("Collector failed")
        return {
            "statusCode": 500,
            "body": json.dumps({"status": "error", "error": str(exc)}),
        }
