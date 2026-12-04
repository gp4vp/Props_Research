"""Run the one-off FanDuel props check. Prints the result only, never the key."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from props.odds_check import check_fanduel_props, load_api_key  # noqa: E402

if __name__ == "__main__":
    try:
        print(json.dumps(check_fanduel_props(load_api_key()), indent=2))
    except Exception as exc:  # never let a traceback show the request URL
        print(f"ODDS CHECK FAILED: {type(exc).__name__}: {exc if not hasattr(exc, 'request') else ''}")
        sys.exit(2)
