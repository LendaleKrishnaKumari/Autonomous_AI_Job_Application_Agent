"""
Job Score Persistence Pipeline.

Loads jobs from SQLite, calculates their match scores,
and saves the scores and breakdowns back into the database.
"""

from database.db_manager import get_all_jobs, update_job_score
from scoring.job_ranker import rank_jobs


def persist_job_scores():

    print("\n========== JOB SCORE PERSISTENCE ==========\n")

    # Step 1: Load stored jobs
    stored_jobs = [dict(job) for job in get_all_jobs()]

    print(f"Jobs loaded: {len(stored_jobs)}")

    if not stored_jobs:
        print("No jobs found.")
        return

    # Step 2: Calculate scores
    ranked_jobs = rank_jobs(stored_jobs)

    # Step 3: Save scores into database
    updated_count = 0

    for job in ranked_jobs:

        job_id = job.get("id")
        score = job.get("match_score", 0)
        breakdown = job.get("match_details", {})

        if job_id is None:
            continue

        update_job_score(
            job_id=job_id,
            relevance_score=score,
            score_breakdown=breakdown,
        )

        updated_count += 1

    print(f"Scores calculated: {len(ranked_jobs)}")
    print(f"Scores persisted: {updated_count}")

    # Step 4: Display top 10 scored jobs
    print("\n========== TOP SCORED JOBS ==========\n")

    for index, job in enumerate(ranked_jobs[:10], start=1):

        print(
            f"{index}. {job.get('title')} | "
            f"{job.get('company')} | "
            f"Score: {job.get('match_score')}/100"
        )

    print("\n========== PERSISTENCE COMPLETE ==========\n")


if __name__ == "__main__":
    persist_job_scores()
