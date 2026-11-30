"""Safely send approved application email drafts through Gmail SMTP."""

import logging
import ssl
import time
from datetime import datetime
from email.message import EmailMessage
from email.utils import parseaddr
from pathlib import Path
from smtplib import SMTP_SSL

from config import settings
from database import db_manager

logger = logging.getLogger(__name__)


def _valid_email(address):
    """Return True only for a basic, valid-looking email address."""
    if not address or not isinstance(address, str):
        return False

    name, parsed = parseaddr(address.strip())
    return bool(parsed and "@" in parsed and "." in parsed.rsplit("@", 1)[-1])


def _build_message(sender, recipient, subject, body, resume_path):
    """Build a plain-text email and attach the candidate resume."""
    message = EmailMessage()
    message["From"] = sender
    message["To"] = recipient
    message["Subject"] = subject
    message.set_content(body)

    path = Path(resume_path)
    if not path.is_file():
        raise FileNotFoundError(f"Resume file not found: {path}")

    message.add_attachment(
        path.read_bytes(),
        maintype="application",
        subtype="pdf",
        filename=path.name,
    )
    return message


def send_draft_email(email_id, smtp_factory=None, sleep_fn=None):
    """
    Send one approved draft.

    A draft must be linked to a verified contact. Real sending requires
    DRY_RUN=false and ENABLE_EMAIL_SENDING=true.
    SMTP can be mocked in tests using smtp_factory.
    """
    if settings.DRY_RUN:
        return {"sent": False, "reason": "DRY_RUN is enabled."}

    if not settings.ENABLE_EMAIL_SENDING:
        return {"sent": False, "reason": "Email sending is disabled."}

    sender = (settings.EMAIL_SENDER_ADDRESS or "").strip()
    password = (settings.GMAIL_APP_PASSWORD or "").strip()

    if not _valid_email(sender) or not password:
        return {"sent": False, "reason": "Gmail sender configuration is incomplete."}

    # Read draft and require a verified contact.
    row = db_manager.fetch_one(
        """
        SELECT e.id, e.job_id, e.subject, e.body, e.email_type,
               e.status, e.recipient_email, c.email AS contact_email,
               c.verified
        FROM emails e
        LEFT JOIN contacts c ON c.id = e.contact_id
        WHERE e.id = ?
        """,
        (email_id,),
    )

    if not row:
        return {"sent": False, "reason": "Email draft not found."}

    if row["status"] != "draft":
        return {"sent": False, "reason": f"Draft is not sendable (status: {row['status']})."}

    if not row["contact_email"] or not row["verified"]:
        return {"sent": False, "reason": "A linked, verified contact is required."}

    recipient = row["contact_email"].strip()

    if not _valid_email(recipient):
        return {"sent": False, "reason": "Verified contact has an invalid email address."}

    # If a recipient was explicitly stored on the draft, it must match
    # the verified contact to prevent sending to a changed/unexpected address.
    if row["recipient_email"] and row["recipient_email"].strip().lower() != recipient.lower():
        return {"sent": False, "reason": "Draft recipient does not match the verified contact."}

    if not row["subject"] or not row["body"]:
        return {"sent": False, "reason": "Draft subject or body is empty."}

    if row["email_type"] == "application" and not row["job_id"]:
        return {"sent": False, "reason": "Application email is missing its job reference."}

    # Enforce daily sending limit using the machine's local date.
    sent_today = db_manager.fetch_one(
        """
        SELECT COUNT(*) AS total
        FROM emails
        WHERE status = 'sent'
          AND date(sent_at) = date('now', 'localtime')
        """
    )
    if sent_today and sent_today["total"] >= settings.MAX_EMAILS_PER_DAY:
        return {"sent": False, "reason": "Daily email limit reached."}

    # Prevent another already-sent application email to the same recipient/job.
    if row["email_type"] == "application":
        duplicate = db_manager.fetch_one(
            """
            SELECT id FROM emails
            WHERE job_id = ?
              AND email_type = 'application'
              AND lower(recipient_email) = lower(?)
              AND status = 'sent'
            LIMIT 1
            """,
            (row["job_id"], recipient),
        )
        if duplicate:
            return {"sent": False, "reason": "An application email was already sent to this recipient for this job."}

    resume_path = settings.RESUME_PATH
    if not Path(resume_path).is_file():
        return {"sent": False, "reason": "Resume attachment is missing."}

    # Atomically claim the draft so concurrent runs cannot send it twice.
    with db_manager.get_connection() as conn:
        cursor = conn.execute(
            """
            UPDATE emails
            SET status = 'sending', recipient_email = ?
            WHERE id = ? AND status = 'draft'
            """,
            (recipient, email_id),
        )
        if cursor.rowcount != 1:
            return {"sent": False, "reason": "Draft is no longer available to send."}

    try:
        message = _build_message(
            sender,
            recipient,
            row["subject"],
            row["body"],
            resume_path,
        )

        smtp_class = smtp_factory or SMTP_SSL
        context = ssl.create_default_context()

        with smtp_class(
            "smtp.gmail.com",
            465,
            context=context,
        ) as smtp:
            smtp.login(sender, password)
            smtp.send_message(message)

        sent_at = datetime.now().astimezone().isoformat(timespec="seconds")
        db_manager.execute_query(
            """
            UPDATE emails
            SET status = 'sent', sent_at = ?, recipient_email = ?
            WHERE id = ? AND status = 'sending'
            """,
            (sent_at, recipient, email_id),
        )

        logger.info("Email draft %s sent successfully.", email_id)

        delay = max(0, settings.EMAIL_DELAY_SECONDS)
        if sleep_fn is not None and delay:
            sleep_fn(delay)

        return {
            "sent": True,
            "email_id": email_id,
            "recipient": recipient,
        }

    except Exception as error:
        logger.exception("Failed to send email draft %s.", email_id)
        db_manager.execute_query(
            """
            UPDATE emails
            SET status = 'failed'
            WHERE id = ? AND status = 'sending'
            """,
            (email_id,),
        )
        return {"sent": False, "reason": str(error)}
