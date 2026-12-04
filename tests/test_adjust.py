import numpy as np
import pandas as pd

from props.adjust import apply_block, fit_block


def sim(n=20000, coef=0.5, seed=1, market="receptions"):
    rng = np.random.default_rng(seed)
    base = rng.uniform(0.2, 0.8, n)
    x = rng.normal(0, 1, n)
    logit = np.log(base / (1 - base)) + coef * x
    y = (rng.uniform(size=n) < 1 / (1 + np.exp(-logit))).astype(float)
    return pd.DataFrame({"market": market, "base": base, "x": x, "hit": y})


def test_no_features_returns_base_unchanged():
    df = sim(1000)
    model = fit_block(df, [], "base")
    assert np.allclose(apply_block(df, model, "base"), df["base"])


def test_recovers_known_effect():
    df = sim()
    model = fit_block(df, ["x"], "base")
    c = model["receptions"]["coef"]["x"] / model["receptions"]["sd"]["x"]  # per raw unit
    assert abs(c - 0.5) < 0.1


def test_missing_feature_means_no_nudge():
    df = sim()
    model = fit_block(df, ["x"], "base")
    test = pd.DataFrame({"market": ["receptions"], "base": [0.4], "x": [np.nan]})
    assert np.isclose(apply_block(test, model, "base").iloc[0], 0.4)


def test_feature_absent_in_market_is_skipped():
    df = pd.concat([sim(2000), sim(2000, market="passing_yards").assign(x=np.nan)])
    model = fit_block(df, ["x"], "base")
    out = apply_block(df, model, "base")
    pas = df["market"] == "passing_yards"
    assert np.allclose(out[pas], df.loc[pas, "base"])
    assert not np.allclose(out[~pas], df.loc[~pas, "base"])
