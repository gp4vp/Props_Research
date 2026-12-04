"""Stadium / roof table, sourced only from the nflverse schedule."""
import pandas as pd


def build_stadium_table(schedules: pd.DataFrame) -> pd.DataFrame:
    s = schedules.sort_values("gameday")
    rows = []
    for sid, g in s.groupby("stadium_id"):
        known = g["roof"].dropna()
        rows.append({
            "stadium_id": sid,
            "stadium": g["stadium"].iloc[-1],
            "roof_latest": known.iloc[-1] if len(known) else pd.NA,  # missing stays missing
            "roof_values": "|".join(sorted(known.unique())),
            "home_teams": "|".join(sorted(g["home_team"].dropna().unique())),
            "first_season": int(g["season"].min()),
            "last_season": int(g["season"].max()),
        })
    return pd.DataFrame(rows)
