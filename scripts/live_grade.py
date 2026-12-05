"""Step 5: grade open picks, update logs/summary.json; `--weekly` (Tuesday-afternoon run) sends the summary once per week; `--test-issue` opens one test issue and exits."""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from props.live_run import grade_and_summarise  # noqa: E402
from props.notify import BANNER, MENTION, post_issue  # noqa: E402

if __name__ == "__main__":
    try:
        if "--test-issue" in sys.argv:
            url = post_issue((f"{BANNER} | test issue from the props tool",
                              f"{MENTION} {BANNER}\n\nIf you can read this, delivery works. You can close this issue."),
                             os.environ)
            print(f"test issue created: {url}")
        else:
            print(json.dumps(grade_and_summarise(weekly="--weekly" in sys.argv), default=str))
    except Exception as exc:
        print(f"GRADE RUN FAILED: {type(exc).__name__}: {exc if isinstance(exc, RuntimeError) else ''}")
        sys.exit(2)
