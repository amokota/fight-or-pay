const $ = id => document.getElementById(id), pct = x => Math.round(x * 100) + "%";
const TIPS = {
  meter: ["A copy of the receipt that covers the time on the ticket.", "If the meter was broken: proof that you tried the next nearest machine on the same block with every payment method it takes."],
  signs: ["Photos of the whole side of the block, corner to corner, with the street signs visible.", "Photos of the front and back of every parking sign there. A missing, unreadable or wrong sign can be a defense."],
  distance: ["Photos that show the car, the address and the distance. A tape measure in the photo helps.", "Photos of the whole side of the block, with the street signs visible."],
  stopped: ["If the car broke down: towing or repair papers that show it was moved quickly.", "If it was a medical emergency: hospital records or a police report."],
  papers: ["If you had a valid temporary registration on the dashboard: a copy of it.", "If you got two of these tickets on the same date: copies of both."],
  plate: ["If the plate was lost or stolen: the police report and proof that you replaced it at once.", "If you fixed it within 24 hours of finding out: the dated receipt."],
  camera: ["If the car was already sold or stolen: the transfer papers or police report.", "Check that the plate in the photo is yours."],
  general: ["Dated photos that show what you are arguing, with the address visible.", "Papers that support your story, such as receipts or reports."]
};
const HEAD = { good: "Better odds than most. Worth disputing if the ticket is wrong.", fair: "Could go either way. Your proof will matter.", low: "Long shot. Dispute only with strong proof." };
const byId = Object.fromEntries(MODEL.violations.map(v => [v.id, v]));

const options = [...MODEL.violations].sort((a, b) => a.name.localeCompare(b.name));
$("v").innerHTML = options.map(v => `<option value="${v.id.replace(/"/g, "&quot;")}">${v.name}${v.code ? " (code " + v.code + ")" : ""}</option>`).join("");
$("p").innerHTML = `<option value="">I can't find it</option>` + MODEL.precincts.map(p => `<option>${p}</option>`).join("");
$("v").value = "FAIL TO DSPLY MUNI METER RECPT";
const local = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
$("d").value = $("d").max = local(new Date());

function deadline(date) {
  const [y, m, d] = date.split("-").map(Number), end = new Date(y, m - 1, d + 30), now = new Date();
  const left = Math.round((end - new Date(now.getFullYear(), now.getMonth(), now.getDate())) / 864e5);
  const day = end.toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric" });
  if (left < 0) return `The 30 days ended on ${day}. If you ask for a hearing now and lose, late penalties are added.`;
  return `Ask for a hearing by <b>${day}</b> (${left === 0 ? "today" : left === 1 ? "1 day left" : left + " days left"}). Within 30 days, losing adds no late penalty.`;
}

function show() {
  const v = byId[$("v").value], cam = v.camera;
  $("place").hidden = cam;
  if (!$("d").value || !$("h").value) { $("r").innerHTML = "<h2>Add the date and time on the ticket.</h2>"; return; }
  const t = { violation: v.id, precinct: cam ? "0" : $("p").value, agency: cam ? "Camera or DOT" : $("a").value, state: $("s").value, time: partOfDay(+$("h").value.slice(0, 2)) };
  const p = chance(MODEL, t), b = band(p), k = keysOf(t), T = MODEL.tables;
  const facts = [["All disputed tickets", [MODEL.prior, MODEL.hearings]], [`${v.name}, whole city`, T.violation[v.id]]];
  if (!cam && t.precinct) facts.push([`Same type in precinct ${t.precinct}`, T["violation+precinct"][k["violation+precinct"]]]);
  if (!cam) facts.push([`Same type, written by: ${t.agency.toLowerCase()}`, T["violation+agency"][k["violation+agency"]]]);
  const plates = { NY: "New York", NJ: "New Jersey", Other: "other" }[t.state];
  facts.push([`Same type, ${plates} plates`, T["violation+state"][k["violation+state"]]]);
  const hours = { night: "8 pm to 7 am", morning: "7 to 10 am", day: "10 am to 4 pm", evening: "4 to 8 pm" }[t.time];
  facts.push([`Same type, ${hours}`, T["violation+time"][k["violation+time"]]]);
  $("r").innerHTML = `<div class="big ${b}">${pct(p)}</div>
    <p class="lead">${HEAD[b]}</p>
    <p class="soft">About ${Math.round(p * 100)} of 100 drivers who disputed a ticket like this had it dismissed. The usual fine is $${v.fine}.</p>
    <h3>Your deadline</h3><p style="margin:0">${deadline($("d").value)}</p>
    <h3>What to bring</h3><ul>${TIPS[v.tip].map(x => `<li>${x}</li>`).join("")}</ul>
    <h3>Tickets dismissed after a dispute</h3><div class="rows">${facts.filter(f => f[1] && f[1][1] >= 30).map(([n, [r, m]]) =>
      `<div class="row"><span>${n} <span class="soft">(${m.toLocaleString("en-US")})</span></span><b>${pct(r)}</b><span class="bar"><i style="width:${pct(r)}"></i></span></div>`).join("")}</div>`;
}
const c = MODEL.check, yr = s => new Date(s + "T12:00").toLocaleDateString("en-US", { month: "long", year: "numeric" });
$("how").innerHTML = `<h2>How well does it work?</h2>
<p>We checked it on ${c.test.toLocaleString("en-US")} tickets from the ${MODEL.checkName} that it had never seen. Overall, ${Math.round(c.won_pct)}% were dismissed. Among tickets rated 35% or higher it was ${Math.round(c.bands.good.won_pct)}%, from 20% to 35% it was ${Math.round(c.bands.fair.won_pct)}% and below 20% it was ${Math.round(c.bands.low.won_pct)}%.</p>
<p>Dismissals are getting rarer. For a missing meter receipt, ${Math.round(MODEL.trend.meter_receipt_won_pct["2023"])}% won in 2023 and ${Math.round(MODEL.trend.meter_receipt_won_pct["2026"])}% in the first half of 2026. That is why only the newest 12 months are used.</p>
<p>The numbers come from a sample of ${MODEL.hearings.toLocaleString("en-US")} disputed tickets, ${yr(MODEL.from)} to ${yr(MODEL.to)}. They cover only people who chose to dispute, and people with proof may dispute more often. Without proof, your chance is probably lower.</p>`;
$("f").addEventListener("input", show); $("f").addEventListener("submit", e => e.preventDefault()); show();
