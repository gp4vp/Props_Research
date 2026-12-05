"""Step 5: capture/pick/email for a due window (safe to run every 30 min). Prints status only, never secrets."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from props.live_run import run_windows  # noqa: E402

if __name__ == "__main__":
    try:
        print(json.dumps(run_windows(), default=str))
    except Exception as exc:  # a traceback could show a request URL (with the key)
        # Our own RuntimeError messages never contain URLs or secrets; other errors print the type only.
        print(f"LIVE RUN FAILED: {type(exc).__name__}: {exc if type(exc) is RuntimeError else ''}")
        sys.exit(2)
