import { drawCampus, project, WIDTH, HEIGHT } from '/art.js';
const $ = id => document.getElementById(id);
const stage = $('stage'), slider = $('clock'), ink = '#0b1b2e';
const colors = ['#ffad6e', '#81ecd2', '#8fccff', '#f4a8e2', '#ffe080'];
let w,h,art,ctx,frame,origin,offset,zoom,top,left,data,group;
let time=0, rate=1, playing=false;
const rows=[];
function screen(point) {
  const [x,y]=project(...point);
  return [left+x*zoom,top+y*zoom];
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
  const size = Math.min(1.1,zoom * 0.94);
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

function badge(c,x,y,text,color,font) {
  c.font='bold '+font+'px "Segoe UI",sans-serif';
  const pad=font*.4, width=c.measureText(text).width+pad*2;
  c.beginPath();
  c.roundRect(x-width/2,y-font*.8,width,font*1.6,5);
  c.fillStyle=ink;
  c.fill();
  c.textBaseline='middle';
  c.textAlign='center';
  c.fillStyle=color;
  c.fillText(text,x,y+.4);
}

function layout() {
  if (!art) return;
  w=stage.clientWidth;
  h=stage.clientHeight;
  // Responsive layout can briefly give the map an empty grid cell.
  if (w < 150 || h < 220) return;
  const bg=fitCanvas('map');
  ctx=fitCanvas('people');
  const [x1,y1]=project(...data.path[0]);
  const [x2,y2]=project(...data.path.at(-1));
  zoom=Math.min((w-(w<550?64:124))/(x1-x2),(h-202)/(y2-y1),2.6);
  left=(w-zoom*(x1+x2))/2;
  top=(h-zoom*(y1+y2))/2+12;
  bg.drawImage(art,left,top,WIDTH*zoom,HEIGHT*zoom);
  const path=data.path.map(screen);
  stroke(bg,path,ink,8);
  stroke(bg,path,'#82e7cc',4);
  const [x,y]=path.at(-1);
  oval(bg,x,y,10,10,ink);
  oval(bg,x,y,6,6,'#82e7cc');
  badge(bg,x,y+26,'Finish','#82e7cc',w<530?11:14);
  paint();
}

function paint() {
  if (!ctx || w < 150 || h < 220) return;
  // Interpolate between Python snapshots. This lane is straight, heading west.
  const t=time*data.hz, index=Math.floor(t);
  const now=group.frames[index], next=group.frames[index+1] || now;
  ctx.clearRect(0,0,w,h);
  let waiting=0,arrived=0;
  now.forEach(([distance,state,speed],i)=>{
    const row=rows[i];
    const stopped=state==='Waiting'||state==='Stopped';
    row.state.textContent=time===0 && !playing?'Ready':state;
    row.state.classList.toggle('hold',stopped);
    row.speed.textContent='Now '+(time===0 && !playing?0:speed)+' units/s';
    if (state==='Arrived') {arrived++;return;}
    if (stopped) waiting++;
    const d=distance+(next[i][0]-distance)*(t-index);
    const [x,y]=screen([data.path[0][0]-d,data.path[0][1]]);
    const radius=Math.min(12,zoom*11);
    oval(ctx,x,y,radius,radius*.52,ink);
    oval(ctx,x,y,radius*.78,radius*.4,stopped?'#ffe080':colors[i]);
    student(ctx,x,y,-1,d,colors[i],speed>0);
    const narrow=zoom<1.52;
    const label=narrow?String(i+1):row.id;
    badge(ctx,x,y-Math.min(1.1,zoom*.94)*45-12,label,colors[i],narrow?10:12);
  });
  $('waiting').textContent=waiting;
  $('arrived').textContent=arrived;
  $('elapsed').textContent=time.toFixed(1);
  slider.value=time;
  let message='The faster students slow down as they catch up with S001.';
  if (!time) message='All five students walk left. S001 leads the line.';
  else if (waiting) message='S001 has stopped. The other four students wait behind S001.';
  else if (arrived===5) message='All five finished in '+group.duration+' seconds. Change the stop setting to compare both runs.';
  else if (arrived) message='Students leave the path one by one as they reach the finish.';
  else if (time>=10 && $('pauseLead').checked) message='The line is moving again. Each student keeps a gap of 30 map units.';
  else if (time>=6) message='Everyone is moving at the leader’s speed of 20 units per second.';
  $('detail').textContent=message;
}
function updateControls() {
  const done = time >= group.duration;
  $('state').textContent = playing ? 'Walking' : done ? 'All arrived' : time ? 'Paused' : 'Ready';
  $('play').textContent = playing ? 'Pause' : done ? 'Replay' : time ? 'Resume' : 'Start walk';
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
function chooseRun() {
  group=$('pauseLead').checked ? data.stops : data.continuous;
  slider.max=group.duration;
  $('total').textContent=group.duration;
  seek(0);
}
$('pauseLead').onchange=chooseRun;
$('jump').onclick=()=>seek(8);
new ResizeObserver(layout).observe(stage);
async function get(url) {
  const r=await fetch(url);
  if (!r.ok) throw new Error(url);
  return r.json();
}
try {
  const [campus,experiment]=await Promise.all([get('/api/map'),get('/api/queue')]);
  data=experiment;
  $('gap').textContent=data.gap+' units';
  data.speeds.forEach((speed,i)=>{
    const item=document.createElement('div');
    item.className='track';
    item.style.setProperty('--color',colors[i]);
    item.innerHTML='<div class="row"><strong></strong><b></b></div><div class="row"><small></small><small></small></div>';
    const id='S'+String(i+1).padStart(3,'0');
    item.querySelector('strong').textContent=id;
    const [preferred,actual]=item.querySelectorAll('small');
    preferred.textContent='Usual '+speed+' units/s';
    rows.push({id,state:item.querySelector('b'),speed:actual});
    $('list').append(item);
  });
  art=drawCampus(campus,false,false);
  group=data.stops;
  layout();
  chooseRun();
  for (const el of [slider,$('play'),$('pauseLead'),$('jump'),$('reset')]) el.disabled=false;
} catch(error) {
  $('state').textContent='Error';
  $('detail').textContent='Check the Python terminal and refresh.';
  console.error(error);
}
