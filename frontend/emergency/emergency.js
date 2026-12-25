import { drawCampus, project, WIDTH, HEIGHT } from '/art.js';
const $ = id => document.getElementById(id);
const stage = $('stage'), slider = $('clock'), ink = '#0b1b2e';
const colors=['#ffb270','#85f4d8','#a6caff','#ffdbe9'];
const sizeButtons=[...document.querySelectorAll('#sizes button')];
let campus,art,run,runs,mode='smart',size=25,picked=-1,shown=[],w,h,ctx,zoom,left,top,frame,origin,offset;
let time=0,playing=false,rate=1,focus=-1;
const gates=[];
// Below this zoom, students are drawn as dots because figures would be too small.
const FIGURES=.36;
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
  const places=focus<0?[...campus.gates.map(g=>g.point),...campus.buildings.map(b=>b.door)]
    :[...run.students.values()].flatMap(s=>s.legs.filter(l=>l.gate===focus).flatMap(l=>l.points));
  const points=(places.length?places:[campus.gates[focus].point,campus.gates[focus].join]).map(p=>project(...p));
  const xs=points.map(p=>p[0]), ys=points.map(p=>p[1]);
  const x1=Math.min(...xs), x2=Math.max(...xs);
  const y1=Math.min(...ys), y2=Math.max(...ys);
  const compact=w<550;
  zoom=Math.min(2.4,(w-(compact?64:132))/(x2-x1),(h-(compact?166:207))/(y2-y1));
  left=(w-zoom*(x1+x2))/2;
  top=(h-zoom*(y1+y2))/2;
  bg.drawImage(art,left,top,WIDTH*zoom,HEIGHT*zoom);
  paint();
}

// Labels are drawn after the routes, so a line never hides them.
function drawLabels(bg){
  const compact=w<550;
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
}

// Where is this student at this moment? The recording has one position per step.
function stateAt(s,tick){
  if(s.end!==null && tick>=s.end-1e-8) return 'out';
  if(s.stranded.some(([a,b])=>tick>=a && (b===null || tick<b))) return 'stranded';
  return s.start===null || tick<s.start?'inside':'walking';
}
function legAt(s,tick){
  let leg=s.legs[0];
  for(const l of s.legs) if(l.tick<=tick+1e-8) leg=l;
  return leg;
}
function positionAt(s,tick){
  const local=Math.max(0,tick-s.start),k=Math.min(Math.floor(local),s.positions.length-1);
  const a=s.positions[k],b=s.positions[k+1]||a,part=local-k;
  const p=a.map((v,i)=>v+(b[i]-v)*Math.min(1,part));
  const back=s.positions[Math.max(0,k-1)];
  const from=screen(a),to=screen(b[0]===a[0]&&b[1]===a[1]?a:b),old=screen(back);
  const dx=to[0]-from[0]||from[0]-old[0];
  return {at:screen(p),facing:dx>=0?1:-1,moving:a[0]!==b[0]||a[1]!==b[1],d:(k+part)*s.speed/run.hz};
}
const happened=tick=>runs.scenario.events.filter(e=>Math.round(e.time*run.hz)<=tick+1e-8);

// Draw what is closed, blocked or burning right now.
function drawHazards(tick){
  const closed=new Set();
  for(const e of happened(tick)){
    (e.close_gates||[]).forEach(id=>closed.add(id));
    (e.open_gates||[]).forEach(id=>closed.delete(id));
    for(const f of e.fires||[]){
      ctx.beginPath();
      for(let i=0;i<=40;i++){
        const t=i*Math.PI/20;
        ctx.lineTo(...screen([f.center[0]+f.radius*Math.cos(t),f.center[1]+f.radius*Math.sin(t)]));
      }
      ctx.fillStyle='#ff4a2b66';ctx.fill();
      ctx.strokeStyle='#ff6a4d';ctx.lineWidth=2.5;ctx.stroke();
      for(const [dx,dy,size] of [[-26,4,.8],[24,8,.85],[0,-4,1.15]]) flame(f.center[0]+dx,f.center[1]+dy,size,dx);
    }
    for(const [a,b] of e.block_paths||[]) bar([(a[0]+b[0])/2,(a[1]+b[1])/2]);
  }
  gates.forEach(g=>{if(closed.has(g.id) && (focus<0 || gates[focus]===g)) bar(g.point);});
}
function flame(x,y,size,seed){
  const [px,py]=screen([x,y]),k=size*Math.min(1.5,zoom*1.9);
  const sway=playing?Math.sin(time*9+seed)*2.5*k:0;
  for(const [r,color] of [[1,'#ff5a2a'],[.62,'#ffb52e'],[.3,'#fff0a6']]){
    ctx.fillStyle=color;ctx.beginPath();
    ctx.moveTo(px+sway*r,py-34*k*r);
    ctx.bezierCurveTo(px+16*k*r,py-14*k*r,px+13*k*r,py+3*k,px,py+3*k);
    ctx.bezierCurveTo(px-13*k*r,py+3*k,px-16*k*r,py-14*k*r,px+sway*r,py-34*k*r);
    ctx.fill();
  }
}
function bar(point){
  const [x,y]=screen(point);
  for(const [dx,dy] of [[11,7],[11,-7]]){
    stroke(ctx,[[x-dx,y-dy],[x+dx,y+dy]],ink,9);
    stroke(ctx,[[x-dx,y-dy],[x+dx,y+dy]],'#ff5d5d',5);
  }
}
// The routes that people are using at this moment. The same line is drawn only once.
function drawRoutes(tick){
  const lines=new Map();
  run.students.forEach((s,n)=>{
    const state=stateAt(s,tick);
    if(state==='out' || state==='stranded') return;
    const leg=legAt(s,tick);
    if(focus>=0 && leg.gate!==focus) return;
    leg.points.slice(1).forEach((p,i)=>lines.set([leg.points[i],p,leg.gate].join(),[leg.points[i],p,leg.gate]));
  });
  const all=[...lines.values()].map(([a,b,g])=>[[screen(a),screen(b)],g]);
  const width=focus>=0?5:w<550?2:3.5;
  for(const [line] of all) stroke(ctx,line,ink,width+3);
  for(const [line,g] of all) stroke(ctx,line,colors[g],width);
}

function paint() {
  if(!run || !ctx || w<180 || h<230) return;
  ctx.clearRect(0,0,w,h);
  const tick=time*run.hz;
  let inside=0,arrived=0,held=0,stranded=0;
  const visible=[],waitingInside=new Map();
  drawRoutes(tick);
  if(picked>=0 && ['inside','walking'].includes(stateAt(run.students[picked],tick))) showRoute(legAt(run.students[picked],tick));
  drawLabels(ctx);
  drawHazards(tick);
  gates.forEach(g=>{g.arrived=0;g.total=0;g.waiting=0;});
  for(const [n,s] of run.students.entries()){
    const state=stateAt(s,tick),leg=legAt(s,tick);
    if(state==='stranded') stranded++;
    else gates[leg.gate].total++;
    if(state==='out'){arrived++;gates[leg.gate].arrived++;continue;}
    if(state==='inside'){inside++;continue;}
    if(s.start===null || tick<s.start){
      waitingInside.set(s.building,(waitingInside.get(s.building)||0)+1);continue;
    }
    const p=positionAt(s,tick);
    if(state==='walking' && !p.moving){held++;gates[leg.gate].waiting++;}
    if(focus<0 || leg.gate===focus || state==='stranded')
      visible.push({n,x:p.at[0],y:p.at[1],facing:p.facing,d:p.d,color:state==='stranded'?'#ff8f86':colors[leg.gate],active:p.moving});
  }
  // Tiny screens use dots so each student remains separately visible.
  visible.sort((a,b)=>a.y-b.y);
  shown=visible;
  for (const p of visible) {
    const radius=Math.max(3,Math.min(8,zoom*9));
    oval(ctx,p.x,p.y,radius,radius,ink);
    oval(ctx,p.x,p.y,radius-1.5,radius-1.5,p.color);
    if(zoom>=FIGURES) student(ctx,p.x,p.y,p.facing,p.d,p.color,p.active);
  }
  for(const [b,count] of waitingInside) badge(campus.buildings[b].door,count);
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
  $('stuck').textContent=stranded;
  $('outside').textContent=run.students.length-inside-arrived-stranded;
  const done=time>=run.duration-1e-8,latest=happened(tick).at(-1);
  $('alert').hidden=!latest || time-latest.time>6 || done;
  if(latest) $('alert').textContent=latest.time+' s · '+latest.name;
  $('summary').textContent=focus<0?'All gates · '+run.students.length+' students':gates[focus].name+' · '+gates[focus].total+' students';
  const s=run.summary,entry=run.log.filter(e=>e.time<=time+1e-8).at(-1);
  $('detail').textContent=done
    ?s.evacuated+' students got out in '+s.last_out.toFixed(1)+' s.'+(s.stranded?' '+s.stranded+' stranded: no safe route.':'')
    :!time?(mode==='basic'?'Everyone walks to the nearest open gate.':'The AI shares students between the open gates.')
    :entry && time-entry.time<6
      ?entry.needed+' needed a new route · '+entry.found+' found one'
    :held+' waiting on paths · '+inside+' still inside buildings';
  // The dashboard listens to this, so its chart and queues always match the map.
  document.dispatchEvent(new CustomEvent('evacuai:paint',{detail:{time,runs,mode,gates,inside,arrived,stranded,waiting:held,
    walking:run.students.length-inside-arrived-stranded-held}}));
}
// Students who cannot leave their building.
function badge(door,count){
  if(focus>=0) return;
  const [x,y]=screen(door);
  ctx.font='bold 12px "Segoe UI",sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';
  const text=count+' stranded',half=ctx.measureText(text).width/2+7;
  ctx.fillStyle='#7d1f25';ctx.beginPath();ctx.roundRect(x-half,y-32,2*half,20,6);ctx.fill();
  ctx.strokeStyle='#ff8f86';ctx.lineWidth=1.5;ctx.stroke();
  ctx.fillStyle='#fff';ctx.fillText(text,x,y-22);
}

// Highlight the picked student and their route.
function showRoute(route){
  if(focus>=0 && route.gate!==focus) return;
  const path=route.points.map(screen);
  stroke(ctx,path,'#ffffff',8);
  stroke(ctx,path,colors[route.gate],4);
}
function tag({x,y}){
  const lift=zoom>=FIGURES?48*Math.min(.92,zoom*.86):14;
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
// The student's story, told with the same recording.
function explain(){
  const s=run.students[picked],hz=run.hz,home=campus.buildings[s.building].name;
  // The dashboard also sends the reason behind the AI's first choice.
  const reason=mode==='smart' && runs.why?' '+runs.why[picked]:'';
  const steps=[[0,'Starts in '+home+'. Heading for '+gates[s.legs[0].gate].name+'.'+reason]];
  if(s.start) steps.push([s.start/hz,'Leaves the building.']);
  for(const leg of s.legs.slice(1)){
    const event=run.log.findLast(e=>e.time<=leg.tick/hz+1e-8);
    const old=s.legs[s.legs.indexOf(leg)-1].gate;
    steps.push([leg.tick/hz,event.name+'. '+(old===leg.gate?'New route to '+gates[leg.gate].name+'.'
      :'Changes from '+gates[old].name+' to '+gates[leg.gate].name+'.')]);
  }
  for(const [a,b] of s.stranded){
    steps.push([a/hz,'No safe route is left. Stranded.']);
    if(b!==null) steps.push([b/hz,'A route is open again.']);
  }
  if(s.end!==null) steps.push([s.end/hz,'Gets out at '+gates[s.gate].name+'.']);
  steps.sort((a,b)=>a[0]-b[0]);
  $('journey').replaceChildren(...steps.map(([t,text])=>{
    const li=document.createElement('li'),b=document.createElement('b');
    b.textContent=t.toFixed(1)+' s';li.append(b,text);return li;
  }));
}
$('who').onchange=()=>pick($('who').value===''?-1:Number($('who').value));
$('people').onclick=e=>{
  const box=$('people').getBoundingClientRect();
  const x=e.clientX-box.left,y=e.clientY-box.top;
  let best=-1,near=26;
  for(const p of shown){
    // Students are drawn upwards from their feet, so aim for the middle of the body.
    const d=Math.hypot(p.x-x,p.y-(zoom>=FIGURES?16*zoom:0)-y);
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
  $('state').textContent=playing?'Walking':done?'Finished':time?'Paused':'Ready';
  $('play').textContent=playing?'Pause':done?'Replay':time?'Resume':'Start';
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
  $('total').textContent=run.duration.toFixed(1);
  slider.max=run.duration;
  $('basic').setAttribute('aria-pressed',name==='basic');
  $('smart').setAttribute('aria-pressed',name==='smart');
  $('marks').replaceChildren(...runs.scenario.events.map(e=>{
    const mark=document.createElement('span');
    mark.textContent='▲';
    mark.style.left='calc(8px + (100% - 16px) * '+e.time/run.duration+')';
    return mark;
  }));
  const times=runs.scenario.events.map(e=>e.time+' s').join(', ');
  if(times){
    const words=document.createElement('em');
    words.textContent='Problems at '+times;$('marks').append(words);
  }
  fillNames();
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
function fillNames(){
  $('who').replaceChildren(new Option('Click a student',''),...run.students.map((s,n)=>
    new Option(s.id+(s.state==='stranded'?' (stranded)':s.legs.length>1?' (new route)':''),n)));
  $('who').value=picked<0?'':picked;
}
async function load(next){
  cancelAnimationFrame(frame);playing=false;
  const inputs=[...document.querySelectorAll('button, input, select')];
  inputs.forEach(el=>el.disabled=true);
  $('state').textContent='Planning';
  $('detail').textContent='Python is playing the scenario. 100 students can take about 20 seconds the first time.';
  try{
    runs=await get('/api/play?size='+next+'&scenario='+$('scenario').value);
    size=next;
    $('story').textContent=runs.scenario.description;
    for (const name of ['basic','smart']) {
      const item=runs[name],s=item.summary;
      item.duration=item.ticks/item.hz;
      $(name+'Out').textContent=s.evacuated;
      $(name+'Stuck').textContent=s.stranded;
      $(name+'Last').textContent=s.last_out===null?'—':s.last_out.toFixed(1)+' s';
      $(name+'New').textContent=s.needed_route?s.found_route+' of '+s.needed_route:'—';
    }
    picked=-1;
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
  $('scenario').replaceChildren(...(await get('/api/scenarios')).map(s=>new Option(s.name,s.id)));
  $('scenario').value='3-main-gate-closed';
  $('scenario').onchange=()=>load(size);
  sizeButtons.forEach(b=>b.onclick=()=>load(Number(b.textContent)));
  await load(25);
}catch(e){errorMessage(e);}
