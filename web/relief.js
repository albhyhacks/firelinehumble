"use strict";
const TALL = 1;
const camera = { turn: 0, tilt: .58 };
const reliefs = {};
const SHADERS = [`
  attribute vec4 p; uniform mat4 m; uniform float pointScale;
  varying vec2 at; varying float kind;
  void main() {
    at=p.xy; kind=p.w;
    gl_Position=m*vec4(p.x-.5,p.z,p.y-.5,1.);
    if(pointScale>0.) {
      float diameter=fract(kind)*100.*pointScale;
      gl_PointSize=max(1.,diameter/gl_Position.w);
      gl_Position.y+=diameter/1024.;
    }
  }`, `
  precision highp float;
  uniform sampler2D map, atlas, groundTex;
  uniform bool picking;
  uniform float pointScale;
  varying vec2 at; varying float kind;
  void main() {
    if(picking){gl_FragColor=vec4(floor(at*64.)/255.,kind,1.);return;}
    vec4 overlay=texture2D(map,at);
    if(pointScale>0.) {
      if(kind<7. && overlay.a>.8) discard;
      vec4 leaf=texture2D(atlas,vec2((floor(kind)+gl_PointCoord.x)/8.,gl_PointCoord.y));
      if(leaf.a<.45) discard;
      gl_FragColor=vec4(mix(leaf.rgb,overlay.rgb,kind<7.?overlay.a:0.),1.);
    } else {
      vec3 land=texture2D(groundTex,at).rgb;
      gl_FragColor=vec4(mix(mix(land,overlay.rgb,overlay.a),vec3(.16,.15,.12),min(1.,kind*6.)),1.);
    }
  }`];

function makeRelief(name) {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 1024; // before the context, which takes its size from here
  const gl = canvas.getContext("webgl");
  if (!gl) return null;
  canvas.className = "relief";
  canvas.tabIndex = 0;
  canvas.setAttribute("role", "img");
  canvas.setAttribute("aria-label", $(name).getAttribute("aria-label") + ", in 3D. Drag it or use the arrow keys to turn it. Shift and arrows select a cell.");
  let start;
  canvas.onpointerdown = e => {
    canvas.setPointerCapture(e.pointerId);
    start = [e.clientX, e.clientY];
  };
  canvas.onpointermove = e => {
    if (!start || !e.buttons) return;
    if (Math.hypot(e.clientX-start[0], e.clientY-start[1]) > 4) start = [];
    if (!start.length) turn(e.movementX * .008, e.movementY * .008);
  };
  canvas.onpointercancel = () => { start = null; };
  canvas.onpointerup = e => {
    if (start?.length && state) pickCell(name, e);
    start = null;
  };
  canvas.onwheel = e => {
    e.preventDefault();
    $(e.deltaY < 0 ? "plus" : "minus").click();
  };
  canvas.addEventListener("webglcontextlost", () => { delete reliefs[name]; canvas.remove(); show3d(false); });
  const program = gl.createProgram();
  SHADERS.forEach((text, k) => {
    const shader = gl.createShader(k ? gl.FRAGMENT_SHADER : gl.VERTEX_SHADER);
    gl.shaderSource(shader, text); gl.compileShader(shader); gl.attachShader(program, shader);
  });
  gl.bindAttribLocation(program, 0, "p");
  gl.linkProgram(program); gl.useProgram(program);
  if (!gl.getProgramParameter(program,gl.LINK_STATUS)) return null;
  const mesh=gl.createBuffer(), trees=gl.createBuffer(), flames=gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, mesh);
  for(const [unit,key] of [[1,"atlas"],[2,"groundTex"]]) {
    gl.activeTexture(gl.TEXTURE0+unit);
    gl.bindTexture(gl.TEXTURE_2D,gl.createTexture());
    gl.uniform1i(gl.getUniformLocation(program,key),unit);
    if(unit===1) {
      gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,forestAtlas());
      gl.generateMipmap(gl.TEXTURE_2D);
    }
  }
  gl.activeTexture(gl.TEXTURE0);
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer());
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 4, gl.FLOAT, false, 0, 0);
  gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
  for (const side of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, side, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.enable(gl.DEPTH_TEST);
  $(name).after(canvas);
  return { canvas, gl, program, mesh, trees, flames, picking: gl.getUniformLocation(program, "picking"), where: gl.getUniformLocation(program, "m") };
}

function ground(view) { // one corner point between every four cells, plus a ring that drops down as the side walls
  const { gl } = view, n = map.terrain?.mesh ?? map.size, wide = n + 3, low = Math.min(...(map.terrain?.elevation ?? map.elevation)), points = [], order = [];
  const clamp = (k, top) => Math.min(Math.max(k, 0), top), z = (r, c) => map.elevation[clamp(r, n - 1) * n + clamp(c, n - 1)];
  const heights=[];
  for (let r = -1; r <= n + 1; r++) for (let c = -1; c <= n + 1; c++) {
    const a = clamp(r, n), b = clamp(c, n), wall = a !== r || b !== c;
    const elevation = map.terrain ? map.terrain.elevation[a*(n+1)+b]
      : (z(a, b) + z(a - 1, b) + z(a, b - 1) + z(a - 1, b - 1)) / 4;
    const metres = elevation - low;
    if(!wall) heights.push(metres*TALL/(map.size*100));
    points.push(b / n, a / n, wall ? -.04 : metres * TALL / (map.size * 100), +wall);
    if (r <= n && c <= n) { const k = (r + 1) * wide + c + 1; order.push(k, k + 1, k + wide, k + 1, k + wide + 1, k + wide); }
  }
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(points), gl.STATIC_DRAW);
  gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(order), gl.STATIC_DRAW);
  map.forest ??= woodland(heights);
  gl.activeTexture(gl.TEXTURE2);
  gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,map.forest.surface);
  gl.generateMipmap(gl.TEXTURE_2D);
  gl.activeTexture(gl.TEXTURE0);
  gl.bindBuffer(gl.ARRAY_BUFFER,view.trees);
  gl.bufferData(gl.ARRAY_BUFFER,map.forest.trees,gl.STATIC_DRAW);
  gl.bindBuffer(gl.ARRAY_BUFFER,view.mesh);
  view.map = map; view.count = order.length;
}

function drawRelief(name, picking = false, minute = state.now) {
  const view = reliefs[name], { gl } = view, near = .5, far = 6, back = 2.75;
  if (view.map !== map) ground(view);
  const aspect = document.querySelector(".stage").classList.contains("wideView") && name==="right" ? 2 : 1;
  const lens = (aspect === 2 && zoom >= 8 ? 4.35 : 3.45) * zoom;
  if(view.canvas.width!==1024*aspect) {
    view.canvas.width=1024*aspect;
    gl.viewport(0,0,view.canvas.width,view.canvas.height);
  }
  const st = Math.sin(camera.turn), ct = Math.cos(camera.turn), sa = Math.sin(camera.tilt), ca = Math.cos(camera.tilt);
  const k = (far + near) / (near - far), q = 2 * far * near / (near - far);
  // Move the camera, keeping the texture registered to the full height field.
  const x = zoom === 1 ? 0 : (cell % map.size + .5) / map.size - .5;
  const z = zoom === 1 ? 0 : (Math.floor(cell / map.size) + .5) / map.size - .5;
  const y = zoom === 1 ? .04 : map.forest.height(cell%map.size+.5,Math.floor(cell/map.size)+.5);
  const depth = back + (ct*z - st*x)*ca - sa*y;
  gl.uniform1i(view.picking, picking ? 1 : 0);
  gl.uniformMatrix4fv(view.where, false, [
    lens * ct/aspect, lens * st * sa, -k * st * ca, st * ca,
    0, lens * ca, k * sa, -sa,
    lens * st/aspect, -lens * ct * sa, k * ct * ca, -ct * ca,
    -lens*(ct*x + st*z)/aspect, lens*((ct*z - st*x)*sa - ca*y), q - k*depth, depth]);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, $(name));
  gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
  gl.drawElements(gl.TRIANGLES, view.count, gl.UNSIGNED_SHORT, 0);
  if(!picking) drawForest(view,name,minute,lens);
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
  if (!on) setWide(false);
  $("expand").hidden=!on;
  $("relief").checked = on;
  $("reliefKey").hidden = !on;
  $("bearing").hidden = !on;
  drawn = null;
  return on;
}

// Render cell indices through the same depth buffer so ridges hide distant cells.
function pickCell(name, event) {
  const {canvas, gl} = reliefs[name], rect = canvas.getBoundingClientRect();
  const pixel = new Uint8Array(4);
  drawRelief(name, true);
  gl.readPixels(Math.floor((event.clientX-rect.left)*canvas.width/rect.width),
    canvas.height-1-Math.floor((event.clientY-rect.top)*canvas.height/rect.height),
    1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
  drawRelief(name);
  if (!pixel[3] || pixel[2] || pixel[0]>=map.size || pixel[1]>=map.size) return;
  cell = pixel[1]*map.size + pixel[0];
  focusUnit = null;
  centerCell();
  inspect();
  roster();
}

function setWide(on) {
  document.querySelector(".stage").classList.toggle("wideView",on);
  $("expand").textContent=on?"Compare":"Focus planner";
  $("expand").setAttribute("aria-pressed",String(on));
  drawn=null;
}
