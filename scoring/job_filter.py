
"""
Job Filtering Engine
Separates pre-scoring eligibility checks from post-scoring checks.
"""

from config.job_filters import (
    MINIMUM_MATCH_SCORE,
    REMOVE_DUPLICATES,
    REJECT_EMPTY_JOBS,
)


REJECT_TITLE_KEYWORDS = [
    "senior",
    "staff",
    "principal",
    "lead",
    "manager",
    "director",
    "architect",
    "head of",
    "vp",
    "vice president",
]

RELEVANT_TITLE_KEYWORDS = [
    "engineer",
    "developer",
    "machine learning",
    "artificial intelligence",
    "ai ",
    "data scientist",
    "software",
    "python",
]


def pre_score_filter_jobs(jobs):
    """Apply checks that do not require an LLM or match score."""

    qualified_jobs = []
    seen_jobs = set()

    for job in jobs:
        title = str(job.get("title") or "").strip().lower()
        description = job.get("description")

        if REJECT_EMPTY_JOBS and (not title or not description):
            continue

        if any(keyword in title for keyword in REJECT_TITLE_KEYWORDS):
            continue

        if not any(
            keyword in title
            for keyword in RELEVANT_TITLE_KEYWORDS
        ):
            continue

        if REMOVE_DUPLICATES:
            job_url = job.get("job_url") or job.get("url") or ""

            if job_url:
                duplicate_key = job_url.strip().lower()
            else:
                duplicate_key = (
                    f"{title}|"
                    f"{str(job.get('company') or '').strip().lower()}|"
                    f"{str(job.get('location') or '').strip().lower()}"
                )

            if duplicate_key in seen_jobs:
                continue

            seen_jobs.add(duplicate_key)

        qualified_jobs.append(job)

    return qualified_jobs


def filter_jobs(jobs):
    """Apply post-scoring match-score and experience checks."""

    qualified_jobs = []

    for job in jobs:
        if job.get("match_score", 0) < MINIMUM_MATCH_SCORE:
            continue

        experience_category = (
            job.get("match_details", {})
            .get("experience", {})
            .get("experience_category", "unspecified")
        )

        if experience_category == "senior":
            continue

        qualified_jobs.append(job)

    return qualified_jobs
