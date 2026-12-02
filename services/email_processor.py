"""Email processor service for RFQ detection and filtering.

This service encapsulates the logic for determining whether an email
should be processed as an RFQ. It applies multiple filters and uses
AI classification when enabled.
"""

from config import COMPANY_DOMAINS, USE_AI_CLASSIFICATION
from ai.classifier import classify_email
from filters.email_filters import should_ignore
from utils.email_helpers import format_email_context, is_internal_email
from utils.thread_formatter import format_email_for_ai
from utils.logger import logger


class EmailProcessingDecision:
    """Result of processing an email through filters and classifier."""

    def __init__(
        self,
        should_process: bool,
        reason: str,
        is_rfq: bool = False,
        ai_result: dict | None = None,
    ):
        """Initialize a processing decision.

        Args:
            should_process: Whether the email should be processed further.
            reason: Human-readable reason for the decision.
            is_rfq: Whether the email was classified as an RFQ.
            ai_result: Full AI classifier result (if classification was run).
        """
        self.should_process = should_process
        self.reason = reason
        self.is_rfq = is_rfq
        self.ai_result = ai_result or {}


def process_email(
    email: dict,
    conversation: list,
    subject: str = "",
    sender_email: str = "",
    body: str = "",
) -> EmailProcessingDecision:
    """Process an email through filters and classification.

    Applies the following checks in order:
    1. Thread length must be 1 (first message in thread)
    2. Must not be from internal domains
    3. Must not match ignore keywords (finance, newsletters, etc.)
    4. Must be classified as RFQ (via AI or keyword matching)

    Args:
        email: Parsed email dict with subject, body, sender, etc.
        conversation: List of messages in the thread.
        subject: Email subject (for logging context).
        sender_email: Sender email address (for logging context).
        body: Email body (for logging context).

    Returns:
        EmailProcessingDecision with classification result and reason.
    """
    thread_length = len(conversation)
    context = format_email_context(subject, sender_email)

    # Check 1: Thread length must be exactly 1
    # Exception: Allow exhibition-related emails with short threads
    if thread_length != 1:
        if "A slightly unusual request — CMP PCB ( The Marketing House ) Vendor Code BEFORE Price Approval" in subject and thread_length < 3:
            logger.info("[INFO] Thread with Exhibition :: %s", context)
        else:
            reason = f"Thread length {thread_length} (expected 1)"
            logger.info("[SKIP] %s :: %s", reason, context)
            return EmailProcessingDecision(
                should_process=False,
                reason=reason,
            )

    # Check 2: Must not be internal email
    if is_internal_email(sender_email, COMPANY_DOMAINS):
        reason = "Internal email from company domain"
        logger.info("[SKIP] %s :: %s", reason, context)
        return EmailProcessingDecision(
            should_process=False,
            reason=reason,
        )

    # Check 3: Must not match ignore keywords
    if should_ignore(body):
        reason = "Matched ignore keywords (finance, newsletter, etc.)"
        logger.info("[SKIP] %s :: %s", reason, context)
        return EmailProcessingDecision(
            should_process=False,
            reason=reason,
        )

    logger.info("----------------------------------------------")
    logger.info("[PROCESSED]: Passed basic filters :: %s", context)

    # Check 4: AI classification
    ai_result = None
    is_rfq = False
    classification = None

    if USE_AI_CLASSIFICATION:
        logger.info("%s [AI] Sending email to classifier", context)

        email_text = format_email_for_ai(email)
        ai_result = classify_email(email_text)

        classification = ai_result.get("classification")
        ai_reason = ai_result.get("reason", "No reason provided")

        logger.info("%s [AI] RFQ=%s | Reason=%s", context, is_rfq, ai_reason)

    if classification == "NOT_RFQ" or classification is None:
        reason = "Not classified as RFQ by AI"
        logger.info("%s [FAIL] %s", context, reason)
        logger.info("----------------------------------------------")
        return EmailProcessingDecision(
            should_process=False,
            reason=reason,
            is_rfq=False,
            ai_result=ai_result,
        )

    elif classification == "REVIEW_NEEDED":
        reason = "Review Needed by company domain"
        logger.info("%s [Review Needed] %s", context, reason)
        logger.info("----------------------------------------------")
        return EmailProcessingDecision(
            should_process=True,
            reason=reason,
            is_rfq=False,
            ai_result=ai_result,
        )

    logger.info("%s [PASS] RFQ detected -> forwarding for review", context)
    return EmailProcessingDecision(
        should_process=True,
        reason="RFQ detected",
        is_rfq=True,
        ai_result=ai_result,
    )

