import json
import shutil
import subprocess
import numpy as np
import pandas as pd
import pytest
from build import export
from fop.data import tidy
from fop.model import PointsTable, rates


def raw(n=4000, seed=0):
    r = np.random.RandomState(seed)
    v = r.choice(["METER", "HYDRANT", "SIGN"], n)
    win = r.rand(n) < pd.Series(v).map({"METER": .65, "HYDRANT": .1, "SIGN": .3}).values
    return pd.DataFrame({"summons_number": range(n), "state": r.choice(["NY", "NJ", "PA"], n), "issue_date": "03/14/2025",
                         "violation_time": r.choice(["08:05A", "12:10A", "12:30P", "09:15P"], n), "violation": v, "fine_amount": 65, "precinct": r.choice(["019", "001"], n),
                         "issuing_agency": "TRAFFIC", "violation_status": np.where(win, "HEARING HELD-NOT GUILTY", "HEARING HELD-GUILTY")})


def test_times_are_read_correctly():
    d = tidy(raw(400)); got = dict(zip(d.violation_time, d.time))
    assert got == {"08:05A": "morning", "12:10A": "night", "12:30P": "day", "09:15P": "night"}


def test_reduced_fine_is_not_a_win():
    x = raw(3); x["violation_status"] = ["HEARING HELD-GUILTY REDUCTION", "HEARING HELD-GUILTY", "HEARING HELD-NOT GUILTY"]
    assert tidy(x).sort_values("summons_number").win.tolist() == [0, 0, 1]


def test_same_ticket_counts_once():
    assert len(tidy(pd.concat([raw(50), raw(50)]))) == 50


def test_small_groups_stay_near_the_average():
    r = rates(pd.Series(["a"] * 2 + ["b"] * 4000), pd.Series([1, 1] + [0] * 4000), .3)
    assert r["a"] < .4 and r["b"] < .01


def test_learns_the_right_order_and_level():
    m = PointsTable().fit(tidy(raw())); new = tidy(raw(seed=1)); p = pd.Series(m.predict(new)).groupby(new.violation).mean()
    assert abs(p["METER"] - .65) < .05 and abs(p["HYDRANT"] - .1) < .04


def test_unknown_group_gives_a_sane_answer():
    m = PointsTable().fit(tidy(raw())); x = raw(1); x["violation"] = "NEW TYPE"; x["precinct"] = "999"
    assert .1 < m.predict(tidy(x))[0] < .6


def test_unknown_precinct_falls_back_to_the_ticket_type():
    d = tidy(raw()); m = PointsTable().fit(d); x = raw(300); x["precinct"] = None; t = tidy(x)
    for v, real in d.groupby("violation").win.mean().items():
        assert abs(m.predict(t[t.violation == v]).mean() - real) < .04


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node")
def test_website_and_python_give_the_same_chance(tmp_path):
    m, out = export(tidy(raw())); d = tidy(raw(200, seed=2))
    (tmp_path / "in.json").write_text(json.dumps({"m": out, "t": d[["violation", "precinct", "agency", "state", "time"]].to_dict("records")}))
    js = "const {chance}=require(process.argv[1]),x=JSON.parse(require('fs').readFileSync(process.argv[2]));console.log(JSON.stringify(x.t.map(t=>chance(x.m,t))))"
    from pathlib import Path
    got = json.loads(subprocess.run(["node", "-e", js, str(Path("site/score.js").resolve()), str(tmp_path / "in.json")], capture_output=True, text=True, check=True).stdout)
    assert np.allclose(got, m.predict(d), atol=.002)
