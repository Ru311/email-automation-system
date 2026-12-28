
"""
RFQ handler service for processing confirmed RFQs.

This service handles forwarding, saving forwarded thread IDs,
labeling, and tracking processed emails.
"""

from gmail.forward_email import forward_email
from gmail.labels import label_thread
from database.rfq_repository import update_forwarded_thread_id
from utils.email_tracker import save_processed_email
from utils.thread_tracker import save_processed_thread
from utils.logger import logger


def handle_rfq(
    service,
    message_id: str,
    thread_id: str,
    sender_name: str,
    processed_label_id: str,
    review_needed: bool,
    rfq_id=None,
) -> None:
    """
    Handle a confirmed RFQ or review-needed email.

    Args:
        service: Gmail service instance.
        message_id: ID of the email message.
        thread_id: Original Gmail thread ID.
        sender_name: Display name of the sender.
        processed_label_id: Gmail label ID.
        review_needed: Flag indicating if review is needed.
        rfq_id: Database RFQ ID. None for review-needed emails.
    """

    # Forward email to team and get the new thread ID
    forwarded_thread_id = forward_email(
        service,
        message_id,
        sender_name,
        review_needed
    )

    logger.info("Forward email operation completed")

    # Update RFQ with the forwarded thread ID
    if rfq_id is not None and forwarded_thread_id:
        updated = update_forwarded_thread_id(
            rfq_id,
            forwarded_thread_id
        )

        if updated:
            logger.info(
                "RFQ %s updated with forwarded thread ID %s",
                rfq_id,
                forwarded_thread_id
            )
        else:
            logger.error(
                "Failed to update forwarded thread ID for RFQ %s",
                rfq_id
            )

    # Label original customer thread
    label_thread(service, thread_id, processed_label_id)

    # Track processed thread
    save_processed_thread(thread_id)
    logger.info("Thread labeled and marked processed")
    logger.info("----------------------------------------------")

    # Track individual message
    save_processed_email(message_id)

