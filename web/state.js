const $ = id => document.getElementById(id);

async function call(path) {
  const reply = await fetch(path);
  const data = await reply.json();
  if (!reply.ok) throw new Error(data.detail || "request failed");
  return data;
}

function draw(panel, burnable) {
  const figure = document.createElement("figure"), canvas = document.createElement("canvas"), text = document.createElement("figcaption");
  canvas.width = canvas.height = 64;
  canvas.setAttribute("role", "img");
  canvas.setAttribute("aria-label", panel.title);
  const context = canvas.getContext("2d"), image = context.createImageData(64, 64);
  const mix = (from, to, share) => from.map((v, i) => v + (to[i] - v) * share);
  burnable.forEach((can, i) => {
    let colour = can ? [246, 245, 238] : [150, 150, 150];
    if (panel.new60) colour = mix(colour, [40, 100, 200], Math.min(1, panel.new60[i] * 1.5));
    colour = mix(colour, [230, 150, 50], panel.affected[i]);
    colour = mix(colour, [200, 30, 30], panel.burning[i]);
    image.data.set([...colour, 255], 4 * i);
  });
  context.putImageData(image, 0, 0);
  text.textContent = `${panel.title}: ${panel.burning_cells} ha burning, ${panel.affected_cells} ha affected`;
  figure.append(canvas, text);
  return figure;
}

async function show() {
  const source = $("source").value, step = $("step").value;
  $("status").textContent = "Working...";
  $("panels").replaceChildren();
  try {
    const data = await call(`/api/research/state?source=${encodeURIComponent(source)}&step=${step}`);
    if (source !== $("source").value || step !== $("step").value) return;      // a later choice is on its way
    $("panels").replaceChildren(...data.panels.map(p => draw(p, data.burnable)));
    $("status").textContent = data.simulated ? "Simulated fire" : "Organiser inputs: no truth shown";
  } catch (error) {
    $("status").textContent = error.message;
  }
}

call("/api/research/state-sources").then(sources => {
  $("source").replaceChildren(...sources.map(s => new Option(s.name, s.id)));
  $("source").onchange = $("step").onchange = show;
  show();
}).catch(error => $("status").textContent = error.message);
