import { drawCampus, project, WIDTH, HEIGHT } from '/art.js';
const $ = id => document.getElementById(id);
const stage = $('stage'), slider = $('clock'), ink = '#0b1b2e';
const colors = ['#ffad6e', '#81ecd2', '#8fccff', '#f4a8e2', '#ffe080'];
let w, h, art, group, ctx, left, top, zoom, frame, origin, offset;
let time = 0, rate = 1, playing = false, focus = false, selected = 0;
function screen(point) {
  const [x, y] = project(...point);
  return [left + zoom*x, top + zoom*y];
}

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
function student(c, x, y, facing, distance, color, active) {
  const stride = playing && active ? Math.sin(distance * Math.PI / 10) : 0;
  const size = focus ? 1.08 : w < 530 ? 0.51 : 0.79;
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
  stroke(c, [[0,-23],[0,-15]], color, 12);
  stroke(c, [[-7,-23],[-7,-16]], '#183653', 7);
  stroke(c, [[-8,-22],[-8,-18]], '#4883ac', 3.5);
  oval(c, 1,-33, 9.2,9.4, ink);
  oval(c, 2.8,-32, 7,7,'#f5b77e');
  oval(c, .1,-37, 8.7,5.7, '#302637');
  oval(c, -4.6,-34, 3.5,4.8,'#302637');
  oval(c, 7,-32, 1.25,1.5, ink);
  stroke(c, [[-3,-24],[-4-stride*3,-19],[1-stride*6,-16]], ink, 6);
  stroke(c, [[-3,-24],[-4-stride*3,-19],[1-stride*6,-16]], color, 4.3);
  oval(c, 1-stride*6,-16,2.4,2.4,'#ffc28d');
  c.restore();
}

// Store the static campus separately from the moving figures.
function layout() {
  if (!art) return;
  w = stage.clientWidth;
  h = stage.clientHeight;
  const bg = fitCanvas('map');
  ctx = fitCanvas('people');
  const compact = w < 530;
  const extent = focus ? group.students[selected].points.map(p => project(...p))
    : [[0,0],[WIDTH,HEIGHT]];
  const xs = extent.map(p=>p[0]), ys = extent.map(p=>p[1]);
  const dx = Math.max(...xs) - Math.min(...xs);
  const dy = Math.max(...ys) - Math.min(...ys);
  const padX = focus ? 96 : compact ? 14 : 28;
  const padY = focus ? (compact ? 184 : 240) : compact ? 100 : 139;
  zoom = Math.min(2.4, (w-padX)/Math.max(1,dx), (h-padY)/Math.max(1,dy));
  left = w/2 - zoom*(Math.min(...xs) + dx/2);
  top = h/2 + (focus ? 27 : 12) - zoom*(Math.min(...ys) + dy/2);
  bg.drawImage(art,left,top,WIDTH*zoom,HEIGHT*zoom);
  group.students.forEach((s,i) => {
    if (focus && i !== selected) return;
    const path = s.points.map(screen);
    const thick = (compact ? 2 : 3.5) + (i === selected ? 1 : 0);
    stroke(bg,path,ink,thick+3);
    stroke(bg,path,s.color,thick);
    const [x,y] = path.at(-1);
    oval(bg,x,y,7,7,ink);
    oval(bg,x,y,4.5,4.5,s.color);
  });
  paint();
}

function mark(s, x, y, done, chosen) {
  const small = w < 530 && !focus;
  const text = s.id;
  ctx.font = 'bold ' + (small ? 10 : 13) + 'px "Segoe UI", sans-serif';
  const width = ctx.measureText(text).width + 12;
  const height = small ? 17 : 22;
  const px = Math.max(3, Math.min(x-width/2 - (!focus && s.id === 'S005' ? width : 0), w-width-3));
  let py = y - (focus ? 75 : small ? 43 : 61);
  if (py < (w < 530 ? 42 : 66)) py = y+9;
  ctx.beginPath();
  ctx.roundRect(px,py,width,height,6);
  ctx.fillStyle = chosen ? s.color : ink;
  ctx.fill();
  ctx.fillStyle = chosen ? ink : s.color;
  if (done) stroke(ctx, [[px+5,py+height-1],[px+width-5,py+height-1]],s.color,2);
  ctx.textBaseline = 'middle';
  ctx.fillText(text,px+6,py+height/2+0.5);
}

// The same simulated time drives all five students. No one walks past a goal.
function paint() {
  ctx.clearRect(0,0,w,h);
  let count = 0;
  group.students.forEach((s,i) => {
    const done = time >= s.duration;
    const d = done ? s.distance : time*s.speed;
    if (done) count++;
    const index = Math.min(Math.floor(d),s.positions.length-2);
    const a = s.positions[index], b = s.positions[index+1];
    const p = a.map((n,j)=>n+(b[j]-n)*(d-index));
    const walked = Math.floor(d+1e-8);
    s.progress.style.transform = 'scaleX(' + d/s.distance + ')';
    s.status.textContent = done ? 'Arrived · ' + s.duration.toFixed(2) + ' s' : walked+' / '+s.distance;
    s.status.classList.toggle('finished',done);
    if (i === selected) {
      $('position').textContent = '('+p.map(Math.round).join(', ')+')';
      $('units').textContent = walked+' / '+s.distance+' units';
    }
    if (focus && i !== selected) return;
    const [x,y] = screen(p);
    oval(ctx,x,y,10,6,ink);
    oval(ctx,x,y,8,4,s.color);
    student(ctx,x,y,screen(b)[0] >= screen(a)[0] ? 1 : -1,d,s.color,!done);
    mark(s,x,y,done,i===selected);
  });
  $('arrived').textContent = count;
  $('moving').textContent = group.students.length-count;
  $('action').textContent = playing || count === group.students.length ? 'walking' : time ? 'paused' : 'ready';
  $('elapsed').textContent = time.toFixed(2);
  slider.value = time;
}

function selectStudent(i, close) {
  if (!art) return;
  selected = i;
  focus = close;
  group.students.forEach((s,j)=>s.row.setAttribute('aria-pressed',i===j));
  const s = group.students[i];
  $('all').setAttribute('aria-pressed',!focus);
  $('focus').setAttribute('aria-pressed',focus);
  $('focus').textContent = 'Follow '+s.id;
  $('detail').style.setProperty('--highlight',s.color);
  $('who').textContent = s.id;
  $('speed').textContent = s.speed+' units/s';
  layout();
}

function updateControls() {
  const done = time >= group.duration;
  $('state').textContent = playing ? 'Walking' : done ? 'All arrived' : time ? 'Paused' : 'Ready';
  $('play').textContent = playing ? 'Pause' : done ? 'Replay' : time ? 'Resume' : 'Start group';
}
function seek(t) {
  cancelAnimationFrame(frame);
  playing = false;
  time = Math.min(group.duration,Math.max(0,t));
  paint();
  updateControls();
}
function tick(now) {
  time = offset + Math.max(0, now-origin)*rate/1000;
  if (time >= group.duration) return seek(group.duration);
  paint();
  frame = requestAnimationFrame(tick);
}
$('play').onclick = () => {
  if (playing) return seek(time);
  if (time >= group.duration) time = 0;
  offset = time;
  origin = performance.now();
  playing = true;
  updateControls();
  frame = requestAnimationFrame(tick);
};
$('reset').onclick = () => seek(0);
$('rate').onchange = () => {
  rate = Number($('rate').value);
  offset = time;
  origin = performance.now();
};
slider.oninput = () => seek(slider.value === slider.max ? group.duration : slider.valueAsNumber);
$('all').onclick = () => selectStudent(selected,false);
$('focus').onclick = () => selectStudent(selected,true);
new ResizeObserver(layout).observe(stage);

async function get(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error('Failed to load '+url);
  return r.json();
}

try {
  const [campus, data] = await Promise.all([get('/api/map'),get('/api/group')]);
  group = data;
  group.students.forEach((s,i) => {
    s.color = colors[i];
    const button = document.createElement('button');
    button.className = 'track';
    button.style.setProperty('--color',s.color);
    button.innerHTML = '<span class="row"><strong></strong><small></small></span><span class="route"></span><i><span></span></i>';
    button.querySelector('strong').textContent = s.id;
    button.querySelector('.route').textContent = s.start+' to '+s.goal;
    s.status = button.querySelector('small');
    s.progress = button.querySelector('i span');
    s.row = button;
    button.onclick = () => selectStudent(i, true);
    $('list').append(button);
  });
  $('detail').innerHTML = '<strong id="who"></strong><span id="units"></span><span id="position"></span><span id="speed"></span>';
  slider.max = group.duration.toFixed(2);
  $('total').textContent = slider.max;
  art = drawCampus(campus,true,false);
  selectStudent(0,false);
  updateControls();
  for (const el of [slider,$('reset'),$('play')]) el.disabled = false;
} catch (err) {
  $('state').textContent = 'Error';
  $('detail').textContent = 'Check the Python terminal and refresh.';
  console.error(err);
}
