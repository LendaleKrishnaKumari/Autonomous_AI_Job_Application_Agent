
import logging

from scoring.job_filter import filter_jobs

logger = logging.getLogger(__name__)


def filter_jobs_node(state: dict) -> dict:
    """Filter scored jobs using the existing job filtering engine."""
    try:
        scored_jobs = state.get("scored_jobs", [])
        filtered_jobs = filter_jobs(scored_jobs)

        logger.info(
            "Filtering completed: %d of %d jobs retained",
            len(filtered_jobs),
            len(scored_jobs),
        )

        warnings = list(state.get("warnings", []))

        if scored_jobs and not filtered_jobs:
            warnings.append("No jobs passed the configured filters.")

        return {
            "filtered_jobs": filtered_jobs,
            "jobs_filtered": len(filtered_jobs),
            "warnings": warnings,
        }

    except Exception as error:
        logger.exception("Filtering node failed")

        return {
            "filtered_jobs": [],
            "jobs_filtered": 0,
            "errors": state.get("errors", [])
            + [f"Filtering failed: {error}"],
        }
