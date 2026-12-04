import numpy as np
import pandas as pd

from props.calibration import band_table, brier, verdict


def legs(probs, hits, market="receptions", plain=None):
    return pd.DataFrame({"market": market, "jeffreys": probs, "hit": hits,
                         "plain": plain if plain is not None else probs})


def test_sparse_band_pooled_toward_middle():
    df = legs([0.95] * 40 + [0.85] * 200, [1] * 240)
    t = band_table(df)
    assert list(t.band) == ["80-100%"]
    assert t.n.iloc[0] == 240


def test_full_bands_stay_separate():
    df = legs([0.35] * 100 + [0.65] * 100, [0] * 65 + [1] * 35 + [1] * 65 + [0] * 35)
    t = band_table(df).set_index("band")
    assert list(t.index) == ["30-40%", "60-70%"]
    assert np.isclose(t.loc["30-40%", "gap_points"], 0.0)


def test_sparse_middle_band_merges_across_50():
    df = legs([0.45] * 30 + [0.55] * 150, [0] * 180)
    assert list(band_table(df).band) == ["40-60%"]


def test_gap_in_points():
    df = legs([0.60] * 100, [1] * 66 + [0] * 34)
    t = band_table(df)
    assert np.isclose(t.gap_points.iloc[0], 6.0)
    v = verdict(df)
    assert v["markets"]["receptions"]["bands_pass"] is False


def test_brier_and_beats_plain():
    df = legs([0.5] * 100, [1, 0] * 50, plain=[1.0, 0.0] * 25 + [0.0, 1.0] * 25)
    assert np.isclose(brier(df, "jeffreys"), 0.25)
    assert np.isclose(brier(df, "plain"), 0.5)
    assert verdict(df)["markets"]["receptions"]["beats_plain"] is True


def test_overall_pass_requires_every_market():
    good = legs([0.5] * 100, [1, 0] * 50, plain=[1.0, 0.0] * 25 + [0.0, 1.0] * 25)
    bad = legs([0.6] * 100, [1] * 70 + [0] * 30, market="passing_yards")
    v = verdict(pd.concat([good, bad]))
    assert v["markets"]["receptions"]["pass"] is True
    assert v["markets"]["passing_yards"]["pass"] is False
    assert v["overall_pass"] is False


# ---------- Step 2a redo ----------
from props.calibration import choose_k  # noqa: E402


def k_legs():
    # hits/n chosen so a moderate k is calibrated: 4 of 5 over, really hits 60%
    return pd.DataFrame({"market": "receptions", "hits_prior_season": [4] * 200 + [1] * 200,
                         "n_prior_season": 5, "hit": [1] * 120 + [0] * 80 + [1] * 80 + [0] * 120})


def test_choose_k_minimises_worst_gap():
    k, table = choose_k(k_legs(), range(1, 41))
    # (4 + .5k)/(5 + k) = .6 and (1 + .5k)/(5 + k) = .4 -> k = 10
    assert k == 10
    assert table.set_index("k").loc[10, "worst_gap_points"] < 1


def test_choose_k_tie_prefers_smaller():
    df = pd.DataFrame({"market": "receptions", "hits_prior_season": [2] * 200, "n_prior_season": 4,
                       "hit": [1, 0] * 100})
    k, _ = choose_k(df, [3, 1, 2])  # every k gives exactly 0.5
    assert k == 1


def test_verdict_uses_given_column():
    df = legs([0.5] * 100, [1, 0] * 50, plain=[1.0, 0.0] * 25 + [0.0, 1.0] * 25)
    df["pulled"] = 0.9
    v = verdict(df, prob_col="pulled")
    assert v["markets"]["receptions"]["bands_pass"] is False
    assert np.isclose(v["markets"]["receptions"]["brier_jeffreys"], brier(df, "pulled"))
