"""Load disputed tickets and turn each one into the few facts printed on it."""
from pathlib import Path
import numpy as np
import pandas as pd

AGENCY = {"TRAFFIC": "Traffic agent", "POLICE DEPARTMENT": "Police", "DEPARTMENT OF SANITATION": "Sanitation",
          "DEPARTMENT OF TRANSPORTATION": "Camera or DOT"}
KEYS = {                                   # every group whose past win rate the model may use
    "violation": ["violation"], "precinct": ["precinct"], "agency": ["agency"], "state": ["state"], "time": ["time"],
    "violation+precinct": ["violation", "precinct"], "violation+agency": ["violation", "agency"],
    "violation+time": ["violation", "time"], "violation+state": ["violation", "state"]}


def tidy(d):
    d = d.dropna(subset=["violation", "violation_status"]).drop_duplicates("summons_number").copy()
    d["date"] = pd.to_datetime(d.issue_date, format="%m/%d/%Y", errors="coerce")
    d = d.dropna(subset=["date"])
    hour = pd.to_numeric(d.violation_time.astype(str).str[:2], errors="coerce") % 12 + 12 * d.violation_time.astype(str).str.endswith("P")
    d["time"] = np.select([hour < 7, hour < 10, hour < 16, hour < 20], ["night", "morning", "day", "evening"], "night")
    d["precinct"] = pd.to_numeric(d.precinct, errors="coerce").fillna(0).astype(int).astype(str)
    d["agency"] = d.issuing_agency.map(AGENCY).fillna("Other")
    d["state"] = np.where(d.state == "NY", "NY", np.where(d.state == "NJ", "NJ", "Other"))
    d["fine"] = pd.to_numeric(d.fine_amount, errors="coerce")
    d["win"] = (d.violation_status == "HEARING HELD-NOT GUILTY").astype(int)
    for name, cols in KEYS.items():
        d["k:" + name] = d[cols[0]] if len(cols) == 1 else d[cols[0]] + "|" + d[cols[1]]
    return d.sort_values("date").reset_index(drop=True)


def load(folder="data"):
    files = sorted(Path(folder).glob("20*.csv"))
    return tidy(pd.concat([pd.read_csv(f, dtype={"precinct": str, "violation_time": str}) for f in files], ignore_index=True))
