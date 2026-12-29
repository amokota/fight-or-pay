// The same arithmetic as fop/model.py, small enough to read.
const logit = p => Math.log(p / (1 - p));

function keysOf(t) {
  return { violation: t.violation, precinct: t.precinct, agency: t.agency, state: t.state, time: t.time,
    "violation+precinct": t.violation + "|" + t.precinct, "violation+agency": t.violation + "|" + t.agency,
    "violation+time": t.violation + "|" + t.time, "violation+state": t.violation + "|" + t.state };
}

function chance(model, t) {
  const keys = keysOf(t);
  const base = logit(model.prior), own = model.tables.violation[keys.violation], kind = own ? logit(own[0]) - base : 0;
  let s = model.bias;
  for (const k in model.coef) {
    const row = model.tables[k][keys[k]];
    if (row) s += model.coef[k] * (logit(row[0]) - base - (k.includes("+") ? kind : 0));
  }
  return 1 / (1 + Math.exp(-s));
}

const partOfDay = h => h < 7 ? "night" : h < 10 ? "morning" : h < 16 ? "day" : h < 20 ? "evening" : "night";
const band = p => p >= .35 ? "good" : p >= .2 ? "fair" : "low";

if (typeof module !== "undefined") module.exports = { chance, partOfDay, band, keysOf };
