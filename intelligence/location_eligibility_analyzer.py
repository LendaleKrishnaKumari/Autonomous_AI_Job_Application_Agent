
"""
Location Eligibility Analyzer

Analyzes whether a candidate can apply for a job
based on job location and work authorization.
"""


def normalize_location(location: str | None) -> str:
    """
    Normalize job location text for consistent comparison.
    """

    if not location:
        return "unknown"

    normalized = str(location).strip().lower()

    if not normalized or normalized in {"none", "null", "unknown"}:
        return "unknown"

    normalized = " ".join(normalized.split())

    return normalized


def classify_location(location: str | None) -> str:
    """
    Classify a job location into a location category.
    """

    normalized = normalize_location(location)

    if normalized == "unknown":
        return "unknown"

    if normalized in {"worldwide", "global", "anywhere"}:
        return "worldwide"

    country_locations = {
        "us only",
        "united states",
        "usa",
        "canada only",
        "uk only",
        "united kingdom",
    }

    if normalized in country_locations:
        return "country"

    regional_locations = {
        "north america",
        "europe",
        "emea",
        "asia",
        "latin america",
        "africa",
    }

    if normalized in regional_locations:
        return "region"

    return "specific_location"



def assess_location_compatibility(
    job_location: str | None,
    candidate_country: str = "India",
) -> str:
    """
    Assess whether the job location potentially supports
    employment from the candidate's country.

    Returns:
        Compatible
        Incompatible
        Uncertain
    """

    normalized = normalize_location(job_location)
    location_type = classify_location(job_location)
    candidate_country = normalize_location(candidate_country)

    if location_type == "unknown":
        return "Uncertain"

    if location_type == "worldwide":
        return "Compatible"

    if location_type == "region":
        if candidate_country == "india" and normalized == "asia":
            return "Compatible"

        return "Uncertain"

    if location_type == "country":
        if candidate_country in normalized:
            return "Compatible"

        return "Incompatible"

    return "Uncertain"



import re



def detect_remote_work(description: str | None) -> str:
    """
    Detect remote-work information from a job description.

    Returns:
        worldwide_remote
        country_restricted_remote
        region_restricted_remote
        remote_unspecified
        onsite_or_hybrid
        not_specified
    """

    if not description:
        return "not_specified"

    text = re.sub(r"<[^>]+>", " ", str(description).lower())
    text = " ".join(text.split())

    # Detect explicit worldwide remote arrangements.
    worldwide_patterns = [
        r"\bremote\s+worldwide\b",
        r"\bwork\s+from\s+anywhere\b",
        r"\banywhere\s+in\s+the\s+world\b",
        r"\bglobally\s+remote\b",
        r"\bworldwide remote\b",
    ]

    if any(re.search(p, text) for p in worldwide_patterns):
        return "worldwide_remote"

    # Detect country-specific remote restrictions.
    country_patterns = [
        r"\bremote\s+within\s+the\s+united\s+states\b",
        r"\bu\.?s\.?-based\s+remote\b",
        r"\bmust\s+be\s+based\s+in\s+the\s+united\s+states\b",
        r"\bmust\s+be\s+based\s+in\s+the\s+u\.?s\.?\b",
        r"\bremote\s+within\s+canada\b",
        r"\bmust\s+be\s+based\s+in\s+canada\b",
        r"\bu\.?s\.?\s+work\s+authorization\b",
        r"\bwork\s+authorization\s+in\s+the\s+united\s+states\b",
    ]

    if any(re.search(p, text) for p in country_patterns):
        return "country_restricted_remote"

    # Detect region-specific remote restrictions.
    region_patterns = [
        r"\bremote\s+within\s+europe\b",
        r"\bremote\s+within\s+asia\b",
        r"\bremote\s+within\s+north\s+america\b",
    ]

    if any(re.search(p, text) for p in region_patterns):
        return "region_restricted_remote"

    # Detect explicit statements that remote work is unavailable.
    non_remote_patterns = [
        r"\bnot\s+remote\b",
        r"\bno\s+remote\s+work\b",
        r"\bremote\s+work\s+is\s+not\s+available\b",
        r"\bnot\s+available\s+remotely\b",
        r"\bremote\s+work\s+is\s+not\s+permitted\b",
    ]

    if any(re.search(p, text) for p in non_remote_patterns):
        return "onsite_or_hybrid"

    if re.search(r"\bhybrid\b|\bon[- ]site\b|\bin[- ]office\b", text):
        return "onsite_or_hybrid"

    if re.search(r"\bremote\b", text):
        return "remote_unspecified"

    return "not_specified"


def detect_sponsorship(description: str | None) -> str:
    """
    Detect visa or work authorization sponsorship
    information from a job description.

    Returns:
        sponsorship_available
        sponsorship_unavailable
        sponsorship_unspecified
    """

    if not description:
        return "sponsorship_unspecified"

    text = re.sub(r"<[^>]+>", " ", str(description).lower())
    text = " ".join(text.split())

    unavailable_patterns = [
        r"\bno visa sponsorship\b",
        r"\bvisa sponsorship is not available\b",
        r"\bwill not sponsor\b",
        r"\bunable to sponsor\b",
        r"\bdoes not provide sponsorship\b",
        r"\bwithout sponsorship\b",
        r"\bdo not offer visa sponsorship\b",
        r"\bdoes not offer visa sponsorship\b",
        r"\bno sponsorship is available\b",
    ]

    if any(re.search(p, text) for p in unavailable_patterns):
        return "sponsorship_unavailable"

    available_patterns = [
        r"\bvisa sponsorship available\b",
        r"\bwill sponsor\b",
        r"\bvisa sponsorship provided\b",
        r"\bsponsorship is available\b",
        r"\bwe sponsor work visas\b",
    ]

    if any(re.search(p, text) for p in available_patterns):
        return "sponsorship_available"

    return "sponsorship_unspecified"


def detect_work_authorization_requirement(
    description: str | None,
    country: str = "United States",
) -> str:
    """
    Detect explicit country-specific work authorization requirements.
    """

    if not description:
        return "authorization_unspecified"

    text = re.sub(r"<[^>]+>", " ", str(description).lower())
    text = " ".join(text.split())

    country = country.lower().strip()

    country_aliases = {
        "united states": ["united states", "u.s.", "us", "usa"],
        "canada": ["canada"],
        "united kingdom": ["united kingdom", "uk", "u.k."],
        "india": ["india"],
    }

    aliases = country_aliases.get(country, [country])

    country_found = any(
        re.search(r"(?<!\w)" + re.escape(alias) + r"(?!\w)", text)
        for alias in aliases
    )

    if not country_found:
        return "authorization_unspecified"

    not_required_patterns = [
    r"\bwork authorization is not required\b",
    r"\bwork authorization not required\b",
    r"\bno work authorization required\b",
    r"\bno\s+\S+\s+work authorization required\b",
]

    if any(re.search(p, text) for p in not_required_patterns):
        return "authorization_not_required"

    required_patterns = [
        r"\bwork authorization\b",
        r"\bauthorized to work\b",
        r"\beligible to work\b",
        r"\blegally eligible to work\b",
    ]

    if any(re.search(p, text) for p in required_patterns):
        return "authorization_required"

    return "authorization_unspecified"


def detect_country_remote_permission(
    description: str | None,
    country: str = "India",
) -> bool:
    """
    Detect explicit permission for candidates to work remotely
    from a particular country.
    """

    if not description:
        return False

    text = re.sub(r"<[^>]+>", " ", str(description).lower())
    text = " ".join(text.split())

    country = country.lower().strip()

    country_aliases = {
        "india": ["india"],
        "united states": ["united states", "u.s.", "us", "usa"],
        "canada": ["canada"],
        "united kingdom": ["united kingdom", "uk", "u.k."],
    }

    aliases = country_aliases.get(country, [country])

    for alias in aliases:
        country_pattern = (
            r"(?<!\w)" + re.escape(alias) + r"(?!\w)"
        )

        permission_patterns = [
            r"\bcandidates may work from\b",
            r"\bcandidates can work from\b",
            r"\bemployees may work from\b",
            r"\bmay work remotely from\b",
            r"\bcan work remotely from\b",
            r"\bremote work from\b",
            r"\bwork remotely from\b",
        ]

        for pattern in permission_patterns:
            if re.search(
                pattern + r"\s+" + country_pattern,
                text,
            ):
                return True

    return False


def detect_country_residence_restriction(
    description: str | None,
    country: str = "United States",
) -> str:
    """
    Detect whether a job explicitly restricts candidates
    to residing in a particular country.
    """

    if not description:
        return "residence_restriction_unspecified"

    text = re.sub(r"<[^>]+>", " ", str(description).lower())
    text = " ".join(text.split())

    country = country.lower().strip()

    country_aliases = {
        "united states": ["united states", "u.s.", "us", "usa"],
        "canada": ["canada"],
        "united kingdom": ["united kingdom", "uk", "u.k."],
        "india": ["india"],
    }

    aliases = country_aliases.get(country, [country])

    restriction_patterns = [
        r"\bonly available to candidates residing in\b",
        r"\bonly available to candidates based in\b",
        r"\bonly open to candidates in\b",
        r"\bmust reside in\b",
        r"\bmust be residing in\b",
        r"\bcandidates must be based in\b",
        r"\bonly candidates located in\b",
        r"\brestricted to candidates residing in\b",
        r"\byou must be based in\b",
        r"\bmust be based in\b",
    ]

    has_restriction = any(
        re.search(pattern, text)
        for pattern in restriction_patterns
    )

    if not has_restriction:
        return "residence_restriction_unspecified"

    for alias in aliases:
        country_pattern = (
            r"(?<!\w)"
            + re.escape(alias).replace(r"\ ", r"\s+")
            + r"(?!\w)"
        )

        if re.search(country_pattern, text):
            return "residence_restriction_confirmed"

    return "residence_restriction_unspecified"


def assess_job_eligibility(
    job_location: str | None,
    description: str | None,
    authorized_countries: list[str],
    requires_sponsorship_outside_authorized_countries: bool = True,
) -> dict:
    """
    Assess job eligibility using candidate authorization,
    job location, remote policy, and sponsorship evidence.
    """

    if not authorized_countries:
        return {
            "status": "Uncertain",
            "reason": "Candidate authorized countries are not specified.",
        }

    normalized_countries = [
        normalize_location(country)
        for country in authorized_countries
    ]

    location = normalize_location(job_location)
    remote_status = detect_remote_work(description)
    sponsorship_status = detect_sponsorship(description)

    # Check explicit employer hiring eligibility.
    hiring_status = detect_country_hiring_eligibility(
        description,
        country=normalized_countries[0],
    )

        # Explicit employer exclusion takes priority.
    if hiring_status == "hiring_country_excluded":
        return {
            "status": "Ineligible",
            "reason": (
                f"Employer explicitly states that it does not hire "
                f"employees in {normalized_countries[0].title()}."
            ),
            "remote_status": remote_status,
            "sponsorship_status": sponsorship_status,
            "hiring_status": hiring_status,
        }

    country_remote_permission = detect_country_remote_permission(
        description,
        country=normalized_countries[0],
    )


    # Detect country-specific work authorization and
    # residence restrictions for countries outside
    # the candidate's authorized countries.

    foreign_restrictions = []

    supported_countries = [
        "United States",
        "Canada",
        "United Kingdom",
    ]

    for country in supported_countries:
        if country.lower() in normalized_countries:
            continue

        authorization_status = detect_work_authorization_requirement(
            description,
            country=country,
        )

        residence_restriction_status = (
            detect_country_residence_restriction(
                description,
                country=country,
            )
        )

        if (
            authorization_status == "authorization_required"
            or residence_restriction_status == "residence_restriction_confirmed"
        ):
            foreign_restrictions.append(country)

    foreign_us_restriction = bool(foreign_restrictions)


    if (
        foreign_us_restriction
        and not (
            country_remote_permission
            and hiring_status == "hiring_country_confirmed"
        )
    ):
        restricted_countries = ", ".join(foreign_restrictions)

        if sponsorship_status == "sponsorship_available":
            return {
                "status": "Uncertain",
                "reason": (
                    f"Employer requires residence or work authorization "
                    f"in {restricted_countries}, but sponsorship is available. "
                    "Eligibility requires further verification."
                ),
                "remote_status": remote_status,
                "sponsorship_status": sponsorship_status,
                "hiring_status": hiring_status,
                "authorization_status": authorization_status,
                "residence_restriction_status": residence_restriction_status,
            }

        if sponsorship_status in (
            "sponsorship_unavailable",
            "sponsorship_unspecified",
        ):
            return {
                "status": "Ineligible",
                "reason": (
                    f"Employer requires residence or work authorization "
                    f"in {restricted_countries}, and sponsorship is unavailable "
                    "or not confirmed."
                ),
                "remote_status": remote_status,
                "sponsorship_status": sponsorship_status,
                "hiring_status": hiring_status,
                "authorization_status": authorization_status,
                "residence_restriction_status": residence_restriction_status,
            }



    # Worldwide remote requires explicit country confirmation.
    if remote_status == "worldwide_remote":
        if hiring_status == "hiring_country_confirmed":
            return {
                "status": "Eligible",
                "reason": (
                    f"Worldwide remote work is available and "
                    f"employer explicitly confirms hiring in "
                    f"{normalized_countries[0].title()}."
                ),
                "remote_status": remote_status,
                "sponsorship_status": sponsorship_status,
                "hiring_status": hiring_status,
            }

        return {
            "status": "Uncertain",
            "reason": (
                "Worldwide remote work is mentioned, but "
                "employer hiring eligibility for the candidate's "
                "country is not confirmed."
            ),
            "remote_status": remote_status,
            "sponsorship_status": sponsorship_status,
            "hiring_status": hiring_status,
        }


    # Worldwide location alone does not establish remote-work
    # eligibility in the candidate's country.
    if classify_location(job_location) == "worldwide":

        if (
            country_remote_permission
            and hiring_status == "hiring_country_confirmed"
        ):
            return {
                "status": "Eligible",
                "reason": (
                    "Employer explicitly permits remote work from "
                    f"{normalized_countries[0].title()} and confirms "
                    "hiring in that country."
                ),
                "remote_status": remote_status,
                "sponsorship_status": sponsorship_status,
                "hiring_status": hiring_status,
                "country_remote_permission": country_remote_permission,
            }

        return {
            "status": "Uncertain",
            "reason": (
                "Worldwide job location alone does not confirm "
                "remote-work eligibility in the candidate's country."
            ),
            "remote_status": remote_status,
            "sponsorship_status": sponsorship_status,
            "hiring_status": hiring_status,
            "country_remote_permission": country_remote_permission,
        }


    # Asia-region jobs require explicit country hiring confirmation.
    if classify_location(job_location) == "region":
        normalized_location = normalize_location(job_location)

        if normalized_location == "asia":
            if hiring_status == "hiring_country_confirmed":
                return {
                    "status": "Eligible",
                    "reason": (
                        "Employer explicitly confirms hiring in "
                        f"{normalized_countries[0].title()}."
                    ),
                    "remote_status": remote_status,
                    "sponsorship_status": sponsorship_status,
                    "hiring_status": hiring_status,
                }

            return {
                "status": "Uncertain",
                "reason": (
                    "The job is listed for Asia, but employer "
                    "hiring eligibility in the candidate's "
                    "country is not confirmed."
                ),
                "remote_status": remote_status,
                "sponsorship_status": sponsorship_status,
                "hiring_status": hiring_status,
            }

    # Check whether the job is explicitly restricted to another country.
    remote_status_value = remote_status

    if remote_status_value == "country_restricted_remote":
        country_compatibility = assess_location_compatibility(
            job_location,
            normalized_countries[0],
        )

        if country_compatibility == "Incompatible":
            if (
                requires_sponsorship_outside_authorized_countries
                and sponsorship_status == "sponsorship_available"
            ):
                return {
                    "status": "Uncertain",
                    "reason": "Foreign work location with sponsorship available; eligibility requires further verification.",
                    "remote_status": remote_status,
                    "sponsorship_status": sponsorship_status,
                }

            if sponsorship_status == "sponsorship_unavailable":
                return {
                    "status": "Ineligible",
                    "reason": "Job is restricted to a country where the candidate is not authorized to work, and sponsorship is unavailable.",
                    "remote_status": remote_status,
                    "sponsorship_status": sponsorship_status,
                }

    # Check whether the location is compatible with candidate authorization.
    compatibility_results = [
        assess_location_compatibility(job_location, country)
        for country in normalized_countries
    ]

        # Explicit remote permission from the candidate's country.
    if (
        "Incompatible" in compatibility_results
        and country_remote_permission
        and hiring_status == "hiring_country_confirmed"
    ):
        return {
            "status": "Eligible",
            "reason": (
                "Employer explicitly permits remote work from "
                f"{normalized_countries[0].title()} and confirms "
                "hiring in that country."
            ),
            "remote_status": remote_status,
            "sponsorship_status": sponsorship_status,
            "hiring_status": hiring_status,
            "country_remote_permission": country_remote_permission,
        }

    if "Compatible" in compatibility_results:
        if remote_status == "onsite_or_hybrid":
            return {
                "status": "Uncertain",
                "reason": (
                    "The job location appears compatible, but the "
                    "onsite or hybrid work arrangement requires "
                    "verification."
                ),
                "remote_status": remote_status,
                "sponsorship_status": sponsorship_status,
            }
        if remote_status == "remote_unspecified":
            return {
                "status": "Uncertain",
                "reason": "Location is compatible, but remote-work eligibility is not confirmed.",
                "remote_status": remote_status,
                "sponsorship_status": sponsorship_status,
            }

        return {
            "status": "Eligible",
            "reason": "Job location is compatible with candidate work authorization.",
            "remote_status": remote_status,
            "sponsorship_status": sponsorship_status,
        }

    if "Incompatible" in compatibility_results:
        if (
            requires_sponsorship_outside_authorized_countries
            and sponsorship_status == "sponsorship_available"
        ):
            return {
                "status": "Uncertain",
                "reason": "Job location requires foreign work authorization; sponsorship is available but eligibility needs verification.",
                "remote_status": remote_status,
                "sponsorship_status": sponsorship_status,
            }

        if sponsorship_status == "sponsorship_unavailable":
            return {
                "status": "Ineligible",
                "reason": "Job location is outside candidate authorized countries and sponsorship is unavailable.",
                "remote_status": remote_status,
                "sponsorship_status": sponsorship_status,
            }

    return {
        "status": "Uncertain",
        "reason": "Available job location and work authorization evidence is insufficient.",
        "remote_status": remote_status,
        "sponsorship_status": sponsorship_status,
    }



def detect_country_hiring_eligibility(
    description: str | None,
    country: str = "India",
) -> str:
    """
    Detect whether an employer explicitly confirms or excludes
    hiring employees in a particular country.
    """

    if not description:
        return "hiring_country_unspecified"

    text = re.sub(r"<[^>]+>", " ", str(description).lower())
    text = " ".join(text.split())

    country = country.lower().strip()

    country_aliases = {
        "india": ["india"],
        "united states": ["united states", "u.s.", "us", "usa"],
        "canada": ["canada"],
        "united kingdom": ["united kingdom", "uk", "u.k."],
    }

    aliases = country_aliases.get(country, [country])

    country_found = any(
        re.search(
            r"(?<!\w)" + re.escape(alias) + r"(?!\w)",
            text,
        )
        for alias in aliases
    )

    if not country_found:
        return "hiring_country_unspecified"

    excluded_patterns = [
        r"\bdo not hire\b",
        r"\bdoes not hire\b",
        r"\bnot hiring\b",
        r"\bnot available in\b",
        r"\bnot eligible in\b",
        r"\bexcluding\b",
        r"\bnot permitted in\b",
    ]

    for alias in aliases:
        country_pattern = (
            r"(?<!\w)" + re.escape(alias) + r"(?!\w)"
        )

        for pattern in excluded_patterns:
            if re.search(
                pattern + r".{0,50}" + country_pattern,
                text,
            ) or re.search(
                country_pattern + r".{0,50}" + pattern,
                text,
            ):
                return "hiring_country_excluded"

    confirmed_patterns = [
        r"\bhire employees in\b",
        r"\bhiring in\b",
        r"\bemployees based in\b",
        r"\bavailable in\b",
        r"\bopen to candidates in\b",
        r"\bwe hire in\b",
    ]

    for alias in aliases:
        country_pattern = (
            r"(?<!\w)" + re.escape(alias) + r"(?!\w)"
        )

        for pattern in confirmed_patterns:
            if re.search(
                pattern + r".{0,50}" + country_pattern,
                text,
            ) or re.search(
                country_pattern + r".{0,50}" + pattern,
                text,
            ):
                return "hiring_country_confirmed"

    return "hiring_country_unspecified"
