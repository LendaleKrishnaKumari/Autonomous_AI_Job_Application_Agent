
"""
Database manager for Autonomous AI Job Application Agent.

Responsible for:
- SQLite connection management
- Schema initialization
- Persistent storage for jobs, applications, contacts, emails, runs and memory
"""

import json
import sqlite3
from pathlib import Path
from contextlib import contextmanager

from config import settings
from intelligence.application_lifecycle import is_valid_transition


# ==========================================================
# DATABASE CONNECTION
# ==========================================================

DATABASE_PATH = settings.DATABASE_PATH


@contextmanager
def get_connection():
    """Provide a managed SQLite connection."""

    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DATABASE_PATH, timeout=30)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


# ==========================================================
# DATABASE INITIALIZATION
# ==========================================================

def init_db():
    """Create the database schema if it does not exist."""

    with get_connection() as conn:

        # --------------------------------------------------
        # JOBS
        # --------------------------------------------------
        conn.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_hash TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL,
                company TEXT,
                location TEXT,
                job_url TEXT,
                source TEXT,
                description TEXT,
                employment_type TEXT,
                salary TEXT,
                relevance_score REAL,
                score_breakdown TEXT,
                discovered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_seen_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                run_id INTEGER,
                FOREIGN KEY (run_id) REFERENCES runs(id)
            )
        """)

        # --------------------------------------------------
        # APPLICATIONS
        # --------------------------------------------------
        conn.execute("""
            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id INTEGER NOT NULL UNIQUE,
                status TEXT NOT NULL DEFAULT 'pending',
                application_method TEXT,
                applied_at TIMESTAMP,
                confirmation_reference TEXT,
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (job_id) REFERENCES jobs(id)
                    ON DELETE CASCADE
            )
        """)


        # --------------------------------------------------
        # APPLICATION STATUS HISTORY
        # --------------------------------------------------
        conn.execute("""
            CREATE TABLE IF NOT EXISTS application_status_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                application_id INTEGER NOT NULL,
                previous_status TEXT,
                new_status TEXT NOT NULL,
                notes TEXT,
                changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (application_id)
                    REFERENCES applications(id)
                    ON DELETE CASCADE
            )
        """)


        # --------------------------------------------------
        # CONTACTS
        # --------------------------------------------------
        conn.execute("""
            CREATE TABLE IF NOT EXISTS contacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                email TEXT NOT NULL UNIQUE,
                company TEXT,
                role TEXT,
                source TEXT,
                verified INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # --------------------------------------------------
        # EMAILS
        # --------------------------------------------------
        conn.execute("""
            CREATE TABLE IF NOT EXISTS emails (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                contact_id INTEGER,
                job_id INTEGER,
                subject TEXT,
                body TEXT,
                email_type TEXT,
                status TEXT DEFAULT 'draft',
                sent_at TIMESTAMP,
                response_received INTEGER DEFAULT 0,
                response_text TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (contact_id) REFERENCES contacts(id),
                FOREIGN KEY (job_id) REFERENCES jobs(id)
                    ON DELETE SET NULL
            )
        """)

                # --------------------------------------------------
        # EMAIL SCHEMA MIGRATION
        # --------------------------------------------------
        existing_email_columns = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(emails)"
            ).fetchall()
        }

        if "recipient_email" not in existing_email_columns:
            conn.execute(
                "ALTER TABLE emails ADD COLUMN recipient_email TEXT"
            )

        # --------------------------------------------------
        # RUN HISTORY
        # --------------------------------------------------
        conn.execute("""
            CREATE TABLE IF NOT EXISTS runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP,
                status TEXT DEFAULT 'running',
                jobs_scraped INTEGER DEFAULT 0,
                jobs_filtered INTEGER DEFAULT 0,
                jobs_scored INTEGER DEFAULT 0,
                applications_attempted INTEGER DEFAULT 0,
                emails_sent INTEGER DEFAULT 0,
                error_message TEXT
            )
        """)

        # --------------------------------------------------
        # AGENT MEMORY
        # --------------------------------------------------
        conn.execute("""
            CREATE TABLE IF NOT EXISTS agent_memory (
                memory_key TEXT PRIMARY KEY,
                memory_value TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

                # --------------------------------------------------
        # HR CONTACTS
        # --------------------------------------------------
        conn.execute("""
            CREATE TABLE IF NOT EXISTS hr_contacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                email TEXT NOT NULL,
                company TEXT,
                role TEXT,
                source TEXT,
                verified INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(email, company)
            )
        """)

        # --------------------------------------------------
        # DAILY STATISTICS
        # --------------------------------------------------
        conn.execute("""
            CREATE TABLE IF NOT EXISTS daily_stats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                stat_date DATE NOT NULL UNIQUE,
                run_id INTEGER,
                jobs_scraped INTEGER DEFAULT 0,
                jobs_filtered INTEGER DEFAULT 0,
                jobs_scored INTEGER DEFAULT 0,
                applications_attempted INTEGER DEFAULT 0,
                emails_sent INTEGER DEFAULT 0,
                hr_drips_sent INTEGER DEFAULT 0,
                failures INTEGER DEFAULT 0,
                duration_seconds REAL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (run_id) REFERENCES runs(id)
            )
        """)


        # --------------------------------------------------
        # DAILY STATISTICS SCHEMA MIGRATION
        # --------------------------------------------------
        existing_columns = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(daily_stats)"
            ).fetchall()
        }

        new_columns = {
            "eligible_jobs": "INTEGER DEFAULT 0",
            "manual_review_jobs": "INTEGER DEFAULT 0",
            "ineligible_jobs": "INTEGER DEFAULT 0",
            "intelligence_analyzed": "INTEGER DEFAULT 0",
            "average_job_fit_score": "REAL DEFAULT 0",
        }

        for column_name, column_type in new_columns.items():
            if column_name not in existing_columns:
                conn.execute(
                    f"ALTER TABLE daily_stats ADD COLUMN "
                    f"{column_name} {column_type}"
                )


        # --------------------------------------------------
        # DRIP OUTREACH
        # --------------------------------------------------
        conn.execute("""
            CREATE TABLE IF NOT EXISTS drip_outreach (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                hr_contact_id INTEGER NOT NULL,
                job_id INTEGER,
                follow_up_number INTEGER DEFAULT 1,
                subject TEXT,
                body TEXT,
                status TEXT DEFAULT 'draft',
                scheduled_at TIMESTAMP,
                sent_at TIMESTAMP,
                response_received INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (hr_contact_id)
                    REFERENCES hr_contacts(id),
                FOREIGN KEY (job_id)
                    REFERENCES jobs(id),
                UNIQUE(hr_contact_id, job_id, follow_up_number)
            )
        """)

        # --------------------------------------------------
        # INDEXES
        # --------------------------------------------------
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_jobs_company
            ON jobs(company)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_jobs_score
            ON jobs(relevance_score)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_applications_status
            ON applications(status)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_emails_status
            ON emails(status)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_hr_contacts_company
            ON hr_contacts(company)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_drip_outreach_status
            ON drip_outreach(status)
        """)

        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_daily_stats_date
            ON daily_stats(stat_date)
        """)

    print(f"Database initialized: {DATABASE_PATH}")



# ==========================================================
# BASIC DATABASE UTILITIES
# ==========================================================

def fetch_all(query, parameters=()):
    """Execute a SELECT query and return all rows."""

    with get_connection() as conn:
        return conn.execute(query, parameters).fetchall()


def fetch_one(query, parameters=()):
    """Execute a SELECT query and return one row."""

    with get_connection() as conn:
        return conn.execute(query, parameters).fetchone()


def execute_query(query, parameters=()):
    """Execute an INSERT, UPDATE or DELETE query."""

    with get_connection() as conn:
        cursor = conn.execute(query, parameters)
        return cursor.lastrowid


def get_table_counts():
    """Return the current row count for each core table."""

    tables = [
        "jobs",
        "applications",
        "contacts",
        "emails",
        "runs",
        "agent_memory",
    ]

    counts = {}

    with get_connection() as conn:
        for table in tables:
            counts[table] = conn.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

    return counts
# ==========================================================
# JOB OPERATIONS
# ==========================================================

def insert_job(job):
    """Insert a new job into the database.

    Returns:
        Inserted job ID if successful.
        None if the job already exists.
    """

    query = """
        INSERT OR IGNORE INTO jobs (
            job_hash,
            title,
            company,
            location,
            job_url,
            source,
            description,
            employment_type,
            salary
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """

    parameters = (
        job["job_hash"],
        job["title"],
        job.get("company"),
        job.get("location"),
        job.get("job_url"),
        job.get("source"),
        job.get("description"),
        job.get("employment_type"),
        job.get("salary"),
    )

    with get_connection() as conn:
        cursor = conn.execute(query, parameters)

        if cursor.rowcount == 0:
            return None

        return cursor.lastrowid


def get_job_by_hash(job_hash):
    """Retrieve a job using its unique hash."""

    return fetch_one(
        "SELECT * FROM jobs WHERE job_hash = ?",
        (job_hash,)
    )


def get_all_jobs():
    """Retrieve all stored jobs."""

    return fetch_all(
        "SELECT * FROM jobs ORDER BY discovered_at DESC"
    )


def update_job_last_seen(job_hash):
    """Update the timestamp when a job is seen again."""

    execute_query(
        """
        UPDATE jobs
        SET last_seen_at = CURRENT_TIMESTAMP
        WHERE job_hash = ?
        """,
        (job_hash,)
    )

def update_job_score(job_id, relevance_score, score_breakdown):
    """Update a job's relevance score and score breakdown."""

    execute_query(
        """
        UPDATE jobs
        SET relevance_score = ?,
            score_breakdown = ?
        WHERE id = ?
        """,
        (
            relevance_score,
            json.dumps(score_breakdown),
            job_id,
        ),
    )
# ==========================================================
# APPLICATION OPERATIONS
# ==========================================================

def create_application(job_id, status="pending", method=None, notes=None):
    """Create an application tracking record for a job."""

    query = """
        INSERT OR IGNORE INTO applications (
            job_id, status, application_method, notes
        )
        VALUES (?, ?, ?, ?)
    """

    with get_connection() as conn:
        cursor = conn.execute(
            query,
            (job_id, status, method, notes)
        )

        if cursor.rowcount == 0:
            return None

        return cursor.lastrowid



def update_application_status(job_id, status, notes=None):
    """
    Update an application's status and record its history
    atomically in a single database transaction.
    """

    with get_connection() as conn:

        application = conn.execute(
            """
            SELECT id, status
            FROM applications
            WHERE job_id = ?
            """,
            (job_id,),
        ).fetchone()

        if application is None:
            return False

        application_id = application["id"]
        previous_status = application["status"]

        if previous_status == status:
            return False

        cursor = conn.execute(
            """
            UPDATE applications
            SET status = ?,
                notes = COALESCE(?, notes),
                updated_at = CURRENT_TIMESTAMP
            WHERE job_id = ?
            """,
            (status, notes, job_id),
        )

        if cursor.rowcount == 0:
            return False

        conn.execute(
            """
            INSERT INTO application_status_history (
                application_id,
                previous_status,
                new_status,
                notes
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                application_id,
                previous_status,
                status,
                notes,
            ),
        )

        return True



def get_application_by_job_id(job_id):
    """Retrieve an application using its associated job ID."""

    return fetch_one(
        "SELECT * FROM applications WHERE job_id = ?",
        (job_id,)
    )



def transition_application_status(job_id, new_status, notes=None):
    """
    Perform a validated application lifecycle transition.

    Updates the application and records its status history
    atomically in one database transaction.

    Returns:
        True: Transition completed successfully.
        False: Application missing or transition invalid.
    """

    with get_connection() as conn:

        application = conn.execute(
            """
            SELECT id, status
            FROM applications
            WHERE job_id = ?
            """,
            (job_id,),
        ).fetchone()

        if application is None:
            return False

        application_id = application["id"]
        previous_status = application["status"]

        # Validate the lifecycle transition.
        if not is_valid_transition(previous_status, new_status):
            return False

        cursor = conn.execute(
            """
            UPDATE applications
            SET status = ?,
                notes = COALESCE(?, notes),
                applied_at = CASE
                    WHEN ? = 'applied'
                    THEN COALESCE(applied_at, CURRENT_TIMESTAMP)
                    ELSE applied_at
                END,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (new_status, notes, new_status, application_id),
        )

        if cursor.rowcount == 0:
            return False

        # Record the transition in the same transaction.
        conn.execute(
            """
            INSERT INTO application_status_history (
                application_id,
                previous_status,
                new_status,
                notes
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                application_id,
                previous_status,
                new_status,
                notes,
            ),
        )

        return True


# ==========================================================
# APPLICATION STATUS HISTORY OPERATIONS
# ==========================================================

def record_application_status_change(
    application_id,
    previous_status,
    new_status,
    notes=None,
):
    """Record an application status transition."""

    return execute_query(
        """
        INSERT INTO application_status_history (
            application_id,
            previous_status,
            new_status,
            notes
        )
        VALUES (?, ?, ?, ?)
        """,
        (
            application_id,
            previous_status,
            new_status,
            notes,
        ),
    )


def get_application_status_history(application_id):
    """Retrieve status history for one application."""

    return fetch_all(
        """
        SELECT *
        FROM application_status_history
        WHERE application_id = ?
        ORDER BY changed_at ASC, id ASC
        """,
        (application_id,),
    )


def get_all_application_status_history():
    """Retrieve status history for all applications."""

    return fetch_all(
        """
        SELECT
            history.*,
            applications.job_id
        FROM application_status_history AS history
        JOIN applications
            ON applications.id = history.application_id
        ORDER BY history.changed_at DESC, history.id DESC
        """
    )

# ==========================================================
# RUN TRACKING OPERATIONS
# ==========================================================

def start_run():
    """Create a new agent execution record."""

    return execute_query(
        """
        INSERT INTO runs (status)
        VALUES ('running')
        """
    )


def finish_run(
    run_id,
    status="completed",
    jobs_scraped=0,
    jobs_filtered=0,
    jobs_scored=0,
    applications_attempted=0,
    emails_sent=0,
    error_message=None,
):
    """Update an execution record when a run finishes."""

    execute_query(
        """
        UPDATE runs
        SET completed_at = CURRENT_TIMESTAMP,
            status = ?,
            jobs_scraped = ?,
            jobs_filtered = ?,
            jobs_scored = ?,
            applications_attempted = ?,
            emails_sent = ?,
            error_message = ?
        WHERE id = ?
        """,
        (
            status,
            jobs_scraped,
            jobs_filtered,
            jobs_scored,
            applications_attempted,
            emails_sent,
            error_message,
            run_id,
        )
    )


def get_latest_run():
    """Retrieve the most recent agent execution."""

    return fetch_one(
        """
        SELECT *
        FROM runs
        ORDER BY id DESC
        LIMIT 1
        """
    )


# ==========================================================
# PERSISTENT MEMORY OPERATIONS
# ==========================================================

def set_memory(key, value):
    """Save or update a persistent key-value memory."""

    execute_query(
        """
        INSERT INTO agent_memory (
            memory_key,
            memory_value,
            updated_at
        )
        VALUES (?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(memory_key)
        DO UPDATE SET
            memory_value = excluded.memory_value,
            updated_at = CURRENT_TIMESTAMP
        """,
        (key, str(value))
    )


def get_memory(key):
    """Retrieve a memory value using its key."""

    row = fetch_one(
        """
        SELECT memory_value
        FROM agent_memory
        WHERE memory_key = ?
        """,
        (key,)
    )

    return row["memory_value"] if row else None


def get_all_memory():
    """Retrieve all persistent memories."""

    return fetch_all(
        """
        SELECT *
        FROM agent_memory
        ORDER BY updated_at DESC
        """
    )


def delete_memory(key):
    """Delete a memory entry."""

    execute_query(
        "DELETE FROM agent_memory WHERE memory_key = ?",
        (key,)
    )



def create_email_draft(
    contact_id,
    recipient_email,
    job_id,
    subject,
    body,
    email_type,
):
    """Create and persist an application email draft."""

    return execute_query(
        """
        INSERT INTO emails (
            contact_id,
            recipient_email,
            job_id,
            subject,
            body,
            email_type,
            status
        )
        VALUES (?, ?, ?, ?, ?, ?, 'draft')
        """,
        (
            contact_id,
            recipient_email,
            job_id,
            subject,
            body,
            email_type,
        ),
    )


def create_drip_outreach(
    hr_contact_id,
    job_id,
    follow_up_number,
    subject,
    body,
):
    """Create and persist an HR drip outreach draft."""

    return execute_query(
        """
        INSERT INTO drip_outreach (
            hr_contact_id,
            job_id,
            follow_up_number,
            subject,
            body,
            status
        )
        VALUES (?, ?, ?, ?, ?, 'draft')
        """,
        (
            hr_contact_id,
            job_id,
            follow_up_number,
            subject,
            body,
        ),
    )



def upsert_daily_stats(
    stat_date,
    run_id,
    jobs_scraped,
    jobs_filtered,
    jobs_scored,
    applications_attempted,
    emails_sent,
    hr_drips_sent,
    failures,
    duration_seconds,
    eligible_jobs,
    manual_review_jobs,
    ineligible_jobs,
    intelligence_analyzed,
    average_job_fit_score,
):
    """Insert or update daily pipeline statistics."""

    return execute_query(
        """
        INSERT INTO daily_stats (
            stat_date,
            run_id,
            jobs_scraped,
            jobs_filtered,
            jobs_scored,
            applications_attempted,
            emails_sent,
            hr_drips_sent,
            failures,
            duration_seconds,
            eligible_jobs,
            manual_review_jobs,
            ineligible_jobs,
            intelligence_analyzed,
            average_job_fit_score
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(stat_date) DO UPDATE SET
            run_id = excluded.run_id,
            jobs_scraped = excluded.jobs_scraped,
            jobs_filtered = excluded.jobs_filtered,
            jobs_scored = excluded.jobs_scored,
            applications_attempted = excluded.applications_attempted,
            emails_sent = excluded.emails_sent,
            hr_drips_sent = excluded.hr_drips_sent,
            failures = excluded.failures,
            duration_seconds = excluded.duration_seconds,
            eligible_jobs = excluded.eligible_jobs,
            manual_review_jobs = excluded.manual_review_jobs,
            ineligible_jobs = excluded.ineligible_jobs,
            intelligence_analyzed = excluded.intelligence_analyzed,
            average_job_fit_score = excluded.average_job_fit_score
        """,
        (
            stat_date,
            run_id,
            jobs_scraped,
            jobs_filtered,
            jobs_scored,
            applications_attempted,
            emails_sent,
            hr_drips_sent,
            failures,
            duration_seconds,
            eligible_jobs,
            manual_review_jobs,
            ineligible_jobs,
            intelligence_analyzed,
            average_job_fit_score,
        ),
    )


def claim_email_draft(email_id, recipient_email):
    """Atomically claim a draft before sending it."""

    with get_connection() as conn:
        cursor = conn.execute(
            """
            UPDATE emails
            SET status = 'sending', recipient_email = ?
            WHERE id = ? AND status = 'draft'
            """,
            (recipient_email, email_id),
        )

        return cursor.rowcount == 1


def mark_email_sent(email_id, sent_at, recipient_email):
    """Mark an email as successfully sent."""

    return execute_query(
        """
        UPDATE emails
        SET status = 'sent', sent_at = ?, recipient_email = ?
        WHERE id = ? AND status = 'sending'
        """,
        (sent_at, recipient_email, email_id),
    )


def mark_email_failed(email_id):
    """Mark an email as failed after a sending error."""

    return execute_query(
        """
        UPDATE emails
        SET status = 'failed'
        WHERE id = ? AND status = 'sending'
        """,
        (email_id,),
    )
