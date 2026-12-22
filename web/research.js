const $ = id => document.getElementById(id);
let maps = [];

async function call(path, body) {
  const reply = await fetch(path, body && {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)});
  const data = await reply.json();
  if (!reply.ok) throw new Error(typeof data.detail === "string" ? data.detail : "the records are not in the expected form");
  return data;
}

const clock = (text, minutes) => {          // the same offset, so many minutes later
  const zone = text.slice(-6), sign = zone[0] === "-" ? -1 : 1;
  const offset = sign * (60 * +zone.slice(1, 3) + +zone.slice(4));
  return new Date(Date.parse(text) + 60000 * (minutes + offset)).toISOString().slice(0, 19) + zone;
};

function spoil(given, fault) {
  const out = structuredClone(given), weather = out.records.filter(r => r.kind === "weather");
  if (fault === "lost") out.records = out.records.filter(r => r.kind !== "weather");
  if (fault === "stale") weather.forEach(r => r.observed_at = r.available_at = clock(out.issue_at, -360));
  if (fault === "shrunk") {
    const last = out.records.filter(r => r.kind === "perimeter").pop();
    out.records.push({...last, source: "made-up bad source", values: {cells: last.values.cells.slice(0, 1)}});
  }
  return out;
}

function draw(f, later) {
  const [rows, cols] = f.shape, burnable = new Set(f.burnable), burned = new Set(f.burned);
  const seen = new Set([...f.burned, ...(later || [])]);
  f.chance_percent.forEach((v, k) => { if (v > 1) seen.add(k); });
  let top = rows, bottom = 0, left = cols, right = 0;
  for (const k of seen) {
    const r = Math.floor(k / cols), c = k % cols;
    top = Math.min(top, r); bottom = Math.max(bottom, r); left = Math.min(left, c); right = Math.max(right, c);
  }
  if (!seen.size) { top = 0; bottom = rows - 1; left = 0; right = cols - 1; }
  const side = Math.max(bottom - top, right - left, 40) + 12;
  const x0 = Math.round((left + right - side) / 2), y0 = Math.round((top + bottom - side) / 2);
  const scale = Math.max(1, Math.floor(720 / side)), view = $("view"), g = view.getContext("2d");
  view.width = view.height = side * scale;
  const later_ = new Set(later || []);
  for (let r = y0; r < y0 + side; r++) for (let c = x0; c < x0 + side; c++) {
    if (r < 0 || c < 0 || r >= rows || c >= cols) continue;
    const k = r * cols + c, p = f.chance_percent[k], x = (c - x0) * scale, y = (r - y0) * scale;
    g.fillStyle = burned.has(k) ? "#322d2d" : burnable.has(k) ? "#e8ece2" : "#cdd6e0";
    g.fillRect(x, y, scale, scale);
    if (p > 0 && !burned.has(k)) {
      g.fillStyle = `rgba(225,${Math.round(220 * (1 - Math.min(p / 60, 1)))},30,${Math.min(p / 50, 1)})`;
      g.fillRect(x, y, scale, scale);
    }
    if (later_.has(k) && !burned.has(k)) { g.fillStyle = "#143cc8"; g.fillRect(x + scale / 4, y + scale / 4, Math.max(scale / 2, 1), Math.max(scale / 2, 1)); }
  }
}

function show(f, later) {
  $("tier").textContent = {"V0": "Full model (V0)", "distance only": "Fallback: distance only", "abstain": "No forecast (abstained)"}[f.tier];
  $("summary").textContent = f.tier === "abstain" ? "" :
    `Burned at issue ${f.burned_ha} ha. Expected new area in ${f.horizon_h} h: ${f.expected_new_ha} ha. ` +
    `80% range ${f.new_ha_80[0]} to ${f.new_ha_80[1]} ha${f.uncertainty ? " (" + f.uncertainty + ")" : ""}. ` +
    `Share of similar past cases that grew: ${Math.round(100 * f.chance_it_grows)}%.`;
  $("why").textContent = [...f.reasons, f.warning, f.note].filter(Boolean).join(" · ");
  draw(f, later);
}

async function send(given, reveal) {
  try {
    const f = await call("/api/research/forecast", {...given, horizon_h: +$("horizon").value});
    let later = null;
    if (reveal && given.map.startsWith("replay:"))
      later = (await call(`/api/research/outcome?map=${encodeURIComponent(given.map)}&step=${$("step").value - 1}&horizon_h=${$("horizon").value}`)).burned;
    show(f, later);
  } catch (e) {
    $("tier").textContent = "Cannot forecast"; $("summary").textContent = e.message; $("why").textContent = "";
  }
}

async function go() {
  try {
    const given = await call(`/api/research/example?map=${encodeURIComponent($("map").value)}&step=${$("step").value - 1}`);
    const weather = given.records.filter(r => r.kind === "weather").pop();
    const fields = document.querySelectorAll("#own [data-w]");
    if (!$("mine").checked) fields.forEach(i => i.value = weather.values[i.dataset.w] === undefined ? "" : +weather.values[i.dataset.w].toFixed(1));
    else {
      weather.source = "typed in by the user"; weather.quality = "estimated"; weather.values = {};
      fields.forEach(i => { if (i.value !== "") weather.values[i.dataset.w] = +i.value; });
    }
    const used = spoil(given, $("fault").value);
    $("records").value = JSON.stringify(used);
    await send(used, true);
  } catch (e) { $("tier").textContent = "Cannot forecast"; $("summary").textContent = e.message; }
}

$("go").onclick = go;
$("send").onclick = () => {
  try { send(JSON.parse($("records").value), false); }
  catch { $("tier").textContent = "Cannot forecast"; $("summary").textContent = "The text is not valid JSON."; }
};
$("map").onchange = () => { const m = maps.find(m => m.id === $("map").value); $("step").max = m.steps; $("step").value = Math.min(3, m.steps); go(); };
["horizon", "fault", "step", "mine"].forEach(id => $(id).onchange = go);
$("own").addEventListener("change", e => { if (e.target.dataset.w && $("mine").checked) go(); });

(async () => {
  maps = await call("/api/research/maps");
  $("map").append(...maps.map(m => new Option(m.name, m.id)));
  $("map").value = "replay:Mogadouro_20072021";
  $("map").onchange();
})().catch(() => { $("tier").textContent = "Start the local FIRELINE server and reload."; });
