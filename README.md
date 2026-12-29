# Fight or Pay?

You got a New York City parking ticket. Is it worth disputing?

Enter what is printed on the ticket. The page shows how often drivers with a ticket like yours got it dismissed, your deadline, and what proof to bring.

![The page showing the chance for a meter ticket](docs/screenshot.jpg)

## Does it work?

I trained on 12 months of disputed tickets, then scored newer ones the model had never seen. This is the first half of 2026, with 89,221 tickets:

| Rated | Share of tickets | Really dismissed |
|---|---|---|
| 35% or higher | 20% | **47%** |
| 20% to 35% | 39% | 24% |
| Below 20% | 41% | 12% |
| All tickets | 100% | 24% |

| Model | AUC, first half of 2026 |
|---|---|
| Win rate of the ticket type only | 0.650 |
| **Points table (used here)** | **0.706** |
| Boosted trees | 0.71 |

AUC is 0.5 for a coin toss and 1.0 for perfect ranking. The points table is almost as good as boosted trees, fits in 110 KB and can be explained line by line, so I kept it.

## What I learned

**Winning is getting harder.** For a missing meter receipt, 64% won in 2023 and 40% in the first half of 2026. My first version used all years and promised too much: it said 68% where 55% won. Now it uses only the newest 12 months.

**A missing answer is not an average answer.** At first, leaving the precinct empty pulled every ticket towards the city average. Now it falls back to the ticket type. A test covers this.

## How it works

1. For each ticket type, precinct, issuer, plate state and time of day, count how often disputes were won. Small groups are pulled towards the ticket type.
2. Logistic regression learns how much each count matters. It learns from newer tickets than the ones counted, as in real use.
3. The result is a small table. The page does the sum in the browser, so there is no server and nothing you enter is sent anywhere.

## Limits

- It knows only tickets that people chose to dispute. People with proof may dispute more often. Without proof, your chance is probably lower.
- It cannot see your proof, and that matters most.
- A dismissal counts as a win. A reduced fine does not.
- It cannot foresee a change in how judges decide. Disputes over new bus-mounted camera tickets went from 1% to 28% won within 2025, and the model missed it.
- The tips come from the [Department of Finance](https://www.nyc.gov/site/finance/vehicles/common-reasons.page). This is not legal advice.

## Data

[Open Parking and Camera Violations](https://data.cityofnewyork.us/City-Government/Open-Parking-and-Camera-Violations/nc67-uf89), NYC Open Data. I took every sixth day from January 2023 to June 2026: 697,177 disputed passenger-car tickets. License plates are never downloaded. The tickets are not in this repository, only group averages.

## Run it

Open `site/index.html` in a browser. To rebuild it with Python 3.12:

```
pip install -r requirements.txt
python fetch.py 2023-01-01 2026-06-30
python evaluate.py
python build.py
python -m pytest
```

The website test also needs Node.
