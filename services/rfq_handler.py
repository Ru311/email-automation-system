"""RFQ handler service for processing confirmed RFQs.

This service encapsulates the actions taken when an email is confirmed
as an RFQ: forwarding to team, labeling, and tracking.
"""

from gmail.forward_email import forward_email
from gmail.labels import label_thread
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
) -> None:
    """Handle a confirmed RFQ: forward, label, and track.

    Args:
        service: Gmail service instance.
        message_id: ID of the email message.
        thread_id: ID of the email thread.
        sender_name: Display name of the sender.
        processed_label_id: Gmail label ID for processed emails.
        review_needed: Flag indicating if review is needed.
    """
    # Forward email to team
    forward_email(service, message_id, sender_name, review_needed)
    logger.info("Forwarded email (review flow)")

    # Label thread as processed
    label_thread(service, thread_id, processed_label_id)

    # Track as processed
    save_processed_thread(thread_id)
    logger.info("Thread labeled and marked processed")
    logger.info("----------------------------------------------")

    # Also track the individual message
    save_processed_email(message_id)

