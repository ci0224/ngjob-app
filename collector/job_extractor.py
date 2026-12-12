"""Extract structured job fields from a public Greenhouse posting."""

from __future__ import annotations

import re
from typing import Any

import requests
from bs4 import BeautifulSoup
from openai import OpenAI

from config import OPENAI_MODEL
from job_models import JobPosting
from utils.logging_config import setup_logger

logger = setup_logger(__name__, "logs/extract.log")

REQUEST_TIMEOUT_SECONDS = 30
MAX_YEAR_RETRIES = 2
APPLICATION_FORM_PATTERN = re.compile(
    r"Apply for this job\s*\*?\s*indicates a required field", re.IGNORECASE
)


def strip_application_form(content: str) -> str:
    match = APPLICATION_FORM_PATTERN.search(content)
    return content[: match.start()] if match else content


class JobExtractor:
    def __init__(self, api_key: str | None = None, model: str = OPENAI_MODEL):
        self.client = OpenAI(api_key=api_key)
        self.model = model

    def fetch_page(self, url: str) -> str:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko)"
            )
        }
        response = requests.get(
            url,
            headers=headers,
            allow_redirects=True,
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        if "error=true" in response.url:
            raise ValueError(
                f"Job listing not found. Redirected to error page: {response.url} "
                f"from {url}"
            )
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        for tag in soup(["script", "style"]):
            tag.decompose()
        return soup.get_text()

    def extract(self, url: str) -> dict[str, Any]:
        content = strip_application_form(self.fetch_page(url))

        for attempt in range(MAX_YEAR_RETRIES + 1):
            system_message = "Extract job information from the provided text."
            if attempt:
                system_message += (
                    " Pay special attention to extracting the minimum years of "
                    "experience required. This is retry "
                    f"{attempt} - please carefully check for any mention of years "
                    "of experience requirements in the job description."
                )

            response = self.client.beta.chat.completions.parse(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_message},
                    {
                        "role": "user",
                        "content": f"Extract job information from this text:\n\n{content}",
                    },
                ],
                response_format=JobPosting,
            )

            raw = response.choices[0].message.content
            if not raw:
                raise ValueError("OpenAI returned an empty response")

            job_info = JobPosting.model_validate_json(raw)
            if job_info.min_years_required is not None:
                return job_info.model_dump()

            if attempt < MAX_YEAR_RETRIES:
                logger.info(
                    "min_years_required is empty; retrying (%d/%d)",
                    attempt + 1,
                    MAX_YEAR_RETRIES,
                )

        return job_info.model_dump()
