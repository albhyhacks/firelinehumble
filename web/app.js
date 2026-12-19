"use strict";
const $ = id => document.getElementById(id);
const FUEL = ["#8fb6cf", "#e4e6c6", "#cfd8b2", "#b7c9a6", "#a3bda0", "#86a892", "#c8bfb8"]; // water, classes 1 to 5, town or bare ground
const CSS = getComputedStyle(document.documentElement);
const ink = CSS.getPropertyValue("--ink").trim(), blue = CSS.getPropertyValue("--line").trim();
const SIDES = ["north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west"];
const still = matchMedia("(prefers-reduced-motion: reduce)");
let map = null, state = null, before = null, changedAt = 0, drawn = null;

// ---------- talking to the server

async function send(path, body) {
  const reply = await fetch("/api/" + path, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body)
  }).catch(() => null);
  if (reply && reply.ok) return say("");
  const why = reply ? (await reply.json()).detail : "The server is not answering. Start it again with python -m fireline.server.";
  say(typeof why === "string" ? why : "That value is not allowed.");
}
const say = text => { $("status").textContent = text; };

function connect() {
  const socket = new WebSocket(`ws://${location.host}/ws`);
  socket.onopen = () => say("");
  socket.onmessage = async e => {
    let next = JSON.parse(e.data);
    if (state && next.seq > state.seq + 1) next = await (await fetch("/api/state")).json(); // missed one
    if (state && next.seq <= state.seq && next.seq !== 1) return;
    receive(next);
  };
  socket.onclose = () => { state = null; say("Connection lost. Trying again."); setTimeout(connect, 1000); };
}

async function receive(next) {
  if (!map || map.seed !== next.seed) {
    const loaded = await (await fetch("/api/map")).json();
    if (loaded.seed !== next.seed) return; // a newer scenario is on its way
    map = loaded;
    map.picture = terrain();
    const made = Object.values(map.labels).every(x => x === "synthetic");
    $("source").textContent = (made ? "Synthetic map." : "Imported map.") + " Forecasts and risk are modelled. New fire risk learned from satellite fire detections around the Nilgiris. " + map.note;
    $("townKey").hidden = !map.fuel.includes(6);
    $("warnings").hidden = !map.warnings.length;
    $("warnings").textContent = "Missing data: " + map.warnings.join("; ") + ".";
    before = null;
  } else if (state && next.now > state.now) before = state;
  else before = null;
  state = next;
  changedAt = performance.now();
  drawn = null;
  show();
}

// ---------- maps

const CELL = 14;

function terrain() {
  const n = map.size, c = document.createElement("canvas");
  c.width = c.height = n * CELL;
  const g = c.getContext("2d"), z = (r, q) => map.elevation[Math.min(Math.max(r, 0), n - 1) * n + Math.min(Math.max(q, 0), n - 1)];
  for (let r = 0; r < n; r++) for (let q = 0; q < n; q++) {
    const kind = map.fuel[r * n + q];
    g.fillStyle = FUEL[kind];
    g.fillRect(q * CELL, r * CELL, CELL, CELL);
    if (!kind) continue;
    const light = (z(r, q + 1) - z(r, q - 1) + z(r + 1, q) - z(r - 1, q)) / 200; // sun in the north-west
    g.fillStyle = light > 0 ? `rgba(255,255,255,${Math.min(light * .55, .5)})` : `rgba(16,41,43,${Math.min(-light * .4, .4)})`;
    g.fillRect(q * CELL, r * CELL, CELL, CELL);
  }
  // Contours every 100 m, joined between cell centres.
  for (let level = 0; level < 9000; level += 100) {
    g.beginPath();
    for (let r = 0; r < n - 1; r++) for (let q = 0; q < n - 1; q++) {
      const a = z(r, q), b = z(r, q + 1), d = z(r + 1, q + 1), e = z(r + 1, q), hit = [];
      const cross = (p, s, x, y, dx, dy) => { if ((p < level) !== (s < level)) { const f = (level - p) / (s - p); hit.push([x + dx * f, y + dy * f]); } };
      cross(a, b, q, r, 1, 0); cross(b, d, q + 1, r, 0, 1); cross(e, d, q, r + 1, 1, 0); cross(a, e, q, r, 0, 1);
      for (let k = 0; k + 1 < hit.length; k += 2) {
        g.moveTo((hit[k][0] + .5) * CELL, (hit[k][1] + .5) * CELL);
        g.lineTo((hit[k + 1][0] + .5) * CELL, (hit[k + 1][1] + .5) * CELL);
      }
    }
    g.strokeStyle = "rgba(72,96,95,.5)";
    g.lineWidth = level % 500 ? 1 : 2.2;
    g.stroke();
  }
  return c;
}

const box = (g, k, pad) => g.rect((k % map.size) * CELL + pad, Math.floor(k / map.size) * CELL + pad, CELL - 2 * pad, CELL - 2 * pad);

function fireColour(age) { // fresh yellow to deep orange over an hour
  const f = Math.min(age / 60, 1);
  return `rgb(${255 - 38 * f},${190 - 118 * f},${40 - 25 * f})`;
}

function place(unit, trail, minute, name) {
  let at = trail ? null : [unit.row, unit.col];
  if (trail) {
    const start = before && before[name].units.find(u => u.id === unit.id);
    let last = start ? [before.now, start.row, start.col] : trail[0];
    for (const p of trail) {
      if (p[0] > minute) {
        const f = Math.max(0, (minute - last[0]) / (p[0] - last[0] || 1));
        at = [last[1] + (p[1] - last[1]) * f, last[2] + (p[2] - last[2]) * f];
        break;
      }
      last = p;
    }
    at = at || [last[1], last[2]];
  }
  return at;
}

function draw(name, minute, preview) {
  const g = $(name).getContext("2d"), side = state[name], n = map.size;
  g.drawImage(map.picture, 0, 0);
  side.ignition.forEach((t, k) => {
    if (t < 0 || t > minute) return;
    g.fillStyle = minute - t < map.burn_min[map.fuel[k]] ? fireColour(minute - t) : "#4b4341";
    g.fillRect((k % n) * CELL, Math.floor(k / n) * CELL, CELL, CELL);
  });
  const over = $("risk").value, shown = over === "new_fire" ? state.new_fire : side[over];
  if (over) shown.forEach((p, k) => {
    if (!p || (over === "new_fire" && side.ignition[k] >= 0)) return;
    g.fillStyle = `rgba(122,42,140,${.12 + .7 * p / 100})`;
    g.fillRect((k % n) * CELL, Math.floor(k / n) * CELL, CELL, CELL);
  });
  if (name === "right") {
    const done = new Set(side.cut);
    g.beginPath();
    for (const [r, c] of preview || state.line) if (!done.has(r * n + c)) box(g, r * n + c, 2);
    g.strokeStyle = "#fff"; g.lineWidth = 5; g.stroke();
    g.strokeStyle = blue; g.lineWidth = 2.5; g.setLineDash([5, 3]); g.stroke(); g.setLineDash([]);
  }
  g.beginPath();
  for (const k of side.cut) box(g, k, 0);
  g.strokeStyle = "#fff"; g.lineWidth = 4; g.stroke();
  g.fillStyle = blue; g.fill();
  g.font = `700 20px ${getComputedStyle(document.body).fontFamily}`;
  g.textAlign = "center"; g.textBaseline = "middle";
  side.units.forEach((u, k) => {
    const [r, c] = place(u, side.trails[u.id], minute, name), x = (c + .5) * CELL, y = (r + .5) * CELL;
    g.beginPath(); g.arc(x, y, 15, 0, 7);
    g.fillStyle = "#fff"; g.fill(); g.strokeStyle = ink; g.lineWidth = 4; g.stroke();
    g.fillStyle = ink; g.fillText(k + 1, x, y + 1);
  });
}

function frame() {
  requestAnimationFrame(frame);
  if (!state || !map || $("live").hidden) return;
  let minute = state.now;
  if (before && !still.matches) {
    const f = Math.min((performance.now() - changedAt) / (900 / state.speed), 1);
    minute = before.now + (state.now - before.now) * f;
  }
  const chosen = state.pending && state.options.find(o => o.name === $("options").value);
  const look = [state.seq, minute, $("risk").value, chosen && chosen.name, $("relief").checked, camera.turn, camera.tilt].join();
  if (look === drawn) return;
  drawn = look;
  for (const name of ["left", "right"]) {
    draw(name, minute, chosen && chosen.cells);
    if ($("relief").checked && reliefs[name]) drawRelief(name);
  }
  $("clock").textContent = hours(minute);
}

// ---------- words and controls

const hours = m => `${Math.floor(m / 60)} h ${String(Math.floor(m % 60)).padStart(2, "0")}`;
const percent = x => Math.round(100 * x) + "%";

function pair(dl, value, label) {
  const dt = document.createElement("dt"), dd = document.createElement("dd");
  dt.textContent = value; dd.textContent = label;
  dl.append(dt, dd);
}

function windWords() {
  const deg = +$("from").value;
  $("fromText").textContent = SIDES[Math.round(deg / 45) % 8];
  $("forceText").textContent = $("force").value + " m/s";
  $("arrow").setAttribute("transform", `rotate(${deg + 180})`);
}

function show() {
  for (const name of ["left", "right"]) {
    const s = state[name];
    $(name + "Ha").textContent = s.burned_ha;
    $(name + "Facts").textContent = `${s.contained_at === null ? "Not contained" : "Contained at " + hours(s.contained_at)}, `
      + `${s.cells_cut * 100} m of line cut, ${s.distance_km} km walked`;
  }
  const over = state.now >= state.end;
  $("scenario").value = state.seed;
  $("play").textContent = state.playing ? "Pause" : over ? "Start again" : "Play";
  $("play").disabled = state.pending;
  $("auto").checked = state.auto;
  $("speed").value = state.speed;
  for (const id of ["from", "force"]) $(id).disabled = over;
  if (!["from", "force"].includes(document.activeElement.id) || !windTouched) {
    $("from").value = state.wind.from_deg; $("force").value = state.wind.speed;
    windWords();
  }
  const d = state.decision, safe = state.right.contained_at !== null;
  $("verdict").textContent = safe ? "HELD" : d ? d.headline : "";
  $("verdict").className = !safe && d && d.headline === "ATTACK" ? "attack" : "back";
  $("numbers").replaceChildren();
  $("runner").textContent = "";
  if (safe) {
    $("reason").textContent = `Nothing can spread any further. Contained at ${hours(state.right.contained_at)}.`
      + (state.posted ? " Crews now wait where a new fire is most likely to cost the most." : "");
  } else if (d) {
    $("reason").textContent = d.text + (d.chosen_by_person ? " You chose this plan." : "");
    pair($("numbers"), `${Math.round(d.saved_ha)} ha`, "saved against no action");
    pair($("numbers"), percent(d.held_share), "of forecasts hold the fire");
    pair($("numbers"), percent(d.held_share_varied_wind), "hold it if the wind varies");
    $("runner").textContent = (d.runner_up_text ? `Runner-up: ${d.runner_up_text}. ` : "") + `Decided at ${hours(d.now)}.`;
  }
  $("ask").hidden = !state.pending;
  if (state.pending) {
    $("options").replaceChildren(...state.options.map(o => new Option(`${o.text}, ${Math.round(o.forecast_ha)} ha`, o.name)));
    const mine = state.options.find(o => o.name === d.choice);
    if (mine) $("options").value = mine.name;
  }
}

let windTouched = false;
for (const id of ["from", "force"]) {
  $(id).addEventListener("input", () => { windTouched = true; windWords(); });
  $(id).addEventListener("change", async () => {
    await send("wind", { from_deg: +$("from").value, speed: +$("force").value });
    windTouched = false;
  });
}
$("play").onclick = async () => {
  if (state.now >= state.end) await send("scenario", { seed: state.seed });
  send("run", { playing: !state.playing });
};
$("speed").onchange = e => send("run", { speed: +e.target.value });
$("auto").onchange = e => send("run", { auto: e.target.checked });
$("risk").onchange = e => {
  $("riskKey").hidden = !e.target.value;
  $("riskText").textContent = { risk: "Chance of burning in 6 h", vulnerable: "Chance of burning in 6 h times land value", new_fire: "Where a new fire is most likely, strongest shade is the highest on this map" }[e.target.value];
};
$("relief").onchange = e => {
  if (e.target.checked && !show3d(true)) say("This browser cannot draw in 3D. The flat maps show the same thing.");
  else if (!e.target.checked) show3d(false);
};
$("scenario").onchange = e => send("scenario", { seed: +e.target.value });
$("approve").onclick = () => send("plan", { action: "approve" });
$("reject").onclick = () => send("plan", { action: "reject" });
$("edit").onclick = () => send("plan", { action: "edit", choice: $("options").value });

// ---------- saved results

let tests = null;

function row(cells, head) {
  const tr = document.createElement("tr");
  cells.forEach((c, k) => {
    const td = document.createElement(head || !k ? "th" : "td");
    td.scope = head ? "col" : "row";
    td.textContent = c;
    tr.append(td);
  });
  return tr;
}

function fill(table, head, rows) {
  const top = document.createElement("thead"), body = document.createElement("tbody");
  top.append(row(head, true));
  body.append(...rows.map(r => row(r)));
  table.replaceChildren(top, body);
}

async function results() {
  if (!tests) {
    tests = await (await fetch("/api/results")).json();
    if (!tests.length) { $("finding").textContent = "No saved test runs yet. Run python -m fireline.experiment first."; return; }
    const g = tests[0], p = g.policies.planner, q = g.policies.nearest;
    $("finding").textContent = `${p.mean_ha.toFixed(1)} ha burned per fire with Fireline, ${q.mean_ha.toFixed(1)} ha with simple dispatch`;
    $("method").textContent = `${g.fires} synthetic fires neither tactic had seen (seeds ${g.seeds}, settings frozen first). `
      + `Another ${g.died_early} died before crews arrived and are left out for both. Fireline lost on ${p.losses} of the ${g.fires}.`;
    fill($("summary"), ["", "Fireline, ha", "Nearest, ha", "Saved per fire, 95% range", "Worst tenth, Fireline", "Worst tenth, nearest", "Won", "Lost", "Tied", "Contained, Fireline", "Contained, nearest"],
      tests.map(t => { const a = t.policies.planner, b = t.policies.nearest;
        return [t.title, a.mean_ha, b.mean_ha, `${a.mean_gain_ha} (${a.gain_95_range.join(" to ")})`, a.worst_tenth_ha, b.worst_tenth_ha, a.wins, a.losses, a.ties, `${a.contained} of ${t.fires}`, `${b.contained} of ${t.fires}`]; }));
    $("test").replaceChildren(...tests.map((t, k) => new Option(t.title, k)));
    $("test").onchange = () => chart(tests[$("test").value]);
  }
  chart(tests[$("test").value || 0]);
}

async function model() {
  const reply = await fetch("/api/ignition"), m = reply.ok ? await reply.json() : null;
  if (!m) { $("model").textContent = "No saved score. Run python -m fireline.ai first."; return; }
  const share = x => Math.round(100 * x) + "%", range = r => r.map(x => x.toFixed(3)).join(" to ");
  $("model").textContent = `Learned from ${m.train_detections} fires that a satellite detected around the Nilgiris from ${m.years.train.join(" to ")}. `
    + `Tested on ${m.test_detections} fires from ${m.years.test.join(" and ")}, which it never saw: the riskiest 5% of places and days held ${share(m.caught_in_riskiest_5_percent)} of them `
    + `(${share(m.simple_caught_in_riskiest_5_percent)} with a simple model, 5% by guessing). `
    + `Average precision ${m.average_precision.toFixed(3)} (95% range ${range(m.average_precision_95_range)}), simple model ${m.simple_average_precision.toFixed(3)}, guessing ${m.guessing.toFixed(3)}, `
    + `with ${m.cell_days_per_detection} random places and days for every fire. `
    + `A detection is when a satellite first saw a fire, not where it started. Places without one are unlabelled, not safe.`;
  fill($("calibration"), ["Predicted risk group", "Predicted, per million cells a day", "Detected, per million cells a day", "Fires detected"],
    m.calibration.map(c => [c.group, c.predicted_per_million.toFixed(2), c.detected_per_million.toFixed(2), c.detections]));
}

function chart(t) {
  $("chartTitle").textContent = `Hectares saved on each of the ${t.fires} fires`;
  const fires = t.each.map(f => ({ ...f, saved: f.nearest - f.planner })).sort((a, b) => b.saved - a.saved);
  const W = Math.max($("chart").clientWidth, 320), H = 24 * parseFloat(getComputedStyle(document.documentElement).fontSize);
  const left = 64, hi = Math.max(...fires.map(f => f.saved), 1), lo = Math.min(...fires.map(f => f.saved), 0);
  const step = [1, 2, 5, 10, 20, 50, 100].find(s => (hi - lo) / s <= 7) || 200;
  const y = v => 14 + (hi - v) / (hi - lo) * (H - 28), wide = (W - left) / fires.length;
  const make = (tag, at, text) => {
    const e = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const k in at) e.setAttribute(k, at[k]);
    if (text !== undefined) e.textContent = text;
    return e;
  };
  const svg = make("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Bars of hectares saved per fire, largest first. The table below has every value." });
  for (let v = Math.ceil(lo / step) * step; v <= hi; v += step) {
    svg.append(make("line", { x1: left, x2: W, y1: y(v), y2: y(v), stroke: v ? "#b9c8c5" : ink, "stroke-width": v ? 1 : 2 }),
      make("text", { x: left - 8, y: y(v) + 5, "text-anchor": "end" }, v + " ha"));
  }
  fires.forEach((f, k) => {
    const bar = make("g", { class: "bar" }), x = left + k * wide;
    bar.append(make("rect", { x: x + 1, width: Math.max(wide - 2, 1), y: Math.min(y(0), y(f.saved)), height: Math.max(Math.abs(y(f.saved) - y(0)), f.saved ? 2 : 0),
      fill: f.saved < 0 ? CSS.getPropertyValue("--fire") : blue }), make("rect", { x, width: wide, y: 0, height: H, fill: "transparent" }));
    bar.onpointermove = e => {
      $("tip").hidden = false;
      $("tip").textContent = `Fire ${f.seed}\nFireline ${f.planner} ha\nNearest ${f.nearest} ha\nNo action ${f.none} ha`;
      $("tip").style.left = Math.min(e.clientX + 14, innerWidth - 190) + "px";
      $("tip").style.top = e.clientY + 14 + "px";
    };
    bar.onpointerleave = () => { $("tip").hidden = true; };
    svg.append(bar);
  });
  $("chart").replaceChildren(svg);
  fill($("each"), ["Fire", "Fireline, ha", "Nearest, ha", "No action, ha", "Saved, ha"], fires.map(f => [f.seed, f.planner, f.nearest, f.none, f.saved]));
}

function page() {
  const name = location.hash === "#results" ? "results" : "live";
  for (const id of ["live", "results"]) $(id).hidden = id !== name;
  document.querySelectorAll("nav a").forEach(a => a.hash === "#" + name ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
  $("clock").hidden = document.querySelector(".scenario").hidden = name === "results";
  scrollTo(0, 0);
  if (name === "results") { results(); model(); }
}
addEventListener("hashchange", page);
addEventListener("resize", () => { if (tests && !$("results").hidden) results(); });

(async () => {
  const list = await (await fetch("/api/scenarios")).json();
  $("scenario").append(...list.map(s => new Option(s.name, s.seed)));
  page();
  connect();
  requestAnimationFrame(frame);
})();
