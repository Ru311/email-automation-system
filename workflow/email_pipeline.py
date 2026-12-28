"""Email processing pipeline workflow.

This module orchestrates the complete email processing workflow:
1. Fetch recent emails
2. Parse email and thread
3. Apply filters and classification
4. Handle confirmed RFQs
5. Track processing status
"""

from database.insert_msg_id import mark_processed
from gmail.fetch_emails import fetch_last_day_emails
from gmail.labels import get_or_create_label
from gmail.parse_email import parse_email, parse_thread
from services.email_processor import process_email
from services.rfq_handler import handle_rfq
from services.fedex_handler import send_confirmation_for_fedex
from utils.email_tracker import is_processed, save_processed_email
from utils.sender_helper import get_sender_name
from utils.thread_tracker import is_thread_processed, save_processed_thread
from utils.logger import logger
from database.rfq_repository import create_rfq
from database.emails_repository import save_email

def run_email_pipeline(service, config: dict | None = None) -> None:
    """Run the complete email processing pipeline.

    Fetches recent emails, applies filters, classifies RFQs, and
    handles confirmed RFQs by forwarding and labeling.

    Args:
        service: Gmail service instance.
        config: Optional configuration dict with:
            - processed_label_name: Name for processed label (default: "AI_HANDLED")
            - review_label_name: Name for review label (default: "REVIEW_NEEDED")
    """
    if config is None:
        config = {}

    processed_label_name = config.get("processed_label_name", "AI_HANDLED")
    review_label_name = config.get("review_label_name", "REVIEW_NEEDED")

    # Fetch and initialize labels
    messages = fetch_last_day_emails(service)
    logger.info("Found %s emails", len(messages))

    processed_label_id = get_or_create_label(service, processed_label_name)
    review_label_id = get_or_create_label(service, review_label_name)

    # Process each email
    for msg in messages:
        thread_id = msg["threadId"]
        message_id = msg["id"]

        # # Skip if thread already processed
        # if is_thread_processed(thread_id):
        #     logger.info("[SKIP] Thread Already processed")
        #     continue

        # Mark in database to avoid duplicates
        inserted = mark_processed(message_id, thread_id)
        if not inserted:
            logger.info("[SKIP] Already inserted in database")
            continue

        # # Skip if message was already processed (local tracking)
        # if is_processed(message_id):
        #     logger.info("[SKIP] Message Already processed")
        #     continue

        # Parse email and thread
        conversation = parse_thread(service, thread_id)
        email = parse_email(service, message_id)

        # Extract email details
        subject = email["subject"]
        body = email["body"]
        sender_email = email["sender"]
        original_message_id = email.get("message_id")

        # logger.info("checking thread len = %s /n", len(conversation))
        # logger.info("checking body= %s /n", repr(body))
        if "This shipment is to be customs cleared by FEDEX or you propose/wish" in body and len(conversation) == 1:
            send_confirmation_for_fedex(
                service=service,
                message_id=message_id,
                thread_id=thread_id,
                processed_label_id=processed_label_id,
            )
            logger.info("FEDEX Mail detected, confirmation sent")
            continue

        # Process email through filters and classifier
        decision = process_email(
            email=email,
            conversation=conversation,
            subject=subject,
            sender_email=sender_email,
            body=body,
        )

        # If not processed, save status based on which filter rejected it
        if not decision.should_process:
            # Thread length filter: save thread only (to skip in other threads)
            if "Thread length" in decision.reason:
                save_processed_thread(thread_id)
            else:
                # All other filters: save message only (to skip this message)
                save_processed_email(message_id)
            continue

        # Email is confirmed RFQ - log thread debug info only for RFQs
        logger.info("[THREAD DEBUG] ThreadID=%s In-Reply-To=%s", thread_id, original_message_id)
        logger.info("[THREAD DEBUG] To=%s Subject=%s", sender_email, subject)

        # Extract sender name and handle it
        ai_sender_name = None
        if decision.ai_result:
            ai_sender_name = decision.ai_result.get("sender_name")

        sender_name = get_sender_name(
            ai_sender_name=ai_sender_name,
            sender_email=sender_email,
        )
        
        # Persist confirmed RFQs and their original emails
        rfq_id = None
        if decision.is_rfq:
            rfq_id = create_rfq(
                title=subject,
                customer_email=sender_email,
                customer_name=sender_name,
                customer_thread_id=thread_id,
                origin_message_id=message_id,
            )

            save_email(
                message_id=message_id,
                rfq_id=rfq_id,
                thread_id=thread_id,
                sender=sender_email,
                recipients=email.get("to"),
                subject=subject,
                body_text=body,
                classification="RFQ",
            )

            logger.info("RFQ saved successfully. RFQ ID=%s", rfq_id)

        # decide label for the mail
        if decision.is_rfq:
            label_id = processed_label_id
        else:
            label_id = review_label_id

        # Handle the RFQ
        handle_rfq(
            service=service,
            message_id=message_id,
            thread_id=thread_id,
            sender_name=sender_name,
            processed_label_id=label_id,
            review_needed= not decision.is_rfq,
            rfq_id=rfq_id,
        )



