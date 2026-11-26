
import logging

from scoring.job_ranker import rank_jobs

logger = logging.getLogger(__name__)


def score_jobs_node(state: dict) -> dict:
    """
    Score and rank scraped jobs using the existing scoring engine.
    Store the results in the shared AgentState.
    """
    try:
        raw_jobs = state.get("raw_jobs", [])

        scored_jobs = rank_jobs(raw_jobs)

        logger.info(
            "Scoring completed: %d jobs scored",
            len(scored_jobs),
        )

        warnings = list(state.get("warnings", []))

        if raw_jobs and not scored_jobs:
            warnings.append("No jobs were successfully scored.")

        return {
            "scored_jobs": scored_jobs,
            "jobs_scored": len(scored_jobs),
            "warnings": warnings,
        }

    except Exception as error:
        logger.exception("Job scoring node failed")

        return {
            "scored_jobs": [],
            "jobs_scored": 0,
            "errors": state.get("errors", [])
            + [f"Scoring failed: {error}"],
        }
