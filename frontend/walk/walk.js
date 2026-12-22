import { drawCampus, project, WIDTH, HEIGHT } from '/art.js';

const $ = id => document.getElementById(id);
const stage = $('stage'), slider = $('time'), start = $('start'), end = $('end');
const ink = '#0b1b2e', mint = '#82e7cc', gold = '#ffd36b';
let campus, run, view, full = false, playing = false, time = 0, origin, frame;
let w, h, scale, left, top;
const drawings = new Map();
const screenPoint = point => {
  const [x, y] = project(...point);
  return [left + x * scale, top + y * scale];
};

function fitCanvas(id) {
  const el = $(id), dpr = Math.min(2, window.devicePixelRatio || 1);
  el.width = Math.round(w * dpr);
  el.height = Math.round(h * dpr);
  const context = el.getContext('2d');
  context.scale(dpr, dpr);
  context.lineJoin = context.lineCap = 'round';
  return context;
}

function stroke(c, pts, color, width) {
  c.beginPath();
  for (const [x, y] of pts) c.lineTo(x, y);
  c.strokeStyle = color;
  c.lineWidth = width;
  c.stroke();
}
function oval(c, x, y, rx, ry, color) {
  c.fillStyle = color;
  c.beginPath();
  c.ellipse(x, y, rx, ry, 0, 0, Math.PI * 2);
  c.fill();
}
function label(c, name, x, y, color, align = 0) {
  c.font = 'bold 13px "Segoe UI", sans-serif';
  const width = c.measureText(name).width + 18;
  x = Math.max(7, Math.min(w - width - 7, x + (align - 1) * width / 2));
  y = Math.max(4, Math.min(h - 31, y - 13));
  c.fillStyle = ink;
  c.beginPath();
  c.roundRect(x, y, width, 26, 7);
  c.fill();
  c.textBaseline = 'middle';
  c.fillStyle = color;
  c.fillText(name, x + 9, y + 13.5);
}

// Redraw the large campus only after a resize or route/view change.
function layout() {
  if (!run) return;
  w = stage.clientWidth;
  h = stage.clientHeight;
  const bg = fitCanvas('background');
  view = fitCanvas('motion');
  const detailed = !full && start.value === 'sen' && end.value === 'field';
  // Lower buildings on other paths so that S001 is always in sight.
  if (!drawings.has(detailed)) drawings.set(detailed, drawCampus(campus, !detailed, false));
  const art = drawings.get(detailed);
  const corners = run.points.map(p => project(...p));
  const xs = corners.map(p => p[0]), ys = corners.map(p => p[1]);
  const x1 = Math.min(...xs), x2 = Math.max(...xs);
  const y1 = Math.min(...ys), y2 = Math.max(...ys);
  if (full) {
    scale = Math.min((w - 20) / WIDTH, (h - 94) / HEIGHT);
    left = (w - WIDTH * scale) / 2;
    top = (h - HEIGHT * scale) / 2 + 8;
  } else {
    scale = Math.min(2.65, (w - (w < 530 ? 90 : 246)) / (x2 - x1 || 1),
      (h - 210) / (y2 - y1 || 1), w / 325, h / 202);
    left = (w - (x1 + x2) * scale) / 2;
    top = (h - (y1 + y2) * scale) / 2 + 25;
  }
  bg.drawImage(art, left, top, WIDTH * scale, HEIGHT * scale);
  const path = run.points.map(screenPoint);
  stroke(bg, path, ink, full ? 7 : 10);
  stroke(bg, path, gold, full ? 4 : 6);
  const [sx, sy] = path[0], [ex, ey] = path.at(-1);
  for (const [x, y, color] of [[sx,sy,mint], [ex,ey,gold]]) {
    oval(bg, x, y, 10, 10, ink);
    oval(bg, x, y, 6.5, 6.5, color);
  }
  if (!full) {
    const sign = ex >= sx ? 1 : -1;
    const wide = w >= 530 && Math.abs(ex - sx) > 60;
    label(bg, start.selectedOptions[0].text, sx - (wide ? 20 * sign : 0),
      sy + (wide ? 0 : detailed ? 65 : 34), 'white', wide ? -sign : 0);
    label(bg, end.selectedOptions[0].text, ex + (wide ? 20 * sign : 0),
      ey + (wide ? 0 : 34), gold, wide ? sign : 0);
  }
  paint();
}

// A small backpack, alternating steps and an arm swing show the direction of travel.
function student(c, x, y, facing, distance) {
  const stride = playing ? Math.sin(distance * Math.PI / 10) : 0;
  const size = full ? 0.69 : w < 530 ? 0.85 : 1.12;
  c.save();
  c.translate(x, y);
  c.scale(facing * size, size);
  oval(c, 0, 0, 16, 5.5, '#09162955');
  c.translate(0, -Math.abs(stride) * 1.7);
  for (const side of [1, -1]) {
    const foot = side * (3 + stride * 5);
    const lift = Math.max(0, side * stride) * 3;
    stroke(c, [[side*2,-15],[foot*.65+1,-8],[foot,-2-lift]], ink, 5.8);
    stroke(c, [[foot-1,-2-lift],[foot+2,-2-lift]], '#fff9df', 3.4);
  }
  stroke(c, [[3,-24],[7,-19],[9+stride*4,-16]], '#ad472a', 5);
  stroke(c, [[0,-23],[0,-15]], ink, 15);
  stroke(c, [[0,-23],[0,-15]], '#ff7844', 12);
  stroke(c, [[-7,-23],[-7,-16]], '#183653', 7);
  stroke(c, [[-8,-22],[-8,-18]], '#4883ac', 3.5);
  oval(c, 1,-33, 9.2,9.4, ink);
  oval(c, 2.8,-32, 7,7,'#f5b77e');
  oval(c, .1,-37, 8.7,5.7, '#302637');
  oval(c, -4.6,-34, 3.5,4.8,'#302637');
  oval(c, 7,-32, 1.25,1.5, ink);
  stroke(c, [[-3,-24],[-4-stride*3,-19],[1-stride*6,-16]], '#a33b26', 6);
  stroke(c, [[-3,-24],[-4-stride*3,-19],[1-stride*6,-16]], '#ff9263', 4.3);
  oval(c, 1-stride*6,-16,2.4,2.4,'#ffc28d');
  c.restore();
  label(c, run.student_id, x, y - 44 * size - 18, mint);
}

function paint() {
  const d = Math.min(run.distance, time * run.speed);
  const i = Math.min(Math.floor(d), run.positions.length - 2);
  const a = run.positions[i], b = run.positions[i + 1];
  const p = a.map((v, j) => v + (b[j] - v) * (d - i));
  const [x, y] = screenPoint(p);
  view.clearRect(0, 0, w, h);
  const walked = [];
  let length = 0;
  for (let j = 0; j < run.points.length; j++) {
    const point = run.points[j];
    if (j) {
      const prev = run.points[j-1];
      length += Math.hypot(point[0]-prev[0], point[1]-prev[1]);
    }
    if (length > d) break;
    walked.push(screenPoint(point));
  }
  stroke(view, [...walked, [x, y]], mint, full ? 4 : 6);
  student(view, x, y, screenPoint(b)[0] >= screenPoint(a)[0] ? 1 : -1, d);
  $('position').textContent = '(' + p.map(Math.round).join(', ') + ')';
  $('distance').textContent = time >= run.duration ? run.distance : Math.floor(d + 1e-8);
  $('elapsed').textContent = formatSeconds(time);
  slider.value = time;
}
const formatSeconds = t => String(Number(t.toFixed(2)));
function status() {
  const done = time >= run.duration;
  $('state').textContent = playing ? 'Walking' : done ? 'Arrived' : time ? 'Paused' : 'Ready';
  $('play').textContent = playing ? 'Pause' : done ? 'Replay' : time ? 'Resume' : 'Start walk';
  $('note').textContent = done
    ? run.student_id + ' reached ' + end.selectedOptions[0].text + ' in ' + formatSeconds(time) + ' simulated seconds.'
    : 'Drag the slider to check the student’s position at any time.';
}
function stop() {
  playing = false;
  cancelAnimationFrame(frame);
}
function seek(t) {
  stop();
  time = Math.min(t, run.duration);
  paint();
  status();
}
function tick(now) {
  time = Math.min(run.duration, Math.max(0, now - origin) / 1000);
  if (time >= run.duration) return seek(run.duration);
  paint();
  frame = requestAnimationFrame(tick);
}
$('play').onclick = () => {
  if (playing) return seek(time);
  if (time >= run.duration) time = 0;
  playing = true;
  origin = performance.now() - time * 1000;
  status();
  frame = requestAnimationFrame(tick);
};
slider.oninput = () => seek(slider.value === slider.max ? run.duration : slider.valueAsNumber);
$('reset').onclick = () => seek(0);
for (const mode of ['near','far']) {
  $(mode).onclick = () => {
    full = mode === 'far';
    $('near').setAttribute('aria-pressed', !full);
    $('far').setAttribute('aria-pressed', full);
    layout();
  };
}
new ResizeObserver(layout).observe(stage);

async function request(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error('Could not load ' + url);
  return response.json();
}
function failure(error) {
  $('state').textContent = 'Error';
  $('note').textContent = 'Check that the Python server is running, then refresh the page.';
  console.error(error);
}
async function loadWalk() {
  stop();
  run = null;
  const controls = [start, end, slider, $('play'), $('reset')];
  controls.forEach(el => el.disabled = true);
  $('state').textContent = 'Loading';
  try {
    run = await request('/api/walk?' + new URLSearchParams({ start:start.value, end:end.value }));
    time = 0;
    slider.max = Math.ceil(run.duration * 100) / 100;
    $('who').textContent = run.student_id;
    $('total').textContent = '/ ' + run.distance + ' units';
    $('duration').textContent = '/ ' + formatSeconds(run.duration) + ' s';
    $('speed').textContent = run.speed + ' units/s';
    layout();
    status();
    controls.forEach(el => el.disabled = false);
  } catch (error) { failure(error); }
}
try {
  campus = await request('/api/map');
  for (const b of campus.buildings) start.add(new Option(b.name, b.id));
  for (const g of [...campus.landmarks, ...campus.gates, ...campus.areas]) end.add(new Option(g.name, g.id));
  start.value = 'sen';
  end.value = 'field';
  start.onchange = end.onchange = loadWalk;
  await loadWalk();
} catch (error) { failure(error); }
