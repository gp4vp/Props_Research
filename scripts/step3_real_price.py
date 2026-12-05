"""Step 3: real-price test on the 27 timely saved FanDuel games. Run once; rules in DECISIONS.md."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from props.baseline import drop_zero_snap_games  # noqa: E402
from props.fanduel import fanduel_lines, match_names, timely_games  # noqa: E402
from props.realprice import estimate, favorites, grade, linesmate, pick_legs, summarise  # noqa: E402

REF = ROOT / "reference/old-codex/outputs/phase1d2"
OUT = ROOT / "data/processed"


def fmt(name, s):
    p = s["pooled"]
    lines = [f"{name}: {p['legs']} legs ({p['pushes']} pushes, {p['voids']} void/excluded) | hit {p['hit_rate']:.1%}"
             f" vs implied {p['avg_implied']:.1%} | edge {p['edge']*100:+.1f} pts (95% range "
             f"{p['edge_range'][0]*100:+.1f} to {p['edge_range'][1]*100:+.1f}) | P/L ${p['pnl']:+.2f} "
             f"(range {p['pnl_range'][0]:+.2f} to {p['pnl_range'][1]:+.2f}) | ROI {p['roi']:+.1%}"
             + ("  [TOO THIN TO READ]" if p["thin"] else "")]
    for m, x in s.items():
        if m != "pooled":
            lines.append(f"    {m}: {x['legs']} legs | hit {x['hit_rate']:.1%} vs implied {x['avg_implied']:.1%}"
                         f" | edge {x['edge']*100:+.1f} | P/L ${x['pnl']:+.2f}" + ("  [thin]" if x["thin"] else ""))
    return "\n".join(lines)


def main():
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                            cwd=ROOT).stdout.strip()
    plan = json.loads((REF / "pilot_plan.json").read_text())
    manifest = [json.loads(line) for line in (REF / "acquisition_manifest.jsonl").read_text().splitlines()
                if "/raw/odds/" in line]
    timely = timely_games(plan, manifest)
    late = sorted({g["game_id"] for g in plan["games"]} - set(timely))
    responses = {gid: json.loads((REF / "data" / path.split("raw/", 1)[1]).read_text())
                 for gid, path in timely.items()}
    lines = fanduel_lines(responses)

    sched = pd.read_parquet(ROOT / "data/raw/schedules.parquet").set_index("game_id")
    missing = [g for g in timely if g not in sched.index]
    if missing:
        raise RuntimeError(f"games not in schedule: {missing}")
    games = {g["game_id"]: g for g in plan["games"]}
    rosters = pd.read_parquet(ROOT / "data/raw/rosters_weekly.parquet")
    rosters = rosters[(rosters["season"] == 2026) & rosters["week"].isin([6, 7])]
    matched, match_report = match_names(lines, rosters, games)
    matched["gameday"] = matched["game_id"].map(sched["gameday"])

    pg_all = pd.read_parquet(OUT / "player_games.parquet")
    pg, _ = drop_zero_snap_games(pg_all)
    model = json.loads((ROOT / "models/v1.json").read_text())["model"]
    cands = estimate(matched, pg, model)

    results, legs_out = {}, []
    for version, col in [("v1", "p_over_v1"), ("v0_candidate", "p_over_v0")]:
        picks = pick_legs(cands, col)
        n = len(picks)
        sets = {version: picks, f"{version}_linesmate": linesmate(cands, pg, n),
                f"{version}_favorites": favorites(cands, n)}
        for name, legs in sets.items():
            g = grade(legs, pg_all)
            results[name] = summarise(g, games=sorted(timely))
            legs_out.append(g.assign(set=name))

    v1, lm, fav = (results["v1"]["pooled"]["edge"], results["v1_linesmate"]["pooled"]["edge"],
                   results["v1_favorites"]["pooled"]["edge"])
    go = v1 > 0 and v1 > lm and v1 > fav
    lo, hi = results["v1"]["pooled"]["edge_range"]
    verdict = ("GO" if go else "NO-GO") + (" (unclear: the range includes zero)" if lo <= 0 <= hi else "")

    counts = {"timely_games": len(timely), "excluded_games": late, "fanduel_player_lines": len(lines),
              "one_sided_lines": int(lines["one_sided"].sum()),
              "lines_by_market": lines["market"].value_counts().to_dict(),
              "matched_lines": match_report["matched"], "unmatched_names": match_report["unmatched"],
              "ambiguous_names": match_report["ambiguous"],
              "out_of_scope_or_abstained": match_report["matched"] - len(cands), "candidate_lines": len(cands),
              "abstained_under_3_games": int(sum(1 for r in matched.itertuples() if r.roster_position in
                                                 {"passing_yards": ["QB"], "rushing_yards": ["QB", "RB"],
                                                  "receiving_yards": ["RB", "WR", "TE"]}[r.market]) - len(cands))}
    OUT.mkdir(exist_ok=True)
    (OUT / "step3_results.json").write_text(json.dumps({"code_commit": commit, "verdict": verdict, "counts": counts,
                                                        "results": results}, indent=2, default=float))
    pd.concat(legs_out).to_csv(OUT / "step3_legs.csv", index=False)

    print(f"VERDICT (v1, GO rule): {verdict}")
    print(f"  v1 edge {v1*100:+.1f} pts vs LinesMate rule {lm*100:+.1f} and favorites rule {fav*100:+.1f}\n")
    print("COUNTS:", json.dumps(counts, default=str))
    for name in results:
        print(fmt(name, results[name]))


if __name__ == "__main__":
    main()
