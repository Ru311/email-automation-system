from gmail.parse_email import parse_email
from gmail.send_reply import send_reply
from utils.logger import logger


def reply_to_fedex(service, message_id):
    """Reply to a FedEx email with customs clearance confirmation.

    Args:
        service: Gmail service instance.
        message_id: ID of the message to reply to.
    """
    # Parse the email to extract required details
    email = parse_email(service, message_id)

    # Extract email information
    sender_email = email["sender"]
    subject = email["subject"]
    to_emails = email["to"]
    cc_emails = email["cc"]
    message_id_header = email["message_id"]
    references_header = email["references"]
    thread_id = email.get("gmail_id")  # Gmail message ID can be used, but we need thread_id

    # Get the thread_id from the message
    msg = service.users().messages().get(
        userId="me",
        id=message_id,
        format="minimal"
    ).execute()
    thread_id = msg.get("threadId")

    # Build the reply body
    body = (
        "Yes. This shipment is to be customs cleared by FEDEX\n\n"
        "Thanks,\n"
        "Girish Vaikar"
    )

    # Add support and sales team to CC
    cc_email_list = "support@themarketinghouse.in, sales1@themarketinghouse.in"

    # Send the reply
    send_reply(
        service=service,
        to_email=sender_email,
        subject=subject,
        body=body,
        thread_id=thread_id,
        cc_email=cc_email_list,
        original_message_id=message_id_header,
        reference=references_header
    )

    logger.info(f"Replied to FedEx email from {sender_email}")
