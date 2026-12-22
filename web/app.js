"use strict";
const $ = id => document.getElementById(id);
const FUEL = ["#38667c", "#53674d", "#415b48", "#304b3c", "#415947", "#233d37", "#77736c"]; // water, classes 1 to 5, town or bare ground
const CSS = getComputedStyle(document.documentElement);
const ink = CSS.getPropertyValue("--ink").trim(), blue = CSS.getPropertyValue("--line").trim();
const SIDES = ["north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west"];
const still = matchMedia("(prefers-reduced-motion: reduce)");
const replay = window.firelineReplay;
const names = ["Non-burnable", "Grass", "Shrub", "Dry forest", "Plantation", "Shola", "Town or bare ground"];
let cell = null, focusUnit = null, zoom = 1, origin = [0,0];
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
  const socket = new WebSocket(`${location.protocol === "https:" ? "wss" : "ws"}://${location.host}/ws`);
  socket.onopen = () => say("");
  socket.onmessage = async e => {
    let next = JSON.parse(e.data);
    if (state && next.seq > state.seq + 1) next = await (await fetch("/api/state")).json(); // missed one
    if (state && next.seq <= state.seq && next.seq !== 1) return;
    receive(next);
  };
  socket.onclose = () => { state = null; $("play").disabled = true; $("runState").textContent = "Disconnected"; say("Connection lost. Last frame frozen. Trying again."); setTimeout(connect, 1000); };
}

async function receive(next) {
  if (!map || map.seed !== next.seed) {
    const loaded = replay ? replay.map : await (await fetch("/api/map")).json();
    if (loaded.seed !== next.seed) return; // a newer scenario is on its way
    map = loaded;
    $("treeNote").textContent = map.terrain ? "GeoTIFF · Generated trees" : "Generated trees";
    const [row, col] = map.ignition[0] ?? [0, 0];
    cell = row * map.size + col;
    focusUnit = null;
    zoom = $("relief").checked ? 8 : 1;
    centerCell();
    map.picture = terrain();
    const made = Object.values(map.labels).every(x => x === "synthetic");
    $("source").textContent = (made ? "Synthetic map." : "Imported map.") + " Forecasts and risk are modelled. New fire risk learned from satellite fire detections around the Nilgiris. " + (map.note || "");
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
    g.strokeStyle = "rgba(209,231,200,.28)";
    g.lineWidth = level % 500 ? 1 : 2.2;
    g.stroke();
  }
  g.strokeStyle = "#e2ffdf10";
  g.lineWidth = 1;
  for (let k=0; k<n; k++) {
    g.beginPath();
    g.moveTo(k*CELL,0); g.lineTo(k*CELL,c.height);
    g.moveTo(0,k*CELL); g.lineTo(c.width,k*CELL); g.stroke();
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
  g.save();
  if (!$("relief").checked) {
    g.scale(zoom,zoom);
    g.translate(-origin[1]*CELL,-origin[0]*CELL);
  }
  if ($("relief").checked) g.clearRect(0,0,n*CELL,n*CELL);
  else g.drawImage(map.picture, 0, 0);

  side.ignition.forEach((t, k) => {
    if (t < 0 || t > minute) return;
    g.fillStyle = minute - t < map.burn_min[map.fuel[k]] ? fireColour(minute - t) : "#70605c";
    if ($("relief").checked) {
      const rand=randomStream(k+15);
      const cx=(k%n+.5)*CELL, cy=(Math.floor(k/n)+.5)*CELL;
      g.fillStyle=minute-t<map.burn_min[map.fuel[k]]?"#b83e0e":"#392e26";
      g.beginPath();
      for(let j=0;j<32;j++){
        const a=j*Math.PI/16, radius=CELL*(.44+rand()*.18);
        g.lineTo(cx+radius*Math.cos(a),cy+radius*Math.sin(a));
      }
      g.closePath();g.fill();
    } else g.fillRect((k % n) * CELL, Math.floor(k / n) * CELL, CELL, CELL);
  });
  const over = $("risk").value, shown = over === "new_fire" ? state.new_fire : side[over];
  if (over) shown.forEach((p, k) => {
    if (!p || (over === "new_fire" && side.ignition[k] >= 0)) return;
    g.fillStyle = `rgba(255,185,58,${.12 + .7 * p / 100})`;
    g.fillRect((k % n) * CELL, Math.floor(k / n) * CELL, CELL, CELL);
  });
  if (name === "right") {
    const done = new Set(side.cut);
    g.beginPath();
    for (const [r, c] of preview || state.line) if (!done.has(r * n + c)) box(g, r * n + c, 2);
    g.strokeStyle = "#ffd37c"; g.lineWidth = 5; g.stroke();
    g.strokeStyle = "#634217"; g.lineWidth = 2.5; g.setLineDash([5, 3]); g.stroke(); g.setLineDash([]);
  }
  g.beginPath();
  for (const k of side.cut) box(g, k, 0);
  g.strokeStyle = "#fff"; g.lineWidth = 4; g.stroke();
  g.fillStyle = blue; g.fill();
  if ($("vectors").checked && state.wind.speed > 0) windArrows(g, n);
  const scale = Math.sqrt(zoom);
  g.beginPath(); box(g,cell,0); g.strokeStyle="#111"; g.lineWidth=6/scale; g.stroke();
  g.strokeStyle="white"; g.lineWidth=3/scale; g.stroke();
  const tracked = side.units.find(u=>u.id===focusUnit);
  if (tracked && tracked.target) {
    const [r,q]=tracked.target;
    g.beginPath(); box(g,r*n+q,1); g.strokeStyle="#fff575"; g.lineWidth=4/scale; g.stroke();
  }
  g.font = `700 ${21/scale}px ${getComputedStyle(document.body).fontFamily}`;
  g.textAlign = "center"; g.textBaseline = "middle";
  side.units.forEach((u, k) => {
    const [r, c] = place(u, side.trails[u.id], minute, name), x = (c + .5) * CELL, y = (r + .5) * CELL;
    g.beginPath(); g.arc(x, y, 16/scale, 0, 7);
    g.fillStyle = u.id===focusUnit ? "#fff575" : "#77f2ff"; g.fill(); g.strokeStyle = "#112023"; g.lineWidth = 3/scale; g.stroke();
    g.fillStyle = "#102122"; g.fillText(k + 1, x, y + 1);
  });
  g.restore();
}

// Direction is reported as wind FROM north clockwise. Arrows point downwind.
function windArrows(g, n) {
  const length = 17 + 1.35 * state.wind.speed;
  for (let r=4; r<n; r+=9) for (let c=4; c<n; c+=9) {
    g.save();
    g.translate((c+.5)*CELL, (r+.5)*CELL);
    g.rotate(state.wind.from_deg * Math.PI/180);
    g.beginPath();
    g.moveTo(0,-length/2); g.lineTo(0,length/2);
    g.moveTo(-6,length/2-8); g.lineTo(0,length/2); g.lineTo(6,length/2-8);
    g.strokeStyle="rgba(12,28,36,.7)"; g.lineWidth=5; g.stroke();
    g.strokeStyle="rgba(213,240,255,.82)"; g.lineWidth=2.6; g.stroke();
    g.restore();
  }
}

function centerCell(){
  const n=map.size, span=n/zoom;
  origin=[Math.floor(cell/n),cell%n].map(v=>Math.max(0,Math.min(n-span,Math.floor(v-span/2))));
  drawn=null;
}
function inspect(){
  const n=map.size;
  const value=side=>{
    const k=state[side], t=k.ignition[cell];
    if(k.cut.includes(cell))return "Cut";
    if(t>=0)return state.now-t<map.burn_min[map.fuel[cell]]?"Burning":"Burned";
    if(map.fuel[cell]%6===0)return "—"; // water and towns do not burn
    return k.risk[cell]==null?"—":k.risk[cell]+"% risk (6 h)";
  };
  $("cellInfo").textContent=`R${Math.floor(cell/n)} C${cell%n} · ${names[map.fuel[cell]]} · ${map.elevation[cell]} m · A ${value("left")} / B ${value("right")}`;
  const row=Math.floor(cell/n), col=cell%n;
  const gradient=(i,stride)=>{
    const lo=i>0?stride:0, hi=i<n-1?stride:0;
    return (map.elevation[cell+hi]-map.elevation[cell-lo])/(lo && hi ? 200 : 100);
  };
  const slope=Math.atan(Math.hypot(gradient(row,n),gradient(col,1)))*180/Math.PI;
  const fraction=layer=>layer?.[cell]==null?"Not available":(100*layer[cell]).toFixed(1)+"%";
  const burn=map.burn_min[map.fuel[cell]];
  const readouts=[["Slope","≈ "+slope.toFixed(1)+"°"],["Moisture",fraction(map.moisture)],["Fuel density",fraction(map.density)],["Burn time",burn?burn+" min":"Non-burnable"]];
  $("groundInfo").replaceChildren(...readouts.map(([label,value])=>{
    const item=document.createElement("div"), number=document.createElement("b");
    number.textContent=value; item.append(label,number);return item;
  }));
  $("fit").textContent=zoom+"×";
  $("fit").setAttribute("aria-label",zoom+" times zoom. Reset to full map");
  $("minus").disabled=zoom===1; $("plus").disabled=zoom>=16;
  drawn=null;
}
for(const name of ["left","right"]){
  const el=$(name);
  el.setAttribute("aria-label",el.getAttribute("aria-label")+". Arrow keys select a cell.");
  el.onclick=e=>{
    if(!state)return;
    const rect=el.getBoundingClientRect(),n=map.size;
    const index=(v,d,i)=>Math.max(0,Math.min(n-1,Math.floor(origin[i]+v*n/d/zoom)));
    cell=index(e.clientY-rect.top,rect.height,0)*n+index(e.clientX-rect.left,rect.width,1);
    focusUnit=null; inspect(); roster();
  };
  el.onkeydown=e=>{
    const dir={ArrowLeft:[0,-1],ArrowRight:[0,1],ArrowUp:[-1,0],ArrowDown:[1,0]}[e.key];
    if(!state||!dir)return;
    e.preventDefault();
    const n=map.size,clamp=v=>Math.max(0,Math.min(n-1,v));
    cell=clamp(Math.floor(cell/n)+dir[0])*n+clamp(cell%n+dir[1]);
    focusUnit=null; centerCell(); inspect(); roster();
  };
}
for(const id of ["plus","minus","fit"])$(id).onclick=()=>{
  if(!state)return;
  if(id==="fit") Object.assign(camera,{turn:0,tilt:.58});
  zoom=id==="fit"?1:id==="plus"?zoom*2:zoom/2;
  centerCell();inspect();
};
function tab(units){
  $("unitsPanel").hidden=!units; $("planPanel").hidden=units;
  $("unitsTab").setAttribute("aria-pressed",units);
  $("planTab").setAttribute("aria-pressed",!units);
  $("decision").scrollTop=0;
}
$("unitsTab").onclick=()=>tab(true);
$("planTab").onclick=()=>tab(false);
$("team").onchange=()=>{focusUnit=null;if(state){roster();inspect()}};
function roster(){
  const side=state[$("team").value], group=side.units;
  $("counts").textContent=group.length+" crews · "+group.filter(u=>u.target).length+" cut targets · "+group.filter(u=>u.state==="resting").length+" resting";
  $("incident").textContent="Crew overruns recorded: "+side.overrun;
  $("incident").classList.toggle("alert",side.overrun>0);
  const list=$("units");
  while(list.children.length>group.length)list.lastChild.remove();
  group.forEach((u,i)=>{
    let b=list.children[i];
    if(!b){
      b=document.createElement("button");
      b.innerHTML="<b></b><div><strong></strong><span></span></div><div></div>";
      list.append(b);
    }
    b.querySelector("b").textContent=i+1;
    b.querySelector("strong").textContent=u.state;
    b.querySelector("span").textContent=u.id+" · "+u.row+", "+u.col;
    b.lastChild.textContent=u.target?"→ "+u.target.join(", "):"No target";
    b.setAttribute("aria-pressed",focusUnit===u.id);
    b.onclick=()=>{
      if(!state)return;
      focusUnit=focusUnit===u.id?null:u.id;
      if(focusUnit){cell=u.row*map.size+u.col;centerCell()}
      inspect();roster();
    };
  });
}

function frame() {
  requestAnimationFrame(frame);
  if (!state || !map || $("live").hidden) return;
  let minute = state.now;
  if (before && state.playing && !still.matches) {
    const f = Math.min((performance.now() - changedAt) / (900 / state.speed), 1);
    minute = before.now + (state.now - before.now) * f;
  }
  const chosen = state.pending && state.options.find(o => o.name === $("options").value);
  const look = [state.seq, minute, $("risk").value, chosen && chosen.name, $("relief").checked, camera.turn, camera.tilt].join();
  if (look === drawn) return;
  drawn = look;
  $("bearing").textContent = "Heading " + Math.round((camera.turn*180/Math.PI%360+360)%360)%360 + "°  /  Tilt " + Math.round(camera.tilt*180/Math.PI) + "°";
  for (const name of ["left", "right"]) {
    draw(name, minute, chosen && chosen.cells);
    if ($("relief").checked && reliefs[name]) drawRelief(name,false,minute);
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
  $("fromText").textContent = deg + "° " + SIDES[Math.round(deg / 45) % 8];
  $("forceText").textContent = $("force").value + " m/s";
  $("arrow").setAttribute("transform", `rotate(${deg + 180})`);
}

function show() {
  const current=state[$("team").value].units.find(u=>u.id===focusUnit);
  if(current){cell=current.row*map.size+current.col;centerCell()}
  inspect();roster();
  if(state.pending && $("planTab").dataset.pending!=="true")tab(false);
  $("planTab").dataset.pending=String(state.pending);
  $("planTab").textContent=state.pending?"Review plan":"Decision";
  $("mode").textContent=state.pending?"Approval required":replay?"Recorded decision":state.auto?"Automatic planning":"Manual review";
  $("runState").textContent=state.pending?"Awaiting approval":state.playing?"Playing":state.now>=state.end?"Complete":"Paused";
  $("elapsed").max=state.end; $("elapsed").value=state.now;
  $("end").textContent=hours(state.end);
  for (const name of ["left", "right"]) {
    const s = state[name];
    $(name + "Facts").classList.toggle("contained",s.contained_at!==null);
    $(name + "Ha").textContent = s.burned_ha;
    $(name + "Facts").textContent = `${s.contained_at === null ? "Not contained" : "Contained at " + hours(s.contained_at)}  ·  `
      + `${s.cells_cut * 100} m of line cut  ·  ${s.distance_km} km walked`;
  }
  const over = state.now >= state.end;
  $("scenario").value = state.seed;
  $("play").textContent = state.playing ? "Pause" : over ? "Start again" : "Play";
  $("play").disabled = state.pending;
  $("play").classList.toggle("playing",state.playing);
  $("auto").checked = state.auto;
  $("speed").value = state.speed;
  for (const id of ["from", "force"]) $(id).disabled = over || !!replay;
  if (!["from", "force"].includes(document.activeElement.id) || !windTouched) {
    $("from").value = state.wind.from_deg; $("force").value = state.wind.speed;
    windWords();
  }
  const d = state.decision, safe = state.right.contained_at !== null;
  $("verdict").textContent = safe ? "Contained" : d ? d.headline.toLowerCase() : "";
  $("verdict").className = !safe && d && d.headline === "ATTACK" ? "attack" : "back";
  $("numbers").replaceChildren();
  $("runner").textContent = "";
  $("numbers").hidden=safe || !d;
  if (!d && !safe) $("reason").textContent = "No decision available for this step.";
  if (safe) {
    $("reason").textContent = `Nothing can spread any further. Contained at ${hours(state.right.contained_at)}.`
      + (state.posted ? " Crews now wait where a new fire is most likely to cost the most." : "");
  } else if (d) {
    $("reason").textContent = d.text + (d.chosen_by_person ? " You chose this plan." : "");
    pair($("numbers"), `${Math.round(d.saved_ha)} ha`, "Forecast area saved vs no action");
    pair($("numbers"), percent(d.held_share), "Containment in forecasts");
    pair($("numbers"), percent(d.held_share_varied_wind), "Containment with variable wind");
    $("runner").textContent = (d.runner_up_text ? `Alternative · ${d.runner_up_text}. ` : "") + `Decided at ${hours(d.now)}.`;
  }
  if (d && !safe) $("mode").textContent += " · " + d.choices_scored + " options";
  waitCost();
  $("ask").hidden = !state.pending;
  if (state.pending) {
    $("options").replaceChildren(...state.options.map(o => new Option(`${o.text}, ${Math.round(o.forecast_ha)} ha`, o.name)));
    const mine = state.options.find(o => o.name === d.choice);
    if (mine) $("options").value = mine.name;
  }
}

$("restart").onclick=()=>{if(state)send("scenario",{seed:state.seed})};
let askedFor = "";
async function waitCost() { // a few seconds of forecasts, so only once per decision and never in a recording
  const d = state.decision, key = d && [state.seed, d.now, state.wind.from_deg, state.wind.speed].join();
  const off = replay || !d || state.right.contained_at !== null || state.pending;
  if (off || key !== askedFor) $("wait").hidden = true;
  if (off || key === askedFor) return;
  askedFor = key;
  const reply = await fetch("/api/advice").catch(() => null), a = reply && reply.ok ? await reply.json() : null;
  if (!a || !a.waits.length || key !== askedFor || state.pending) return;
  $("waits").replaceChildren();
  for (const w of a.waits) pair($("waits"), `${w.extra_ha < 0 ? "−" : "+"}${Math.abs(Math.round(w.extra_ha))} ha`, `${w.wait} minutes`);
  $("wait").hidden = false;
}

async function realFires() {
  const fires = replay ? [] : await (await fetch("/api/real_fires")).json();
  if (!fires.length) { $("realNote").textContent = "No saved replay. Run python tools/replay_real_fires.py first."; return; }
  const bad = fires.filter(f => !f.maps[0].right_size).length;
  $("realNote").textContent = `No setting was changed for these. In ${bad} of ${fires.length} the real area lies outside what we simulate` + (bad ? ", so treat fire speeds and times in this app as too slow for extreme fires. " : ". ")
    + "White outline: really burned. Shaded: our chance of burning. Both fires come from a record of large Portuguese fires, and firefighters were at work, which we leave out.";
  $("real").replaceChildren(...fires.map(f => {
    const m = f.maps[0], n = 64, size = 6, c = document.createElement("canvas"), box = document.createElement("figure"), text = document.createElement("figcaption");
    c.width = c.height = n * size;
    const g = c.getContext("2d"), burned = new Set(m.real), name = f.name.replace(/_/g, " ").replace(/\b[a-z]/g, x => x.toUpperCase());
    text.textContent = `${name}, after ${hours(m.minutes)}: ${m.real_ha} ha really burned, we simulate ${m.simulated_ha} (${m.simulated_90_range.join(" to ")}). Overlap ${Math.round(100 * m.overlap)}%.`;
    c.setAttribute("role", "img"); c.setAttribute("aria-label", text.textContent);
    g.fillStyle = FUEL[2]; g.fillRect(0, 0, c.width, c.height);
    m.chance.forEach((p, k) => { if (p) { g.fillStyle = `rgba(205,130,255,${.12 + .8 * p / 100})`; g.fillRect(k % n * size, Math.floor(k / n) * size, size, size); } });
    g.strokeStyle = "#fff"; g.lineWidth = 2; g.beginPath();
    for (const k of burned) {
      const x = k % n * size, y = Math.floor(k / n) * size;
      if (!burned.has(k - n)) { g.moveTo(x, y); g.lineTo(x + size, y); }
      if (!burned.has(k + n)) { g.moveTo(x, y + size); g.lineTo(x + size, y + size); }
      if (!burned.has(k - 1)) { g.moveTo(x, y); g.lineTo(x, y + size); }
      if (!burned.has(k + 1)) { g.moveTo(x + size, y); g.lineTo(x + size, y + size); }
    }
    g.stroke();
    g.fillStyle = "#ff8147"; for (const k of f.start) g.fillRect(k % n * size, Math.floor(k / n) * size, size, size);
    box.append(c, text);
    return box;
  }));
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
  if (!state) return;
  if (state.now >= state.end) await send("scenario", { seed: state.seed });
  send("run", { playing: !state.playing });
};
$("speed").onchange = e => send("run", { speed: +e.target.value });
$("auto").onchange = e => send("run", { auto: e.target.checked });
$("risk").onchange = e => {
  $("riskKey").hidden = !e.target.value;
  $("riskText").textContent = { risk: "Chance of burning in 6 h", vulnerable: "Chance of burning in 6 h times land value", new_fire: "Where a new fire is most likely, strongest shade is the highest on this map" }[e.target.value];
};
$("expand").onclick=()=>setWide($("expand").getAttribute("aria-pressed")!=="true");
$("vectors").onchange = () => { drawn = null; };
$("relief").onchange = e => {
  if (map) {zoom=e.target.checked?8:1;centerCell();inspect()}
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
    tests = replay ? replay.results : await (await fetch("/api/results")).json();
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
    $("effortNote").textContent = "Savings count only where the 95% range stays on one side of zero. Containment time uses the fires both sides contained.";
    fill($("effort"), ["", "Measure", "Fireline", "Nearest", "Saved, 95% range", "Clear?"], tests.flatMap(t => (t.effort || []).map(e => {
      const [low, high] = e.saved_95_range;
      return [t.title, e.name, e.planner, e.nearest, `${low} to ${high}`, low > 0 ? "Fireline better" : high < 0 ? "Nearest better" : "No clear difference"];
    })));
    realFires();
  }
  chart(tests[$("test").value || 0]);
}

async function model() {
  const reply = replay ? null : await fetch("/api/ignition"), m = replay ? replay.model : reply.ok ? await reply.json() : null;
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
  const o = m.ooty;
  if (o) $("ootyModel").textContent = `The Ooty map uses a newer model that also knows past fires, rain and dry air over past weeks, terrain and towns. Tested on ${o.test_detections} fresh fires from ${o.years.join(" and ")}: `
    + `the riskiest 5% of places and days held ${share(o.new.caught_in_riskiest_5_percent)} of them, against ${share(o.old.caught_in_riskiest_5_percent)} with the old recipe on the same fires. `
    + `Average precision ${o.new.average_precision.toFixed(3)} against ${o.old.average_precision.toFixed(3)} (gain ${range(o.gain_95_range)}), guessing ${o.guessing.toFixed(3)}. `
    + "The numbers below are for the older model, which the other maps use. They come from a different set of fires, so do not compare the two.";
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

const scenarioLabel = name => name === "Imported map: ooty" ? "Ooty · Imported terrain" : name;

function page() {
  const name = location.hash === "#results" ? "results" : "live";
  for (const id of ["live", "results"]) $(id).hidden = id !== name;
  document.querySelectorAll('nav a[href^="#"]').forEach(a => a.hash === "#" + name ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
  $("clock").hidden = document.querySelector(".scenario").hidden = name === "results";
  scrollTo(0, 0);
  if (name === "results") { results(); model(); }
}
addEventListener("hashchange", page);
addEventListener("resize", () => { if (tests && !$("results").hidden) results(); });

(async () => {
  if(show3d(true)) setWide(true);
  if(replay){startReplay();page();requestAnimationFrame(frame);return}
  if(location.protocol==="file:"){say("Start the local FIRELINE server or open the standalone replay.");return}
  const list = await (await fetch("/api/scenarios")).json();
  $("scenario").append(...list.map(s => new Option(scenarioLabel(s.name), s.seed)));
  page();
  connect();
  requestAnimationFrame(frame);
})().catch(()=>say("Local model unavailable. Start the FIRELINE server and reload."));

// A captured session can be reviewed without the Python process. Editing needs the server.
function startReplay() {
  const frames = replay.frames;
  let index = 0, timer = null;
  $("scenario").replaceChildren(new Option(scenarioLabel(frames[0].name), frames[0].seed));
  $("scenario").disabled = $("auto").disabled = true;
  $("auto").parentElement.hidden = true;
  $("wind").setAttribute("aria-label", "Recorded wind");
  $("wind").title = "Recorded wind. Start the local model to change it.";
  document.querySelector(".badge").textContent = "Simulated replay";
  const slider = document.createElement("input");
  slider.type = "range";
  slider.id = "seek";
  slider.min = 0;
  slider.max = frames.length - 1;
  slider.setAttribute("aria-label", "Replay step");
  $("elapsed").hidden = true;
  $("elapsed").after(slider);
  function display(i, play) {
    clearTimeout(timer);
    index = i;
    const speed = Number($("speed").value);
    const playing = play && i < frames.length - 1;
    slider.value = i;
    slider.setAttribute("aria-valuetext", hours(frames[i].now));
    receive({...frames[i], speed, playing});
    if (!playing) before = null;
    if (playing) timer = setTimeout(() => display(i + 1, true), 1000 / speed);
  }
  slider.oninput = () => display(Number(slider.value), false);
  $("play").onclick = () => display(index === frames.length - 1 ? 0 : index, !state.playing);
  $("speed").onchange = () => display(index, state.playing);
  $("restart").onclick = () => display(0, false);
  display(0, false);
  say("");
}
