import { drawCampus, project, WIDTH, HEIGHT } from '/art.js';
const $ = id => document.getElementById(id);
const stage = $('stage'), slider = $('clock'), ink = '#0b1b2e';
const colors=['#ffb270','#85f4d8','#a6caff','#ffdbe9'];
const sizeButtons=[...document.querySelectorAll('#sizes button')];
let campus,art,run,runs,mode='basic',picked=-1,shown=[],w,h,ctx,zoom,left,top,frame,origin,offset;
let time=0,playing=false,rate=1,focus=-1;
const gates=[];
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
  const size = Math.min(0.92,zoom*0.86);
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

// The map is redrawn only for a change of view, never on every animation frame.
function layout() {
  if (!run || !art) return;
  w=stage.clientWidth; h=stage.clientHeight;
  if (w<180 || h<230) return;
  const bg=fitCanvas('map');
  ctx=fitCanvas('people');
  const routes=run.routes.filter(r=>focus<0 || r.gate===focus);
  // Fit both plans, so the campus stays still when you switch between them.
  const extent=[...runs.basic.routes,...runs.smart.routes].filter(r=>focus<0 || r.gate===focus);
  const points=extent.flatMap(r=>r.points.map(p=>project(...p)));
  const xs=points.map(p=>p[0]), ys=points.map(p=>p[1]);
  const x1=Math.min(...xs), x2=Math.max(...xs);
  const y1=Math.min(...ys), y2=Math.max(...ys);
  const compact=w<550;
  zoom=Math.min(2.4,(w-(compact?64:132))/(x2-x1),(h-(compact?166:207))/(y2-y1));
  left=(w-zoom*(x1+x2))/2;
  top=(h-zoom*(y1+y2))/2;
  bg.drawImage(art,left,top,WIDTH*zoom,HEIGHT*zoom);
  for (const r of routes) {
    const path=r.points.map(screen);
    const width=focus>=0?5:compact?2:3.5;
    stroke(bg,path,ink,width+3);
    stroke(bg,path,colors[r.gate],width);
    oval(bg,...path[0],5,5,ink);
    oval(bg,...path[0],3,3,colors[r.gate]);
  }
  gates.forEach((g,i)=>{
    if (focus>=0 && focus!==i) return;
    const [x,y]=screen(g.point);
    oval(bg,x,y,8,8,ink);
    oval(bg,x,y,5,5,colors[i]);
    // Offset the labels away from the directions of incoming walkers.
    const dy=i===3?26:i===1?0:i===0?(compact?-28:-48):(compact?-26:-39);
    const dx=i===1?-52:i===2?25:i===0?-25:0;
    const radius=compact?12:15;
    const px=Math.max(6,Math.min(x+dx-32,w-70));
    bg.fillStyle=ink;
    bg.beginPath();
    bg.roundRect(px,y+dy-radius,64,2*radius,8);
    bg.fill();
    bg.font='bold '+(compact?12:14)+'px "Segoe UI",sans-serif';
    bg.fillStyle=colors[i];
    bg.textAlign='center';bg.textBaseline='middle';
    bg.fillText(g.name,px+32,y+dy);
  });
  paint();
}

// Interpolate the recorded distance along each segment, including all turns.
function locationAt(route,d) {
  for(let j=1;j<route.points.length;j++){
    const a=route.points[j-1], b=route.points[j];
    const len=route.lengths[j-1];
    if (d<=len || j===route.points.length-1) {
      const p=a.map((v,i)=>v+(b[i]-v)*Math.min(1,d/len));
      return [...screen(p),screen(b)[0]>=screen(a)[0]?1:-1];
    }
    d-=len;
  }
}

function paint() {
  if(!run || !ctx || w<180 || h<230) return;
  ctx.clearRect(0,0,w,h);
  const tick=time*run.hz;
  let inside=0,arrived=0,held=0;
  const visible=[];
  if(picked>=0) showRoute(run.routes[run.students[picked].route]);
  gates.forEach(g=>g.arrived=0);
  for(const [n,s] of run.students.entries()){
    const r=run.routes[s.route];
    const local=tick-s.start;
    if (local<0){inside++;continue;}
    if (local>=s.steps.length-1-1e-8){arrived++;gates[r.gate].arrived++;continue;}
    const k=Math.floor(local), change=s.steps[k+1]-s.steps[k];
    const d=s.steps[k]+change*(local-k);
    if (change===0) held++;
    if (focus<0 || r.gate===focus){
      const [x,y,facing]=locationAt(r,d);
      visible.push({n,x,y,facing,d,color:colors[r.gate],active:change>0});
    }
  }
  // Tiny screens use dots so each student remains separately visible.
  visible.sort((a,b)=>a.y-b.y);
  shown=visible;
  for (const p of visible) {
    const radius=Math.max(3,Math.min(8,zoom*9));
    oval(ctx,p.x,p.y,radius,radius,ink);
    oval(ctx,p.x,p.y,radius-1.5,radius-1.5,p.color);
    if(zoom>=.43) student(ctx,p.x,p.y,p.facing,p.d,p.color,p.active);
  }
  const chosen=visible.find(p=>p.n===picked);
  if(chosen) tag(chosen);
  gates.forEach(g=>{
    g.count.textContent=g.arrived+' / '+g.total;
    g.progress.style.transform='scaleX('+(g.total?g.arrived/g.total:0)+')';
  });
  $('elapsed').textContent=time.toFixed(1);
  slider.value=time;
  $('indoor').textContent=inside;
  $('arrived').textContent=arrived;
  $('outside').textContent=run.size-inside-arrived;
  const done=arrived===run.size;
  $('summary').textContent=focus<0?'All gates · '+run.size+' students':gates[focus].name+' · '+gates[focus].total+' students';
  $('detail').textContent=done?'All '+arrived+' students arrived in '+run.duration.toFixed(1)+' simulated seconds.'
    :focus>=0?run.routes.filter(r=>r.gate===focus).map(r=>r.name).join(' · ')+' to '+gates[focus].name
    :!time?'Select a gate to see its routes.'
    :held ? held+' waiting on paths · '+inside+' still inside buildings'
    :mode==='basic'?'Every student walks to the nearest gate.'
    :runs.changed.length+' students were given a quieter gate.';
}

// Highlight the picked student and their route.
function showRoute(route){
  if(focus>=0 && route.gate!==focus) return;
  const path=route.points.map(screen);
  stroke(ctx,path,'#ffffff',8);
  stroke(ctx,path,colors[route.gate],4);
}
function tag({x,y}){
  const lift=zoom>=.43?48*Math.min(.92,zoom*.86):14;
  ctx.beginPath();ctx.ellipse(x,y,15,9,0,0,Math.PI*2);
  ctx.strokeStyle='#fff';ctx.lineWidth=2.5;ctx.stroke();
  ctx.font='bold 12px "Segoe UI",sans-serif';
  ctx.textAlign='center';ctx.textBaseline='middle';
  ctx.fillStyle='#fff';ctx.beginPath();ctx.roundRect(x-22,y-lift-20,44,18,5);ctx.fill();
  ctx.fillStyle=ink;ctx.fillText(run.students[picked].id,x,y-lift-11);
}
function pick(n){
  picked=n;
  $('who').value=n<0?'':n;
  $('answer').hidden=n<0;
  if(n>=0) explain();
  paint();
}
function explain(){
  const s=run.students[picked],why=runs.why[picked],route=run.routes[s.route];
  const arrival=((s.start+s.steps.length-1)/run.hz).toFixed(1);
  const basic=mode==='basic';
  $('reason').textContent=basic
    ?s.id+' starts at '+route.name+' and walks to the nearest gate, '+gates[route.gate].name+'. This rule never checks for queues.'
    :s.id+' starts at '+route.name+'. '+why.reason;
  $('others').replaceChildren(...why.options.map(o=>{
    const row=document.createElement('tr');
    const mine=o.gate===route.gate;
    row.className=mine?'chosen':'';
    const note=basic?(mine?'Nearest':''):o.note;
    for(const text of [o.name,o.distance===null?'—':o.distance+' units',note]){
      const cell=document.createElement('td');cell.textContent=text;row.append(cell);
    }
    row.firstChild.style.color=colors[o.gate];
    return row;
  }));
  const late=!basic && arrival>=(why.slot+1)*runs.slot;
  $('actual').textContent='Reaches the gate at '+arrival+' s in this simulation.'
    +(late?' That is after the planned time, because the queue moved in a different order.':'');
}
$('who').onchange=()=>pick($('who').value===''?-1:Number($('who').value));
$('people').onclick=e=>{
  const box=$('people').getBoundingClientRect();
  const x=e.clientX-box.left,y=e.clientY-box.top;
  let best=-1,near=26;
  for(const p of shown){
    // Students are drawn upwards from their feet, so aim for the middle of the body.
    const d=Math.hypot(p.x-x,p.y-(zoom>=.43?16*zoom:0)-y);
    if(d<near){near=d;best=p.n;}
  }
  pick(best);
};

function selectGate(i) {
  focus=i;
  gates.forEach((g,j)=>g.row.setAttribute('aria-pressed',j===i));
  $('all').setAttribute('aria-pressed',i<0);
  layout();
}
function controls(){
  const done=time>=run.duration;
  $('state').textContent=playing?'Walking':done?'All arrived':time?'Paused':'Ready';
  $('play').textContent=playing?'Pause':done?'Replay':time?'Resume':'Start crowd';
}
function seek(t){
  cancelAnimationFrame(frame);
  playing=false;
  time=Math.min(run.duration,Math.max(0,t));
  paint();controls();
}
function animate(now){
  time=offset+Math.max(0,now-origin)*rate/1000;
  if(time>=run.duration) return seek(run.duration);
  paint();frame=requestAnimationFrame(animate);
}
$('play').onclick=()=>{
  if(playing) return seek(time);
  if(time>=run.duration) time=0;
  offset=time;origin=performance.now();playing=true;
  controls();frame=requestAnimationFrame(animate);
};
$('reset').onclick=()=>seek(0);
slider.oninput=()=>seek(slider.valueAsNumber);
$('all').onclick=()=>selectGate(-1);
$('rate').onchange=()=>{rate=Number($('rate').value);offset=time;origin=performance.now();};
new ResizeObserver(layout).observe(stage);

// Switch between the two plans at the same moment in time.
function choose(name){
  if(run && playing) seek(time);
  mode=name;run=runs[name];
  time=Math.min(time,run.duration);
  gates.forEach((g,i)=>g.total=run.summary.gates[i]);
  $('total').textContent=run.duration.toFixed(1);
  slider.max=run.duration;
  $('basic').setAttribute('aria-pressed',name==='basic');
  $('smart').setAttribute('aria-pressed',name==='smart');
  layout();controls();
  if(picked>=0) explain();
}
$('basic').onclick=()=>choose('basic');
$('smart').onclick=()=>choose('smart');

async function get(url){
  const response=await fetch(url);
  if(!response.ok)throw new Error('Unable to load '+url);
  return response.json();
}
function errorMessage(e){
  console.error(e);
  $('state').textContent='Error';
  $('detail').textContent='Check the Python terminal, then refresh this page.';
}
async function load(size){
  cancelAnimationFrame(frame);playing=false;
  const inputs=[...document.querySelectorAll('button, input, select')];
  inputs.forEach(el=>el.disabled=true);
  $('state').textContent='Planning';
  $('detail').textContent='Python is planning the gates. This can take a few seconds.';
  try{
    runs=await get('/api/compare?size='+size);
    for (const name of ['basic','smart']) {
      const next=runs[name];
      next.duration=next.ticks/next.hz;
      next.routes.forEach(r=>{
        r.lengths=r.points.slice(1).map(([x,y],i)=>Math.hypot(x-r.points[i][0],y-r.points[i][1]));
      });
      $(name+'Last').textContent=next.summary.last_arrival.toFixed(1)+' s';
      $(name+'Wait').textContent=next.summary.average_wait.toFixed(1)+' s';
    }
    picked=-1;
    $('who').replaceChildren(new Option('Click a student',''),
      ...runs.basic.students.map((s,n)=>new Option(s.id+(runs.why[n].moved?' (moved)':''),n)));
    $('answer').hidden=true;
    time=0;
    choose(mode);
    sizeButtons.forEach(b=>b.setAttribute('aria-pressed',Number(b.textContent)===size));
    selectGate(-1);controls();
    inputs.forEach(el=>el.disabled=false);
  }catch(e){errorMessage(e);}
}
try{
  campus=await get('/api/map');
  art=drawCampus(campus,true,false);
  campus.gates.forEach((g,i)=>{
    const row=document.createElement('button');
    row.className='track';
    row.style.setProperty('--color',colors[i]);
    row.innerHTML='<span class="row"><strong></strong><small></small></span><i><span></span></i>';
    row.querySelector('strong').textContent=g.name;
    row.onclick=()=>selectGate(focus===i?-1:i);
    $('list').append(row);
    gates.push({...g,row,count:row.querySelector('small'),progress:row.querySelector('i span')});
  });
  sizeButtons.forEach(b=>b.onclick=()=>load(Number(b.textContent)));
  await load(25);
}catch(e){errorMessage(e);}
