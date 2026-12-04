"""Pull nflverse data via nflreadpy (loaders reused from the v0.1 audit) into a parquet cache."""
import json
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

import pandas as pd


def _loaders(seasons: list[int]) -> dict:
    import nflreadpy as nfl

    def ftn():
        # FTN charting starts in 2022 but a season may be missing; record it, don't fail.
        frames, missing = [], []
        for s in seasons:
            try:
                frames.append(nfl.load_ftn_charting([s]).to_pandas())
            except Exception as exc:  # noqa: BLE001 - upstream raises varied errors for absent files
                missing.append({"season": s, "error": type(exc).__name__})
        df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
        df.attrs["missing_seasons"] = missing
        return df

    return {
        "player_stats": lambda: nfl.load_player_stats(seasons, summary_level="week").to_pandas(),
        "schedules": lambda: nfl.load_schedules(seasons).to_pandas(),
        "snap_counts": lambda: nfl.load_snap_counts(seasons).to_pandas(),
        "injuries": lambda: nfl.load_injuries(seasons).to_pandas(),
        "rosters_weekly": lambda: nfl.load_rosters_weekly(seasons).to_pandas(),
        "ftn_charting": ftn,
        "ids": lambda: nfl.load_ff_playerids().to_pandas(),
    }


def load_raw(seasons: list[int], cache_dir: Path) -> dict[str, pd.DataFrame]:
    cache_dir.mkdir(parents=True, exist_ok=True)
    out, manifest = {}, {"retrieved_utc": datetime.now(timezone.utc).isoformat(),
                         "nflreadpy_version": version("nflreadpy"), "seasons": seasons, "rows": {}}
    for name, load in _loaders(seasons).items():
        df = load()
        out[name] = df
        manifest["rows"][name] = len(df)
        if df.attrs.get("missing_seasons"):
            manifest[f"{name}_missing_seasons"] = df.attrs["missing_seasons"]
        df.to_parquet(cache_dir / f"{name}.parquet", index=False)
    (cache_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))
    return out
