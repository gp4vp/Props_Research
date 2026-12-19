"""Step 5: grade open picks, update logs/summary.json; `--weekly` (Tuesday-afternoon run) sends the summary once per week; `--test-issue` opens one test issue and exits."""
import json
import os
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from props.live_run import CHAIN_HORIZON, capture_wait_minutes, grade_and_summarise  # noqa: E402
from props.notify import BANNER, MENTION, post_issue  # noqa: E402

if __name__ == "__main__":
    test_issue = "--test-issue" in sys.argv
    try:
        if test_issue:
            url = post_issue((f"{BANNER} | test issue from the props tool",
                              f"{MENTION} {BANNER}\n\nIf you can read this, delivery works. You can close this issue."),
                             os.environ)
            print(f"test issue created: {url}")
        else:
            print(json.dumps(grade_and_summarise(weekly="--weekly" in sys.argv), default=str))
    except Exception as exc:
        print(f"GRADE RUN FAILED: {type(exc).__name__}: {exc if isinstance(exc, RuntimeError) else ''}")
        sys.exit(2)
    finally:
        if not test_issue and os.environ.get("GITHUB_OUTPUT"):
            try:
                chain = bool(capture_wait_minutes(pd.Timestamp.now(tz="UTC"), wait_max=330, horizon=CHAIN_HORIZON))
                with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                    f.write(f"chain={'true' if chain else 'false'}\n")
            except Exception:  # noqa: BLE001
                pass
