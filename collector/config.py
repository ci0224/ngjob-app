"""Shared configuration for the NG Job collector."""

import os

from dotenv import load_dotenv

load_dotenv()

# One search per title. Keep this list in sync with the frontend's job families.
JOB_TITLES = [
    "software engineer",
    "fullstack engineer",
    "backend engineer",
    "frontend engineer",
    "machine learning engineer",
    "ai engineer",
    "application engineer",
    "data scientist",
    "data engineer",
    "data analyst",
    "business analyst",
    "finance analyst",
    "program coordinator",
    "customer experience associate",
    "product manager",
]

EXCLUDED_SENIOR_TERMS = ("senior", "staff", "principal", "lead", "sr.")

SEARCH_QUERY_TEMPLATE = (
    'site:https://job-boards.greenhouse.io "{job_title}" '
    '-intext:"senior" -intext:"staff" -intext:"principal" -intext:"lead" '
    '"inurl:/jobs/"'
)

JOBS_TABLE_NAME = os.getenv("JOBS_TABLE_NAME", "job_postings")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-nano")
MAX_RESULTS_PER_TITLE = int(os.getenv("MAX_RESULTS_PER_TITLE", "100"))

RESULTS_PER_REQUEST = 10
MAX_REQUESTS_PER_TITLE = 10
