"""Pydantic model for the fields extracted from a job posting."""

from typing import List, Literal, Optional, get_args

from pydantic import BaseModel, Field, field_validator

DEGREES = Literal["Bachelor", "Master", "PhD"]

# IMPORTANT: keep this model flat so it works with OpenAI structured outputs.
JOB_FAMILIES = Literal[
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

JOB_FAMILY_VALUES = list(get_args(JOB_FAMILIES))


class JobPosting(BaseModel):
    job_title: str = Field(..., description="Job title")
    job_family: JOB_FAMILIES = Field(..., description="Job family category")
    job_location: str = Field(..., description="City where this job is located")
    job_country: str = Field(..., description="Country where this job is located")

    min_years_required: Optional[int] = Field(
        default=None,
        description="Minimum years of experience required (inclusive)",
    )
    max_years_required: Optional[int] = Field(
        default=None,
        description="Maximum years of experience required (inclusive)",
    )
    min_years_preferred: Optional[int] = Field(
        default=None,
        description="Minimum years of experience preferred (inclusive)",
    )
    max_years_preferred: Optional[int] = Field(
        default=None,
        description="Maximum years of experience preferred (inclusive)",
    )

    skills_required: Optional[List[str]] = Field(
        default=None, description="Basic skills required"
    )
    skills_preferred: Optional[List[str]] = Field(
        default=None, description="Skills preferred"
    )
    degree_required: Optional[DEGREES] = Field(
        default=None, description="Basic degree required"
    )
    degree_preferred: Optional[DEGREES] = Field(
        default=None, description="Degree preferred"
    )
    degree_fields: Optional[List[str]] = Field(
        default=None, description="Related fields of degree"
    )

    @field_validator("job_country")
    @classmethod
    def normalize_country(cls, value: str) -> str:
        if not value:
            return "Unknown"
        us_variations = {
            "US",
            "USA",
            "UNITED STATES",
            "UNITED STATES OF AMERICA",
            "AMERICA",
            "U.S.",
            "U.S.A.",
        }
        if value.upper() in us_variations:
            return "US"
        return value
