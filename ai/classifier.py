from google import genai
import json
import time
from config import GEMINI_API_KEY
from utils.logger import logger

client = genai.Client(api_key=GEMINI_API_KEY)

def classify_email(email_text: str) -> dict:
    """Classify an email as RFQ or not and extract a sender name."""

    prompt = f"""
    You are a highly strict email classifier for a manufacturing company.

    Your task is to
    1. classify the email as one of: RFQ, NOT_RFQ, or REVIEW_NEEDED
    2. Extract the sender's name

    ---

    ## Definition of RFQ

    An RFQ is ONLY when:
    - The sender is explicitly asking for price, quotation, estimate, or costing
    - The request is specifically for PCB, Printed Circuit Boards, Boards, or Gerber Data manufacturing/fabrication

    ---

    ## HOW TO READ THE EMAIL

    Check the subject, body, signature, and any mention of attachments together. Real RFQs spread the intent and the product across these parts, so combine them.

    Pricing intent signals (any ONE is enough):
    - "request quotation", "RFQ", "please quote", "quote for", "quotation for", "share quotation"
    - "price", "pricing", "cost", "costing", "estimate", "unit price", "per piece"
    - Asks for NRE / tooling / setup charges, or lead time together with price
    - A list of items/quantities followed by a request for commercial terms

    PCB signals (any ONE is enough):
    - PCB, printed circuit board, bare board, boards, PCB fabrication/manufacturing
    - Gerber, gerber files, "attached gerber", drill files, ODB++, fab drawing
    - Fabrication specs: layers, copper thickness, solder mask, silkscreen, surface finish (ENIG/HASL), stackup, FR4, panelization, impedance control
    - A mention of an attached Gerber counts as an explicit PCB signal, even if the attachment itself is not visible to you

    ---

    ## DECISION PROCEDURE (follow in order)

    1. Is there a pricing intent signal?
    2. Is there a PCB signal?
    3. If BOTH are present -> RFQ (unless a NOT_RFQ condition below clearly applies, e.g. thanking for a quote, PO, invoice). Do NOT downgrade to REVIEW_NEEDED just because the wording differs from the example phrases.
    4. If only ONE is present, or the email is genuinely ambiguous/truncated -> REVIEW_NEEDED.
    5. If neither is present and a NOT_RFQ condition applies -> NOT_RFQ.

    Your label MUST be consistent with your own reason. If your reason concludes the email meets the RFQ definition, the classification MUST be RFQ.

    ---

    ## STRICT RULES

    ### Mark as RFQ ONLY IF:
    - Clear intent to get pricing or quotation
    - AND the product/service is explicitly PCB / Printed Circuit Board / Gerber Data related
    - Example phrases:
      - "please share quotation for PCB"
      - "need pricing for boards"
      - "quote for PCB"
      - "cost for PCB manufacturing"
      - "can you provide estimate for Gerber files"

    Full-email example:
    Subject: RFQ CAVLI_CQF712_V1.0-A1 - CMP Co. Limited
    Body: "Request quotation for: ... Please find the attached gerber. Include tooling/NRE, lead time, raw material details."
    -> RFQ (pricing intent = "Request quotation", PCB signal = "attached gerber")

    ### Mark as REVIEW_NEEDED ONLY IF one of these is true:
    This is the "unsure" bucket. It is a last resort, not a default.
    - Clear pricing/quotation intent, BUT no PCB signal exists anywhere (e.g. "need a quote for the assembly job we discussed" — could be PCB-related, unclear)
    - Pricing intent is present, but for a related/adjacent item (e.g. components, enclosures, assembly, stencils) where PCB context is implied but not stated
    - A PCB signal is present, but pricing intent is absent or ambiguous
    - Mixed content: partly an acknowledgment/follow-up, but also contains a new/unclear pricing ask
    - Vague, abbreviated, or truncated requests (e.g. forwarded thread with missing context) where you cannot tell whether both signals are present
    - Do NOT use REVIEW_NEEDED when BOTH pricing intent and a PCB signal are clearly present
    - Do NOT force these into NOT_RFQ just to be "conservative" — that's what this category is for

    ### Mark as NOT_RFQ if ANY of these clearly apply (and none of the REVIEW_NEEDED signals above are present):
    - Thanking for a quote
    - Reminding about past requests
    - Request is already being processed
    - Someone has acknowledged the request
    - Sending PO, invoice, payment, or confirmation
    - General inquiry without asking price
    - Internal email
    - Vendor communication
    - Job applications
    - Spam / newsletter

    ---

    ## IMPORTANT BEHAVIOR

    - Do NOT force a NOT_RFQ or RFQ verdict when you're genuinely unsure — use REVIEW_NEEDED instead
    - Do NOT assume intent beyond what's written
    - Do NOT classify based on keywords alone — but a missing PCB keyword with otherwise clear pricing intent is a REVIEW_NEEDED signal, not an automatic NOT_RFQ
    - Focus on intent, not exact wording

    ---

    ## SENDER NAME EXTRACTION RULES

    - Extract the person's name from signature or email content
    - Prefer names near:
      - "Regards"
      - "Thanks"
      - "Best"
    - Ignore:
      - Company names
      - Email addresses
      - Designations (Manager, Engineer, etc.)
    - Return a clean human name (1-3 words)
    - If not found -> return null

    ---
    ## OUTPUT FORMAT (STRICT JSON)

    Return ONLY valid JSON. Write "reason" BEFORE "classification" so the label follows from your reasoning.
    In "reason", always state: (a) the exact quote showing pricing intent or "none found", (b) the exact quote showing a PCB/Gerber signal or "none found", (c) which rule applied.

    {{
    "reason": "detailed explanation with evidence from the mail, give exact content",
    "classification": "RFQ" | "NOT_RFQ" | "REVIEW_NEEDED",
    "confidence": 0.0 to 1.0,
    "missing_signal": "if REVIEW_NEEDED, name the specific rule that wasn't clearly met (e.g. 'no explicit PCB/board mention', 'ambiguous pricing intent'); otherwise null",
    "sender_name": "string or null"
    }}

    ---

    ## EMAIL TO CLASSIFY:
    {email_text}
    """

    max_retries = 5

    for attempt in range(max_retries):
        try:
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt
            )
            text = response.text.strip()

            if text.startswith("```"):
                text = text.strip("```").replace("json", "").strip()

            result = json.loads(text)

            return {
                "classification": result.get("classification"),
                "confidence": float(result.get("confidence", 0.0)),
                "reason": result.get("reason", "No reason provided"),
                "missing_signal": result.get("missing_signal"),
                "sender_name": result.get("sender_name")
            }

        except Exception as e:
            if attempt < max_retries - 1:
                time.sleep(0.5 * (attempt + 1))
                continue

            logger.exception("AI classification failed after %s attempts", max_retries)
            return {
                "classification": None,
                "confidence": 0.0,
                "reason": f"AI parsing error: {str(e)}",
                "missing_signal": None,
                "sender_name": None,
            }
