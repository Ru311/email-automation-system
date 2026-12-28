
from sqlalchemy import text
from database.database_helper import engine


def create_rfq(
    *,
    title,
    customer_email,
    customer_name,
    customer_thread_id,
    origin_message_id,
    company_name=None,
):
    """
    Create an RFQ record.

    If the customer thread already exists, return its existing RFQ ID.
    """

    with engine.begin() as conn:
        result = conn.execute(
            text("""
                INSERT INTO rfqs (
                    title,
                    customer_email,
                    customer_name,
                    company_name,
                    customer_thread_id,
                    origin_message_id
                )
                VALUES (
                    :title,
                    :customer_email,
                    :customer_name,
                    :company_name,
                    :customer_thread_id,
                    :origin_message_id
                )
                ON CONFLICT (customer_thread_id)
                DO NOTHING
                RETURNING rfq_id
            """),
            {
                "title": title,
                "customer_email": customer_email,
                "customer_name": customer_name,
                "company_name": company_name,
                "customer_thread_id": customer_thread_id,
                "origin_message_id": origin_message_id,
            },
        )

        rfq_id = result.scalar_one_or_none()

        if rfq_id is None:
            rfq_id = conn.execute(
                text("""
                    SELECT rfq_id
                    FROM rfqs
                    WHERE customer_thread_id = :thread_id
                """),
                {"thread_id": customer_thread_id},
            ).scalar_one()

        return rfq_id


def get_rfq_by_thread_id(thread_id):
    """Find an RFQ using its original customer thread ID."""

    with engine.connect() as conn:
        result = conn.execute(
            text("""
                SELECT *
                FROM rfqs
                WHERE customer_thread_id = :thread_id
            """),
            {"thread_id": thread_id},
        )

        row = result.mappings().first()
        return dict(row) if row else None


def get_rfq_by_id(rfq_id):
    """Fetch an RFQ using its RFQ ID."""

    with engine.connect() as conn:
        result = conn.execute(
            text("""
                SELECT *
                FROM rfqs
                WHERE rfq_id = :rfq_id
            """),
            {"rfq_id": rfq_id},
        )

        row = result.mappings().first()
        return dict(row) if row else None
