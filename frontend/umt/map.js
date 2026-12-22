import { drawCampus, WIDTH, HEIGHT, elevation, project } from './art.js';
// The live app uses the project's PixiJS renderer. The offline copy uses
// the same coordinates and canvas artwork, with no external libraries.
async function createView(space, map, offline) {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  let app, stageCanvas, sprite, currentArt;
  let state = '';
  if (!offline && window.PIXI) {
    try {
      app = new PIXI.Application();
      await app.init({
        width: space.clientWidth,
        height: space.clientHeight,
        autoStart: false,
        antialias: true,
        backgroundAlpha: 0,
        resolution: dpr,
      });
    } catch (error) {
      console.warn('Using a 2D canvas on this device.', error);
      app = null;
    }
  }
  stageCanvas = app ? app.canvas : document.createElement('canvas');
  const trails = document.createElement('canvas');
  const pen = trails.getContext('2d');
  space.prepend(stageCanvas, trails);
  function resize() {
    const w = space.clientWidth,
      h = space.clientHeight;
    trails.width = Math.round(w * dpr);
    trails.height = Math.round(h * dpr);
    if (app) app.renderer.resize(w, h);
    else {
      stageCanvas.width = trails.width;
      stageCanvas.height = trails.height;
    }
  }
  function setup(pen, camera) {
    pen.resetTransform();
    pen.clearRect(0, 0, trails.width, trails.height);
    pen.setTransform(dpr * camera.scale, 0, 0, dpr * camera.scale, dpr * camera.x, dpr * camera.y);
  }
  function drawLine(points, color, width) {
    pen.beginPath();
    for (const xy of points) pen.lineTo(...project(...xy));
    pen.lineWidth = width;
    pen.strokeStyle = color;
    pen.lineCap = 'round';
    pen.lineJoin = 'round';
    pen.stroke();
  }
  function point(xy, color, outline, radius, width) {
    pen.beginPath();
    pen.arc(...project(...xy), radius, 0, 2 * Math.PI);
    pen.fillStyle = color;
    pen.fill();
    pen.strokeStyle = outline;
    pen.lineWidth = width;
    pen.stroke();
  }
  function paint(camera, plan, roof, network, path) {
    const next = plan ? 'plan' : roof ? 'roof' : 'open';
    if (state !== next) {
      state = next;
      currentArt = drawCampus(map, plan, roof);
      if (app) {
        const texture = PIXI.Texture.from(currentArt);
        if (sprite) {
          const prev = sprite.texture;
          sprite.texture = texture;
          prev.destroy(true);
        } else {
          sprite = new PIXI.Sprite(texture);
          app.stage.addChild(sprite);
        }
      }
    }
    if (app) {
      sprite.position.set(camera.x, camera.y);
      sprite.scale.set(camera.scale / 2);
      app.render();
    } else {
      const context = stageCanvas.getContext('2d');
      setup(context, camera);
      context.imageSmoothingQuality = 'high';
      context.drawImage(currentArt, 0, 0, WIDTH, HEIGHT);
    }
    setup(pen, camera);
    if (network) {
      const cyan = '#89fff3';
      for (const lane of map.lanes) drawLine(lane, cyan, 3.8);
      for (const p of [...map.buildings, ...map.gates, ...map.areas, ...map.landmarks])
        drawLine([p.door || p.point, p.join], cyan, 3.8);
      for (const lane of map.lanes) for (const p of lane) point(p, '#155957', '#c4fff1', 4, 2);
    }
    if (path) {
      const k = Math.max(1, 0.52 / camera.scale);
      drawLine(path.points, '#223747', 11 * k);
      drawLine(path.points, '#ffda64', 6 * k);
      for (const xy of [path.points[0], path.points.at(-1)])
        point(xy, '#ffdd72', '#223747', 10 * k, 3 * k);
    }
  }
  return { resize, paint };
}
const el = (id) => document.getElementById(id);
const space = el('space'),
  start = el('start'),
  end = el('end');
const markers = [],
  camera = { x: 0, y: 0, zoom: 1, scale: 1 };
const offline = window.EVACUAI_OFFLINE;
let view,
  map,
  planMode = false,
  showing = false,
  network = false,
  roofOn = true;
let focusWalk = false,
  requestId = 0,
  path = null;
async function read(url) {
  const response = await fetch(url);
  if (!response.ok) throw Error('Cannot read ' + url);
  return response.json();
}
function marker(item, position, type, flatPosition = position) {
  const node = document.createElement(type === 'greens' ? 'span' : 'button');
  node.textContent = item.name;
  node.className = 'site ' + type;
  if (type !== 'greens') {
    node.tabIndex = -1; // Keyboard users can select the same locations with the two dropdowns.
    node.onclick = () => {
      (type === 'building' ? start : end).value = item.id;
      updatePath();
    };
  }
  el('labels').appendChild(node);
  markers.push({ node, position, flatPosition, type, id: item.id });
}
function placeMarkers() {
  const show = el('names').getAttribute('aria-pressed') === 'true';
  const scale = camera.scale,
    used = [];
  // Prioritize the selected endpoints and avoid text collisions when zoomed out.
  for (const m of markers) {
    const s = m.id === start.value || m.id === end.value;
    m.node.classList.toggle('selected', s);
    m.priority = s ? 3 : m.type === 'gate' ? 2 : m.type === 'greens' ? 1 : 0;
  }
  for (const m of [...markers].sort((a, b) => b.priority - a.priority)) {
    const anchor = planMode ? m.flatPosition : m.position;
    const x = camera.x + anchor[0] * scale;
    const y =
      camera.y +
      anchor[1] * scale +
      (m.type === 'landmark' ? 46 : planMode && m.type === 'building' ? 10 : -7);
    const node = m.node;
    node.style.display = 'block';
    const l = x - node.offsetWidth / 2,
      r = x + node.offsetWidth / 2,
      h = node.offsetHeight;
    const offsets = planMode ? [0, -9, 9] : [0, -10, -20, 10, -30];
    const offset = offsets.find((d) => {
      const t = y + d - h;
      if (l < 2 || r > space.clientWidth - 2 || t < 3 || y + d > space.clientHeight) return false;
      return !used.some((b) => l < b.r + 3 && r > b.l - 3 && t < b.y + 2 && y + d > b.t - 2);
    });
    if (!show || offset === undefined) {
      node.style.display = 'none';
      continue;
    }
    used.push({ l, r, t: y + offset - h, y: y + offset });
    node.style.left = x + 'px';
    node.style.top = y + offset + 'px';
    node.style.setProperty('--line', Math.max(0, 9 - offset) + 'px');
  }
}
function paint() {
  planMode = showing || network;
  el('view').textContent = focusWalk ? 'SOLAR WALK' : planMode ? 'PATH VIEW' : 'MAP 02';
  space.classList.toggle('plan', planMode);
  space.classList.toggle('focus', focusWalk);
  space.classList.toggle('small', camera.scale < 0.56);
  el('solar').setAttribute('aria-pressed', String(focusWalk));
  el('solar').textContent = focusWalk ? 'Full campus' : 'Solar walk';
  el('roof').hidden = !focusWalk;
  el('roof').textContent = roofOn ? 'Hide roof' : 'Show roof';
  el('paths').setAttribute('aria-pressed', String(network));
  el('route').textContent = showing ? 'Hide path' : 'Show path';
  view.paint(camera, planMode, roofOn, network, path);
  placeMarkers();
}
function baseScale() {
  return Math.min((space.clientWidth - 24) / WIDTH, (space.clientHeight - 12) / HEIGHT);
}
function frame(walk = false, roof = true) {
  const w = space.clientWidth,
    h = space.clientHeight;
  focusWalk = walk;
  roofOn = roof;
  camera.scale = baseScale();
  let target = [WIDTH / 2, HEIGHT / 2];
  if (walk) {
    const solar = map.solarWalk;
    target = project(solar.opening, solar.centerY, 12);
    camera.scale = Math.min(Math.max(1.7, w / 560), h / 218, 3.2);
  }
  camera.zoom = camera.scale / baseScale();
  camera.x = w / 2 - target[0] * camera.scale;
  camera.y = h / 2 - target[1] * camera.scale;
  paint();
}
function fit() {
  frame(false);
}
function zoom(factor, x = space.clientWidth / 2, y = space.clientHeight / 2) {
  const level = Math.min(Math.max(5, 4 / baseScale()), Math.max(1, camera.zoom * factor));
  if (level === 1) return fit();
  const ratio = level / camera.zoom;
  camera.zoom = level;
  camera.scale *= ratio;
  camera.x = x + (camera.x - x) * ratio;
  camera.y = y + (camera.y - y) * ratio;
  paint();
}
function resize() {
  if (!view) return;
  view.resize();
  frame(focusWalk, roofOn);
}
const intro = 'Choose a route to preview.';
async function updatePath() {
  const id = ++requestId;
  path = null;
  if (showing && focusWalk) fit();
  else paint();
  if (!showing) {
    el('result').textContent = intro;
    return;
  }
  el('result').textContent = 'Finding a path…';
  try {
    const query = new URLSearchParams({ start: start.value, end: end.value });
    const result = offline ? offline.paths[start.value][end.value] : await read('/api/path?' + query);
    if (id !== requestId) return;
    path = result;
    el('result').textContent = 'Shortest path · ' + result.distance + ' map units';
  } catch {
    if (id === requestId) el('result').textContent = 'Unable to load this path.';
  }
  paint();
}
function controls() {
  let dragging;
  space.addEventListener('pointerdown', (e) => {
    if (e.target.closest('button')) return;
    dragging = [e.clientX - camera.x, e.clientY - camera.y];
    space.setPointerCapture(e.pointerId);
  });
  space.addEventListener('pointermove', (e) => {
    if (!dragging) return;
    camera.x = e.clientX - dragging[0];
    camera.y = e.clientY - dragging[1];
    paint();
  });
  space.onlostpointercapture = () => {
    dragging = null;
  };
  space.addEventListener(
    'wheel',
    (e) => {
      e.preventDefault();
      const b = space.getBoundingClientRect();
      zoom(e.deltaY < 0 ? 1.15 : 1 / 1.15, e.clientX - b.left, e.clientY - b.top);
    },
    { passive: false },
  );
  el('fit').onclick = fit;
  el('plus').onclick = () => zoom(1.3);
  el('minus').onclick = () => zoom(1 / 1.3);
  el('names').onclick = () => {
    const b = el('names');
    b.setAttribute('aria-pressed', String(b.getAttribute('aria-pressed') !== 'true'));
    paint();
  };
  el('paths').onclick = () => {
    network = !network;
    if (network && focusWalk) fit();
    else paint();
  };
  el('solar').onclick = () => {
    if (focusWalk) {
      fit();
      return;
    }
    network = showing = false;
    path = null;
    requestId++;
    el('result').textContent = intro;
    frame(true);
  };
  el('roof').onclick = () => {
    roofOn = !roofOn;
    paint();
  };
  start.onchange = end.onchange = updatePath;
  el('route').onclick = () => {
    showing = !showing;
    updatePath();
  };
  new ResizeObserver(resize).observe(space);
}
async function boot() {
  map = offline ? offline.map : await read('/api/map');
  view = await createView(space, map, offline);
  for (const b of map.buildings) {
    start.add(new Option(b.name, b.id));
    const x = b.x + b.w / 2,
      y = b.y + b.d / 2;
    marker(
      b,
      project(x, y, elevation(b) + (b.style === 'mosque' ? 46 : 11)),
      'building',
      project(x, y, 8),
    );
  }
  for (const g of [...map.landmarks, ...map.gates, ...map.areas]) {
    end.add(new Option(g.name, g.id));
    if (map.gates.includes(g)) marker(g, project(...g.point, 31), 'gate');
    if (map.landmarks.includes(g)) marker(g, project(...g.point), 'landmark');
  }
  marker({ name: 'UMT GREENS' }, project(550, 516), 'greens');
  start.value = 'sen';
  end.value = 'field';
  for (const button of document.querySelectorAll('button,select')) button.disabled = false;
  el('result').textContent = intro;
  el('loading').hidden = true;
  controls();
  resize();
}
boot().catch((e) => {
  el('loading').hidden = false;
  el('loading').textContent = 'Could not show the campus. ' + e.message;
  console.error(e);
});
