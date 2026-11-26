
import logging

from database import db_manager

logger = logging.getLogger(__name__)


def apply_jobs_node(state: dict) -> dict:
    """
    Safely prepare and track applications.
    Actual external submissions are not enabled in this version.
    """
    errors = list(state.get("errors", []))
    results = []
    attempted = 0

    try:
        db_manager.init_db()

        jobs = state.get("filtered_jobs", [])

        # External applications must never happen in dry-run mode.
        if not state.get("dry_run", True):
            return {
                "applications": [],
                "application_results": [],
                "applications_attempted": 0,
                "warnings": list(state.get("warnings", []))
                + ["Live application submission is not implemented yet."],
            }

        for job in jobs:
            job_hash = job.get("job_hash")

            if not job_hash:
                errors.append(
                    f"Skipped job without job_hash: {job.get('title', 'Unknown')}"
                )
                continue

            try:
                job_id = db_manager.insert_job(job)

                if job_id is None:
                    existing_job = db_manager.get_job_by_hash(job_hash)
                    if existing_job is None:
                        errors.append(
                            f"Could not retrieve existing job: {job_hash}"
                        )
                        continue
                    job_id = existing_job["id"]

                existing_application = (
                    db_manager.get_application_by_job_id(job_id)
                )

                if existing_application:
                    results.append({
                        "job": job,
                        "job_id": job_id,
                        "status": "duplicate_skipped",
                    })
                    continue

                application_id = db_manager.create_application(
                    job_id=job_id,
                    status="dry_run",
                    method="dry_run",
                    notes="Planned application; no external submission performed.",
                )

                if application_id is not None:
                    attempted += 1
                    results.append({
                        "job_id": job_id,
                        "application_id": application_id,
                        "job_hash": job_hash,
                        "job": job,
                        "status": "dry_run",
                    })

            except Exception as error:
                logger.exception(
                    "Application preparation failed for job %s",
                    job_hash,
                )
                errors.append(
                    f"Application preparation failed for {job_hash}: {error}"
                )

        return {
            "applications": results,
            "application_results": results,
            "applications_attempted": attempted,
            "errors": errors,
        }

    except Exception as error:
        logger.exception("Application node failed")
        errors.append(f"Application node failed: {error}")

        return {
            "applications": [],
            "application_results": [],
            "applications_attempted": 0,
            "errors": errors,
        }
