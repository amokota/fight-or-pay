"""Train on 12 months, wait 60 days, then score tickets written after that. Writes reports/metrics.json.

The 60 days stand for hearings that would not be decided yet. The 12 months and the way the weights are
learned were chosen on 2025. The first half of 2026 was then scored once with that choice.
"""
import json
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import brier_score_loss, roc_auc_score as auc
from fop.data import load
from fop.model import PointsTable, build_tables, inputs, out_of_fold


def boosted(tr, te):
    """A stronger, harder to explain model on the same facts plus fine, weekday and month."""
    m = PointsTable(); prior = float(tr.win.mean())
    extra = lambda d: np.column_stack([d.fine, d.date.dt.day_of_week, d.date.dt.month])
    b = HistGradientBoostingClassifier(max_iter=200, learning_rate=.06, random_state=0).fit(np.hstack([out_of_fold(tr, m.keys, prior), extra(tr)]), tr.win)
    return b.predict_proba(np.hstack([inputs(te, build_tables(tr, m.keys, prior), m.keys, prior), extra(te)]))[:, 1]


def check(d, start, end):
    te = d[d.date.between(start, end)]
    last = pd.Timestamp(start) - pd.Timedelta(days=60)
    tr = d[(d.date < last) & (d.date >= last - pd.DateOffset(months=12))]
    m = PointsTable().fit(tr); p = m.predict(te); rule = te["k:violation"].map(m.tables["violation"]).fillna(m.prior)
    q = pd.qcut(pd.Series(p).rank(method="first"), 10, labels=False)
    bands = pd.cut(p, [0, .2, .35, 1], labels=["low", "fair", "good"])
    out = {"train": len(tr), "test": len(te), "won_pct": 100 * te.win.mean(), "auc_points_table": auc(te.win, p), "auc_violation_rate_only": auc(te.win, rule),
           "auc_boosted_trees": auc(te.win, boosted(tr, te)), "brier": brier_score_loss(te.win, p), "brier_violation_rate_only": brier_score_loss(te.win, rule),
           "won_pct_by_predicted_tenth": (te.win.groupby(q.values).mean() * 100).tolist(), "predicted_pct_by_tenth": (pd.Series(p).groupby(q.values).mean() * 100).tolist(),
           "bands": {b: {"share_pct": 100 * (bands == b).mean(), "won_pct": 100 * te.win[bands == b].mean()} for b in ["low", "fair", "good"]}}
    out["bands"]["good"]["predicted_pct"] = 100 * p[bands == "good"].mean()
    return out


if __name__ == "__main__":
    d = load()
    print(d.groupby(d.date.dt.to_period("Q")).win.agg(["size", "mean"]).round(3).T.to_string())
    out = {"first half of 2025": check(d, "2025-01-01", "2025-06-30"), "second half of 2025": check(d, "2025-07-01", "2025-12-31"),
           "first half of 2026": check(d, "2026-01-01", "2026-06-30")}
    meter = d[d.violation == "FAIL TO DSPLY MUNI METER RECPT"]
    out["trend"] = {"all_tickets_won_pct": {str(k): 100 * v for k, v in d.groupby(d.date.dt.year).win.mean().items()},
                    "meter_receipt_won_pct": {str(k): 100 * v for k, v in meter.groupby(meter.date.dt.year).win.mean().items()}, "tickets": len(d)}
    out = json.loads(json.dumps(out), parse_float=lambda x: round(float(x), 3))
    json.dump(out, open("reports/metrics.json", "w"), indent=2); print(json.dumps(out, indent=1))
