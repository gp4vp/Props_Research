"""Step 2b nudge: per market, logit(p) = logit(p_base) + sum(c * z), fitted on 2023 with logit(p_base) as a
fixed offset and no intercept. z = feature standardised with the training mean/SD. Missing z = no nudge.
"""
import numpy as np
import pandas as pd

EPS = 1e-6


def _logit(p):
    p = np.clip(np.asarray(p, float), EPS, 1 - EPS)
    return np.log(p / (1 - p))


def _z(df, model_m):
    cols = list(model_m["coef"])
    z = np.zeros((len(df), len(cols)))
    for j, f in enumerate(cols):
        z[:, j] = ((df[f] - model_m["mean"][f]) / model_m["sd"][f]).fillna(0.0).to_numpy(float)
    return z


def fit_block(train: pd.DataFrame, features: list[str], base_col: str) -> dict:
    model = {}
    for market, q in train.groupby("market"):
        usable = [f for f in features if q[f].notna().any() and q[f].std() > 0]
        m = {"mean": {f: float(q[f].mean()) for f in usable}, "sd": {f: float(q[f].std()) for f in usable},
             "coef": {f: 0.0 for f in usable}}
        if usable:
            q = q.dropna(subset=["hit"])
            z, off, y = _z(q, m), _logit(q[base_col]), q["hit"].to_numpy(float)
            b = np.zeros(z.shape[1])
            for _ in range(50):  # Newton steps for logistic regression with an offset
                p = 1 / (1 + np.exp(-(off + z @ b)))
                step = np.linalg.solve(z.T @ (z * (p * (1 - p))[:, None]) + 1e-9 * np.eye(len(b)), z.T @ (y - p))
                b += step
                if np.abs(step).max() < 1e-10:
                    break
            m["coef"] = dict(zip(usable, map(float, b)))
        model[market] = m
    return model


def apply_block(legs: pd.DataFrame, model: dict, base_col: str) -> pd.Series:
    out = legs[base_col].to_numpy(float).copy()
    markets = legs["market"].to_numpy()
    for market in pd.unique(markets):
        m = model.get(market)
        if not m or not m["coef"]:
            continue
        pos = np.flatnonzero(markets == market)  # by position: works even with a repeated index
        q = legs.iloc[pos]
        eta = _logit(q[base_col]) + _z(q, m) @ np.array(list(m["coef"].values()))
        out[pos] = 1 / (1 + np.exp(-eta))
    return pd.Series(out, index=legs.index)
