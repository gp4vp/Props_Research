"""Step 5: capture/pick/post for a due window. Prints status only, never secrets.

--wait-max N: if the next capture is within N minutes, wait for it on the runner (GitHub's own timer drops and
delays runs by hours). Writes chain=true to $GITHUB_OUTPUT when the workflow should start the next run.
"""
import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from props.live_run import wait_and_run  # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--wait-max", type=float, default=0)
    args = ap.parse_args()
    try:
        report, chain = wait_and_run(args.wait_max)
        print(json.dumps(report, default=str))
    except Exception as exc:  # a traceback could show a request URL (with the key)
        # Our own RuntimeError messages never contain URLs or secrets; other errors print the type only.
        print(f"LIVE RUN FAILED: {type(exc).__name__}: {exc if type(exc) is RuntimeError else ''}")
        sys.exit(2)
    print(f"chain={'true' if chain else 'false'}")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"chain={'true' if chain else 'false'}\n")
