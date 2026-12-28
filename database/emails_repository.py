
from sqlalchemy import text
from database.database_helper import engine


def save_email(
    *,
    message_id,
    rfq_id,
    thread_id,
    sender,
    recipients=None,
    subject=None,
    body_text=None,
    received_at=None,
    classification="RFQ",
):
    """
    Save an email associated with an RFQ.

    Duplicate message IDs are ignored.
    """

    with engine.begin() as conn:
        result = conn.execute(
            text("""
                INSERT INTO emails (
                    message_id,
                    rfq_id,
                    thread_id,
                    sender,
                    recipients,
                    subject,
                    body_text,
                    received_at,
                    classification
                )
                VALUES (
                    :message_id,
                    :rfq_id,
                    :thread_id,
                    :sender,
                    :recipients,
                    :subject,
                    :body_text,
                    :received_at,
                    :classification
                )
                ON CONFLICT (message_id)
                DO NOTHING
            """),
            {
                "message_id": message_id,
                "rfq_id": rfq_id,
                "thread_id": thread_id,
                "sender": sender,
                "recipients": recipients,
                "subject": subject,
                "body_text": body_text,
                "received_at": received_at,
                "classification": classification,
            },
        )

        return result.rowcount > 0


def get_email_by_message_id(message_id):
    """Fetch an email using its Gmail message ID."""

    with engine.connect() as conn:
        result = conn.execute(
            text("""
                SELECT *
                FROM emails
                WHERE message_id = :message_id
            """),
            {"message_id": message_id},
        )

        row = result.mappings().first()
        return dict(row) if row else None


def get_emails_by_rfq_id(rfq_id):
    """Fetch all emails associated with an RFQ."""

    with engine.connect() as conn:
        result = conn.execute(
            text("""
                SELECT *
                FROM emails
                WHERE rfq_id = :rfq_id
                ORDER BY received_at ASC NULLS LAST, created_at ASC
            """),
            {"rfq_id": rfq_id},
        )

        return [dict(row) for row in result.mappings().all()]
