"""
Fedex handler
This service encapsulates the actions taken when an email is
"""

from gmail.reply_to_fedex import reply_to_fedex
from gmail.labels import label_thread
from utils.email_tracker import save_processed_email
from utils.thread_tracker import save_processed_thread
from utils.logger import logger


def send_confirmation_for_fedex(
    service,
    message_id: str,
    thread_id: str,
    processed_label_id: str,
) -> None:
    """
    Args:
        service: Gmail service instance.
        message_id: ID of the email message.
        thread_id: ID of the email thread.
        processed_label_id: Gmail label ID for processed emails.
    """
    # Forward email to team
    reply_to_fedex(service, message_id)
    # TODO: to many nested functions, simplify it later
    logger.info("Sent confirmation email to FedEx (review flow)")

    # Label thread as processed
    label_thread(service, thread_id, processed_label_id)

    # Track as processed
    save_processed_thread(thread_id)
    logger.info("Thread labeled and marked processed")
    logger.info("----------------------------------------------")

    # Also track the individual message
    save_processed_email(message_id)

