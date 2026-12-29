"""A points table: smoothed past win rates per group, combined by logistic regression.

Pairs such as violation+precinct are measured against the violation itself, so a missing or rare pair
adds nothing and the answer falls back to the ticket type.
"""
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from .data import KEYS

SMOOTH = 40       # a group needs roughly this many hearings before its own rate counts more than its parent's


def logit(p):
    return np.log(p / (1 - p))


def rates(key, win, prior):
    """Win rate per group, pulled towards `prior` (one number, or one per ticket)."""
    g = win.groupby(key).agg(["sum", "count"])
    p = prior if np.isscalar(prior) else prior.groupby(key).first()
    return (g["sum"] + SMOOTH * p) / (g["count"] + SMOOTH)


def build_tables(d, keys, prior):
    t = {"violation": rates(d["k:violation"], d.win, prior)}
    parent = d["k:violation"].map(t["violation"])
    for k in keys:
        if k != "violation":
            t[k] = rates(d["k:" + k], d.win, parent if "+" in k else prior)
    return t


def inputs(d, tables, keys, prior):
    base = logit(prior)
    kind = logit(d["k:violation"].map(tables["violation"]).astype(float).fillna(prior)) - base
    cols = []
    for k in keys:
        if k == "violation":
            cols.append(kind)
        else:
            own = logit(d["k:" + k].map(tables[k]).astype(float)) - base
            cols.append((own - kind if "+" in k else own).fillna(0))
    return np.column_stack(cols)


def out_of_fold(d, keys, prior, folds=5, seed=0):
    """Inputs for training, where a ticket never sees its own result."""
    fold, x = np.random.RandomState(seed).randint(0, folds, len(d)), np.zeros((len(d), len(keys)))
    for i in range(folds):
        x[fold == i] = inputs(d[fold == i], build_tables(d[fold != i], keys, prior), keys, prior)
    return x


class PointsTable:
    def __init__(self, keys=None, forward=True):
        self.forward = forward
        self.keys = list(keys or KEYS)

    def fit(self, d):
        """Weights are learned on the newest third of the tickets with rates from the older two thirds.

        Win rates have been falling, so this teaches the weights how well slightly old rates hold up later.
        """
        d = d.sort_values("date", kind="stable")
        cut = d.date.iloc[int(len(d) * 2 / 3)] if self.forward else None
        self.prior = float(d.win.mean())
        if cut is not None and (d.date < cut).any():
            old, new = d[d.date < cut], d[d.date >= cut]
            x, y = inputs(new, build_tables(old, self.keys, self.prior), self.keys, self.prior), new.win
        else:
            x, y = out_of_fold(d, self.keys, self.prior), d.win
        self.lr = LogisticRegression(max_iter=1000).fit(x, y)
        self.tables = build_tables(d, self.keys, self.prior)
        self.counts = {k: d["k:" + k].value_counts() for k in self.keys}
        return self

    def predict(self, d):
        return self.lr.predict_proba(inputs(d, self.tables, self.keys, self.prior))[:, 1]
