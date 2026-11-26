"""
Job Processing Pipeline
Scores, ranks, and filters collected jobs.
"""

from scoring.job_ranker import rank_jobs
from scoring.job_filter import filter_jobs


def process_jobs(jobs):
    """
    Complete job processing workflow.

    Steps:
        1. Score all jobs
        2. Rank jobs by score
        3. Filter unsuitable jobs

    Args:
        jobs (list): Raw normalized job dictionaries.

    Returns:
        list: Qualified jobs ranked by match score.
    """

    # Step 1: Score and rank all jobs
    ranked_jobs = rank_jobs(jobs)

    # Step 2: Filter ranked jobs
    qualified_jobs = filter_jobs(ranked_jobs)

    return qualified_jobs
