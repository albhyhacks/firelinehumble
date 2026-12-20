"use strict";
// 3D view: the flat map exactly as app.js drew it, laid over the ground heights. No library.
const TALL = 1.5; // heights are drawn this much taller than they are
const camera = { turn: -.45, tilt: .8 };
const reliefs = {};

const SHADERS = [`
  attribute vec4 p; uniform mat4 m; varying vec2 at; varying float wall;
  void main() { at = p.xy; wall = p.w; gl_Position = m * vec4(p.x - .5, p.z, p.y - .5, 1.); }`, `
  precision mediump float; uniform sampler2D map; varying vec2 at; varying float wall;
  void main() { gl_FragColor = vec4(mix(texture2D(map, at).rgb, vec3(.24, .31, .31), wall), 1.); }`];

function makeRelief(name) {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 1024; // before the context, which takes its size from here
  const gl = canvas.getContext("webgl");
  if (!gl) return null;
  canvas.className = "relief";
  canvas.tabIndex = 0;
  canvas.setAttribute("role", "img");
  canvas.setAttribute("aria-label", $(name).getAttribute("aria-label") + ", in 3D. Drag it or use the arrow keys to turn it.");
  canvas.onpointerdown = e => canvas.setPointerCapture(e.pointerId);
  canvas.onpointermove = e => { if (e.buttons) turn(e.movementX * .008, e.movementY * .008); };
  canvas.onkeydown = e => {
    const by = { ArrowLeft: [-.1, 0], ArrowRight: [.1, 0], ArrowUp: [0, .1], ArrowDown: [0, -.1] }[e.key];
    if (by) { turn(...by); e.preventDefault(); }
  };
  canvas.addEventListener("webglcontextlost", () => { delete reliefs[name]; canvas.remove(); show3d(false); });
  const program = gl.createProgram();
  SHADERS.forEach((text, k) => {
    const shader = gl.createShader(k ? gl.FRAGMENT_SHADER : gl.VERTEX_SHADER);
    gl.shaderSource(shader, text); gl.compileShader(shader); gl.attachShader(program, shader);
  });
  gl.bindAttribLocation(program, 0, "p");
  gl.linkProgram(program); gl.useProgram(program);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer());
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 0, 0);
  gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
  for (const side of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, side, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.enable(gl.DEPTH_TEST);
  $(name).after(canvas);
  return { canvas, gl, where: gl.getUniformLocation(program, "m") };
}

function ground(view) { // one corner point between every four cells, plus a ring that drops down as the side walls
  const { gl } = view, n = map.size, wide = n + 3, low = Math.min(...map.elevation), points = [], order = [];
  const clamp = (k, top) => Math.min(Math.max(k, 0), top), z = (r, c) => map.elevation[clamp(r, n - 1) * n + clamp(c, n - 1)];
  for (let r = -1; r <= n + 1; r++) for (let c = -1; c <= n + 1; c++) {
    const a = clamp(r, n), b = clamp(c, n), wall = a !== r || b !== c;
    const metres = (z(a, b) + z(a - 1, b) + z(a, b - 1) + z(a - 1, b - 1)) / 4 - low;
    points.push(b / n, a / n, wall ? -.04 : metres * TALL / (n * 100), +wall);
    if (r <= n && c <= n) { const k = (r + 1) * wide + c + 1; order.push(k, k + 1, k + wide, k + 1, k + wide + 1, k + wide); }
  }
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(points), gl.STATIC_DRAW);
  gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(order), gl.STATIC_DRAW);
  view.map = map; view.count = order.length;
}

function drawRelief(name) {
  const view = reliefs[name], { gl } = view, near = .5, far = 6, zoom = 3.1, back = 2.75;
  if (view.map !== map) ground(view);
  const st = Math.sin(camera.turn), ct = Math.cos(camera.turn), sa = Math.sin(camera.tilt), ca = Math.cos(camera.tilt);
  const k = (far + near) / (near - far), q = 2 * far * near / (near - far);
  gl.uniformMatrix4fv(view.where, false, [
    zoom * ct, zoom * st * sa, -k * st * ca, st * ca,
    0, zoom * ca, k * sa, -sa,
    zoom * st, -zoom * ct * sa, k * ct * ca, -ct * ca,
    0, -.1, q - k * back, back]);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, $(name));
  gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
  gl.drawElements(gl.TRIANGLES, view.count, gl.UNSIGNED_SHORT, 0);
}

function turn(sideways, up) {
  camera.turn += sideways;
  camera.tilt = Math.min(Math.max(camera.tilt + up, .25), 1.5);
}

function show3d(on) {
  for (const name of ["left", "right"]) {
    if (on) reliefs[name] = reliefs[name] || makeRelief(name);
    on = on && !!reliefs[name];
  }
  for (const name of ["left", "right"]) {
    $(name).hidden = on;
    if (reliefs[name]) reliefs[name].canvas.hidden = !on;
  }
  $("relief").checked = on;
  $("reliefKey").hidden = !on;
  return on;
}
