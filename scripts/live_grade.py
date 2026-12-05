"""Step 5: grade open picks, update logs/summary.json; `--weekly` (Tuesday-afternoon run) sends the summary once per week; `--test-email` sends one test email and exits."""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from email.message import EmailMessage  # noqa: E402

from props.live_run import grade_and_summarise  # noqa: E402
from props.mailer import BANNER, send  # noqa: E402

if __name__ == "__main__":
    try:
        if "--test-email" in sys.argv:
            m = EmailMessage()
            m["Subject"] = f"{BANNER} | test email from the props tool"
            m.set_content(f"{BANNER}\n\nIf you can read this, the email setup works.\n\n{BANNER}")
            send(m, os.environ)
            print("test email sent")
        else:
            print(json.dumps(grade_and_summarise(weekly="--weekly" in sys.argv), default=str))
    except Exception as exc:
        print(f"GRADE RUN FAILED: {type(exc).__name__}: {exc if isinstance(exc, RuntimeError) else ''}")
        sys.exit(2)
