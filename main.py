import threading

from flask import Flask, jsonify

from config import PROCESSED_LABEL_NAME, REVIEW_LABEL_NAME
from gmail.auth import get_gmail_service
from workflow.email_pipeline import run_email_pipeline
from utils.logger import logger

app = Flask(__name__)
job_lock = threading.Lock()
job_state = {
    "running": False,
}


def main() -> None:
    """Process recent inbox emails and apply the RFQ workflow."""
    service = get_gmail_service()

    # Run the email processing pipeline with configuration
    config = {
        "processed_label_name": PROCESSED_LABEL_NAME,
        "review_label_name": REVIEW_LABEL_NAME,
    }
    run_email_pipeline(service, config)

def _run_main_in_background():
    try:
        main()
    except Exception:
        logger.error("Automation failed")
    finally:
        with job_lock:
            job_state["running"] = False


def start_background_job():
    with job_lock:
        if job_state["running"]:
            return False

        job_state["running"] = True

    worker = threading.Thread(target=_run_main_in_background, daemon=True)
    worker.start()
    return True


@app.route("/", methods=["GET"])
def run():
    """Run the email processing job once via HTTP."""
    started = start_background_job()

    if started:
        return jsonify({
            "status": "accepted",
            "message": "Automation triggered successfully. Processing continues in background.",
        }), 202

    return jsonify({
        "status": "already_running",
        "message": "Automation is already processing in background.",
    }), 202

if __name__ == "__main__":
    main()
