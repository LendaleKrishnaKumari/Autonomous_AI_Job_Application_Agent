
"""
Job scoring engine.

Initial implementation:
- Skills matching and scoring
"""

import re

from config.job_preferences import SKILLS, SCORING_WEIGHTS


def calculate_skills_score(job_text, skills=None):
    """
    Calculate a job's skills-match score.

    Args:
        job_text (str): Job title, description, tags, etc.
        skills (list, optional): Skills to evaluate.
                                Defaults to configured candidate skills.

    Returns:
        dict: Score and matching skill details.
    """

    if skills is None:
        skills = SKILLS

    if not job_text or not skills:
        return {
            "score": 0,
            "matched_skills": [],
            "missing_skills": list(skills or []),
            "match_percentage": 0,
        }

    job_text = job_text.lower()

    matched_skills = []
    missing_skills = []

    for skill in skills:
        # Match skill as a phrase/word, avoiding partial-word matches
        pattern = r"(?<!\w)" + re.escape(skill.lower()) + r"(?!\w)"

        if re.search(pattern, job_text):
            matched_skills.append(skill)
        else:
            missing_skills.append(skill)

    match_percentage = (len(matched_skills) / len(skills)) * 100

    score = (
        len(matched_skills) / len(skills)
    ) * SCORING_WEIGHTS["skills"]

    return {
        "score": round(score, 2),
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "match_percentage": round(match_percentage, 2),
    }


def calculate_title_score(job_title, target_roles=None):
    """
    Calculate job title relevance score.

    Args:
        job_title (str): Title of the job listing.
        target_roles (list, optional): Target job roles.

    Returns:
        dict: Score and matched target role.
    """

    if target_roles is None:
        from config.job_preferences import TARGET_ROLES
        target_roles = TARGET_ROLES

    if not job_title or not target_roles:
        return {
            "score": 0,
            "matched_role": None,
        }

    normalized_title = job_title.lower().strip()

    for role in target_roles:
        normalized_role = role.lower().strip()

        if normalized_role in normalized_title:
            return {
                "score": SCORING_WEIGHTS["title"],
                "matched_role": role,
            }

    return {
        "score": 0,
        "matched_role": None,
    }


def calculate_experience_score(job_text):
    """
    Evaluate compatibility between the job experience requirement
    and the configured candidate experience level.

    Returns:
        dict: Score and detected experience category.
    """

    from config.job_preferences import EXPERIENCE_LEVEL

    text = (job_text or "").lower()
    max_score = SCORING_WEIGHTS["experience"]

    # Entry-level compatible keywords
    entry_keywords = [
        "entry-level",
        "entry level",
        "fresher",
        "fresh graduate",
        "graduate",
        "junior",
        "intern",
        "internship",
        "0-1 year",
        "0-2 years",
        "no experience",
    ]

    # Senior-level keywords
    senior_keywords = [
        "senior",
        "lead",
        "principal",
        "staff engineer",
        "manager",
        "5+ years",
        "7+ years",
        "10+ years",
    ]

    # Mid-level keywords
    mid_keywords = [
        "mid-level",
        "mid level",
        "intermediate",
        "2-4 years",
        "3+ years",
        "3-5 years",
    ]

    if EXPERIENCE_LEVEL.lower() == "entry-level":

        if any(keyword in text for keyword in entry_keywords):
            return {
                "score": max_score,
                "experience_category": "entry-level",
            }

        if any(keyword in text for keyword in senior_keywords):
            return {
                "score": 0,
                "experience_category": "senior",
            }

        if any(keyword in text for keyword in mid_keywords):
            return {
                "score": round(max_score / 2, 2),
                "experience_category": "mid-level",
            }

    # No clear experience requirement found
    return {
        "score": round(max_score / 2, 2),
        "experience_category": "unspecified",
    }

def calculate_remote_score(job_text):
    """
    Evaluate job work-mode compatibility.

    Returns:
        dict: Score and detected work arrangement.
    """

    text = (job_text or "").lower()
    max_score = SCORING_WEIGHTS["remote"]

    remote_keywords = [
        "fully remote",
        "100% remote",
        "remote job",
        "remote position",
        "work remotely",
        "work from anywhere",
        "distributed team",
    ]

    hybrid_keywords = [
        "hybrid",
        "partially remote",
        "remote and onsite",
        "remote and on-site",
    ]

    onsite_keywords = [
        "on-site",
        "onsite",
        "office-based",
        "office based",
        "in-office",
        "in office",
    ]

    # Remote work
    if any(keyword in text for keyword in remote_keywords):
        return {
            "score": max_score,
            "work_mode": "remote",
        }

    # Hybrid work
    if any(keyword in text for keyword in hybrid_keywords):
        return {
            "score": round(max_score / 2, 2),
            "work_mode": "hybrid",
        }

    # On-site work
    if any(keyword in text for keyword in onsite_keywords):
        return {
            "score": 0,
            "work_mode": "onsite",
        }

    # Work mode not specified
    return {
        "score": round(max_score / 2, 2),
        "work_mode": "unspecified",
    }

def calculate_location_score(job_text):
    """
    Evaluate compatibility between job location and candidate preferences.

    Returns:
        dict: Score and detected location category.
    """

    from config.job_preferences import PREFERRED_LOCATIONS

    text = (job_text or "").lower()
    max_score = SCORING_WEIGHTS["location"]

    india_locations = [
        "india",
        "hyderabad",
        "bangalore",
        "bengaluru",
        "chennai",
        "mumbai",
        "pune",
        "delhi",
        "noida",
        "gurgaon",
        "gurugram",
        "kolkata",
        "kochi",
        "thiruvananthapuram",
        "ahmedabad",
        "jaipur",
        "visakhapatnam",
        "vijayawada",
    ]

    # Preferred location matching
    if any(location.lower() in text for location in PREFERRED_LOCATIONS):
        return {
            "score": max_score,
            "location_category": "preferred",
        }

    # Indian locations
    if any(location in text for location in india_locations):
        return {
            "score": max_score,
            "location_category": "preferred",
        }

    # No location information available
    location_keywords = [
        "location:",
        "based in",
        "office in",
        "onsite in",
        "on-site in",
        "work from",
        "relocation to",
    ]

    if any(keyword in text for keyword in location_keywords):
        return {
            "score": 0,
            "location_category": "other",
        }

    # Location unspecified
    return {
        "score": round(max_score / 2, 2),
        "location_category": "unspecified",
    }

def calculate_job_score(job_title, job_description="", location=""):
    """
    Calculate the overall job match score using all scoring components.
    Maximum score: 100.
    """

    combined_text = f"{job_title or ''} {job_description or ''} {location or ''}"

    # Calculate individual scores
    skills_result = calculate_skills_score(combined_text)
    title_result = calculate_title_score(job_title or "")
    experience_result = calculate_experience_score(combined_text)
    remote_result = calculate_remote_score(combined_text)
    location_result = calculate_location_score(combined_text)

    # Calculate total score
    total_score = (
        skills_result["score"]
        + title_result["score"]
        + experience_result["score"]
        + remote_result["score"]
        + location_result["score"]
    )

    return {
        "total_score": round(total_score, 2),
        "max_score": 100,
        "breakdown": {
            "skills": skills_result,
            "title": title_result,
            "experience": experience_result,
            "remote": remote_result,
            "location": location_result,
        },
    }
