"""Step 2b block walk: try each block once, in order; keep it only if it helps on the check seasons.

Keep rule (docs/DECISIONS.md, Step 2b pre-registration): overall Brier lower AND no market's worst band
gap larger, compared at 0.1-point precision.
"""
import pandas as pd

from props.adjust import apply_block, fit_block
from props.calibration import verdict


def overall_brier(v: dict) -> float:
    m = v["markets"].values()
    return sum(x["legs"] * x["brier_jeffreys"] for x in m) / sum(x["legs"] for x in m)


def keep_block(before: dict, after: dict) -> bool:
    if overall_brier(after) >= overall_brier(before):
        return False
    return all(round(after["markets"][k]["worst_gap_points"], 1) <= round(b["worst_gap_points"], 1)
               for k, b in before["markets"].items())


def walk_blocks(train: pd.DataFrame, test: pd.DataFrame, blocks: dict, base_col: str,
                cannot_keep: set = frozenset()) -> tuple[list[str], list[dict], dict]:
    kept, feats, log = [], [], []
    model = fit_block(train, [], base_col)
    current = verdict(test.assign(p=apply_block(test, model, base_col)), prob_col="p")
    for name, block_feats in blocks.items():
        trial = feats + block_feats
        trial_model = fit_block(train, trial, base_col)
        after = verdict(test.assign(p=apply_block(test, trial_model, base_col)), prob_col="p")
        if name in cannot_keep:
            decision = "untested (not kept)"
        else:
            decision = "kept" if keep_block(current, after) else "dropped"
        log.append({"block": name, "features": trial, "decision": decision,
                    "brier_before": overall_brier(current), "brier_after": overall_brier(after),
                    "worst_gap_before": {k: round(x["worst_gap_points"], 1) for k, x in current["markets"].items()},
                    "worst_gap_after": {k: round(x["worst_gap_points"], 1) for k, x in after["markets"].items()},
                    "coef": {m: x["coef"] for m, x in trial_model.items()}})
        if decision == "kept":
            kept.append(name)
            feats, model, current = trial, trial_model, after
    return kept, log, model
