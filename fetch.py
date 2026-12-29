"""Download disputed passenger-car tickets for every 6th day (so all weekdays are covered). Plates are never requested.

Usage: python fetch.py 2023-01-01 2026-06-30
"""
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

URL = "https://data.cityofnewyork.us/resource/nc67-uf89.csv"
COLS = "summons_number,state,issue_date,violation_time,violation,fine_amount,reduction_amount,precinct,county,issuing_agency,violation_status"
STATUS = "'HEARING HELD-GUILTY','HEARING HELD-GUILTY REDUCTION','HEARING HELD-NOT GUILTY'"


def get(day, tries=4):
    out = Path("data") / f"{day}.csv"
    if out.exists():
        return "have"
    q = urllib.parse.urlencode({"$select": COLS, "$limit": 50000,
                                "$where": f"issue_date='{day:%m/%d/%Y}' and license_type='PAS' and violation_status in({STATUS})"})
    for k in range(tries):
        try:
            body = urllib.request.urlopen(f"{URL}?{q}", timeout=120).read()
            out.write_bytes(body)            # written only after a complete answer
            return body.count(b"\n") - 1
        except Exception as e:
            err = e
            time.sleep(5 * (k + 1))
    return f"FAILED {err}"


if __name__ == "__main__":
    a, b = map(date.fromisoformat, sys.argv[1:3])
    Path("data").mkdir(exist_ok=True)
    first = date(2023, 1, 1)
    days = [d for d in (first + timedelta(6 * i) for i in range(2000)) if a <= d <= b]
    with ThreadPoolExecutor(4) as ex:
        for d, r in zip(days, ex.map(get, days)):
            print(d, r, flush=True)
