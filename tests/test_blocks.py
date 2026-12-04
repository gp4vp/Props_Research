import numpy as np
import pandas as pd

from props.blocks import keep_block, walk_blocks


def v(*markets):
    """markets: (name, legs, brier, worst_gap)."""
    return {"markets": {n: {"legs": k, "brier_jeffreys": b, "worst_gap_points": w} for n, k, b, w in markets}}


def test_keep_needs_lower_brier():
    before = v(("r", 100, 0.250, 4.0))
    assert keep_block(before, v(("r", 100, 0.249, 4.0))) is True
    assert keep_block(before, v(("r", 100, 0.251, 3.0))) is False


def test_keep_rejects_any_worse_market_band():
    before = v(("r", 100, 0.250, 4.0), ("p", 100, 0.250, 9.0))
    assert keep_block(before, v(("r", 100, 0.240, 4.2), ("p", 100, 0.240, 8.0))) is False
    assert keep_block(before, v(("r", 100, 0.240, 4.04), ("p", 100, 0.240, 8.0))) is True  # 0.1-pt precision


def sim(n, seed):
    rng = np.random.default_rng(seed)
    base = rng.uniform(0.3, 0.7, n)
    x1, x2 = rng.normal(0, 1, n), rng.normal(0, 1, n)
    logit = np.log(base / (1 - base)) + 0.8 * x1
    hit = (rng.uniform(size=n) < 1 / (1 + np.exp(-logit))).astype(float)
    return pd.DataFrame({"market": "receptions", "base": base, "plain": base, "x1": x1, "x2": x2, "hit": hit})


def test_kept_features_carry_into_next_block():
    blocks = {"b1": ["x1"], "b2": ["x2"]}
    kept, log, _ = walk_blocks(sim(200000, 1), sim(200000, 2), blocks, "base")
    assert kept[0] == "b1"
    assert log[1]["features"] == ["x1", "x2"]


def test_cannot_keep_block_is_logged_untested():
    kept, log, _ = walk_blocks(sim(5000, 1), sim(5000, 2), {"b1": ["x1"]}, "base", cannot_keep={"b1"})
    assert kept == [] and log[0]["decision"] == "untested (not kept)"
