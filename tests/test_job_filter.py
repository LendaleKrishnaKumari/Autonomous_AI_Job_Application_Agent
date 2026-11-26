from scoring.job_filter import filter_jobs


def create_job(
    title,
    company,
    score,
    experience="entry-level",
    description="Python developer position",
    url="",
    location="India",
):
    return {
        "title": title,
        "company": company,
        "description": description,
        "location": location,
        "url": url,
        "match_score": score,
        "match_details": {
            "experience": {
                "experience_category": experience
            }
        },
    }


def test_job_filter():

    jobs = [
        # Eligible job
        create_job(
            "Python Developer",
            "Company A",
            85,
            url="https://example.com/job1",
        ),

        # Score below threshold
        create_job(
            "Java Developer",
            "Company B",
            25,
            url="https://example.com/job2",
        ),

        # Senior role
        create_job(
            "Senior AI Engineer",
            "Company C",
            90,
            experience="senior",
            url="https://example.com/job3",
        ),

        # Missing description
        create_job(
            "ML Engineer",
            "Company D",
            80,
            description="",
            url="https://example.com/job4",
        ),

        # Duplicate of first job
        create_job(
            "Python Developer",
            "Company A",
            85,
            url="https://example.com/job1",
        ),

        # Another eligible job
        create_job(
            "Data Scientist",
            "Company E",
            70,
            url="https://example.com/job5",
        ),
    ]

    filtered = filter_jobs(jobs)

    print("\n========== JOB FILTER RESULTS ==========\n")

    for job in filtered:
        print(
            f"{job['title']} | "
            f"{job['company']} | "
            f"Score: {job['match_score']}"
        )

    # Expected qualified jobs
    assert len(filtered) == 2

    assert filtered[0]["title"] == "Python Developer"
    assert filtered[1]["title"] == "Data Scientist"

    # All retained jobs must meet minimum score
    assert all(job["match_score"] >= 40 for job in filtered)

    # Senior jobs must be rejected
    assert all(
        job["match_details"]["experience"]["experience_category"] != "senior"
        for job in filtered
    )

    # Duplicate jobs must be removed
    urls = [job["url"] for job in filtered]
    assert len(urls) == len(set(urls))

    print("\nAll job filtering tests passed!")


if __name__ == "__main__":
    test_job_filter()
