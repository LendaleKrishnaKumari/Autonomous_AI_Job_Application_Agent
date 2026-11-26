"""
Job Filtering Engine
Filters ranked jobs using configurable eligibility rules.
"""

from config.job_filters import (
    MINIMUM_MATCH_SCORE,
    ALLOWED_EXPERIENCE_LEVELS,
    REMOVE_DUPLICATES,
    REJECT_EMPTY_JOBS,
)


# Reject seniority levels unsuitable for entry-level applications.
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

# Titles must be relevant to our technical job search.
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


def filter_jobs(jobs):
    """
    Filter jobs based on score, experience, validity,
    title relevance, and duplicates.

    Returns:
        list: Qualified jobs.
    """

    qualified_jobs = []
    seen_jobs = set()

    for job in jobs:

        title = job.get("title", "").strip().lower()

        # 1. Reject empty or invalid jobs
        if REJECT_EMPTY_JOBS:
            if not title or not job.get("description"):
                continue

        # 2. Reject unsuitable seniority from job titles
        if any(keyword in title for keyword in REJECT_TITLE_KEYWORDS):
            continue

        # 3. Reject unrelated job titles
        if not any(
            keyword in title
            for keyword in RELEVANT_TITLE_KEYWORDS
        ):
            continue

        # 4. Minimum score filter
        if job.get("match_score", 0) < MINIMUM_MATCH_SCORE:
            continue

        # 5. Experience filter
        experience_category = (
            job.get("match_details", {})
            .get("experience", {})
            .get("experience_category", "unspecified")
        )

        if experience_category == "senior":
            continue

        # 6. Duplicate filter
        if REMOVE_DUPLICATES:

            job_url = job.get("job_url") or job.get("url", "")

            if job_url:
                duplicate_key = job_url.strip().lower()
            else:
                duplicate_key = (
                    f"{job.get('title', '').strip().lower()}|"
                    f"{job.get('company', '').strip().lower()}|"
                    f"{job.get('location', '').strip().lower()}"
                )

            if duplicate_key in seen_jobs:
                continue

            seen_jobs.add(duplicate_key)

        qualified_jobs.append(job)

    return qualified_jobs
