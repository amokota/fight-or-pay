"""Train on the newest 12 months and write site/model.js. It holds group averages only, no single ticket."""
import json
import re
import pandas as pd
from fop.data import load
from fop.model import PointsTable

# data name: (plain name, code printed on the ticket, evidence tip)
NAMES = {
    "FAIL TO DSPLY MUNI METER RECPT": ("Meter receipt not displayed", "38", "meter"),
    "FAIL TO DISP. MUNI METER RECPT": ("Meter receipt not displayed, commercial zone", "69", "meter"),
    "EXPIRED MUNI METER": ("Meter time expired", "37", "meter"),
    "EXPIRED MUNI MTR-COMM MTR ZN": ("Meter time expired, commercial zone", "", "meter"),
    "EXPIRED METER-COMM METER ZONE": ("Meter time expired, commercial zone (older wording)", "", "meter"),
    "NO PARKING-STREET CLEANING": ("Street cleaning", "21", "signs"),
    "NO PARKING-DAY/TIME LIMITS": ("No parking (days and hours on sign)", "20", "signs"),
    "NO STANDING-DAY/TIME LIMITS": ("No standing (days and hours on sign)", "14", "signs"),
    "NO STOPPING-DAY/TIME LIMITS": ("No stopping (days and hours on sign)", "10", "signs"),
    "NO STANDING-BUS STOP": ("Bus stop", "19", "signs"),
    "NO STANDING-BUS LANE": ("Standing in a bus lane", "", "signs"),
    "NO STANDING-COMM METER ZONE": ("No standing, commercial meter zone", "31", "signs"),
    "NO STANDING-EXC. TRUCK LOADING": ("Truck loading only", "", "signs"),
    "NO STANDING-EXC. AUTH. VEHICLE": ("Authorized vehicles only", "", "signs"),
    "NO STANDING-TAXI STAND": ("Taxi stand", "", "signs"),
    "NO STANDING-HOTEL LOADING": ("Hotel loading zone", "", "signs"),
    "NON-COMPLIANCE W/ POSTED SIGN": ("Did not follow a posted sign", "", "signs"),
    "SAFETY ZONE": ("Safety zone", "", "signs"),
    "FIRE HYDRANT": ("Fire hydrant", "40", "distance"),
    "CROSSWALK": ("Crosswalk", "50", "distance"),
    "PEDESTRIAN RAMP": ("Pedestrian ramp", "", "distance"),
    "OBSTRUCTING DRIVEWAY": ("Blocked driveway", "98", "distance"),
    "SIDEWALK": ("Sidewalk", "51", "distance"),
    "BIKE LANE": ("Bike lane", "48", "stopped"),
    "DOUBLE PARKING": ("Double parking", "46", "stopped"),
    "DOUBLE PARKING-MIDTOWN COMML": ("Double parking, midtown commercial", "47", "stopped"),
    "OBSTRUCTING TRAFFIC/INTERSECT": ("Obstructing traffic", "", "stopped"),
    "REG. STICKER-EXPIRED/MISSING": ("Registration sticker expired or missing", "70", "papers"),
    "INSP. STICKER-EXPIRED/MISSING": ("Inspection sticker expired or missing", "71", "papers"),
    "INSP STICKER-MUTILATED/C'FEIT": ("Inspection sticker damaged", "", "papers"),
    "REG STICKER-MUTILATED/C'FEIT": ("Registration sticker damaged", "", "papers"),
    "NO MATCH-PLATE/STICKER": ("Plate and sticker do not match", "", "papers"),
    "IMPROPER REGISTRATION": ("Improper registration", "", "papers"),
    "PLTFRM LFTS LWRD POS COMM VEH": ("Commercial vehicle with lift platform lowered", "", "general"),
    "COMML PLATES-UNALTERED VEHICLE": ("Commercial plates on an unaltered vehicle", "", "papers"),
    "NGHT PKG ON RESID STR-COMM VEH": ("Commercial vehicle parked overnight on a residential street", "", "general"),
    "NIGHTTIME STD/ PKG IN A PARK": ("Parked in a park at night", "", "signs"),
    "NO STANDING EXCP D/S": ("Diplomat or special plates only", "", "signs"),
    "FRONT OR BACK PLATE MISSING": ("Front or back plate missing", "74", "plate"),
    "PHTO SCHOOL ZN SPEED VIOLATION": ("School zone speed camera", "36", "camera"),
    "FAILURE TO STOP AT RED LIGHT": ("Red light camera", "7", "camera"),
    "BUS LANE VIOLATION": ("Bus lane camera (street)", "5", "camera"),
    "MOBILE BUS LANE VIOLATION": ("Bus lane camera (on a bus)", "", "camera"),
    "MTA CAMERA VIOLATION - DOUBLE PARKING": ("Double parking camera (on a bus)", "", "camera"),
    "MTA CAMERA VIOLATION - PARKING IN A BUS STOP": ("Bus stop camera (on a bus)", "", "camera"),
}
MIN_HEARINGS = 200


def plain(v):
    return NAMES.get(v, (re.sub(r"\s+", " ", v).capitalize(), "", "general"))


def export(d):
    m = PointsTable().fit(d)
    n = d.violation.value_counts(); keep = n[n >= MIN_HEARINGS].index
    pre = d.precinct.value_counts(); pre = [p for p in pre[pre >= MIN_HEARINGS].index if p != "0"]
    tables = {}
    for k in m.keys:
        t = m.tables[k]
        if k.startswith("violation"):
            t = t[t.index.str.split("|").str[0].isin(keep)]
        tables[k] = {i: [round(float(r), 4), int(m.counts[k][i])] for i, r in t.items()}
    v = [{"id": x, "name": plain(x)[0], "code": plain(x)[1], "tip": plain(x)[2], "fine": int(d.fine[d.violation == x].mode()[0]),
          "camera": bool((d.precinct[d.violation == x] == "0").mean() > .5)} for x in keep]
    return m, {"prior": m.prior, "bias": float(m.lr.intercept_[0]), "coef": dict(zip(m.keys, map(float, m.lr.coef_[0]))), "tables": tables,
               "violations": v, "precincts": sorted(pre, key=int), "hearings": len(d), "from": str(d.date.min().date()), "to": str(d.date.max().date())}


if __name__ == "__main__":
    d = load()
    _, out = export(d[d.date > d.date.max() - pd.DateOffset(months=12)])
    metrics = json.load(open("reports/metrics.json"))
    out["checkName"] = "first half of 2026"; out["check"] = metrics[out["checkName"]]; out["trend"] = metrics["trend"]
    text = json.dumps(out, separators=(",", ":"))
    open("site/model.js", "w", encoding="utf8").write("const MODEL=" + text + ";\n")
    print(len(text) // 1024, "KB,", len(out["violations"]), "ticket types,", len(out["precincts"]), "precincts")
