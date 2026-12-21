import { Application, Graphics, Container } from 'pixi.js';

const get = id => document.getElementById(id);
const count = get('count'), button = get('run'), status = get('status');
const app = new Application();
const people = new Container();
let students = [], elapsed = 0, frames = 0, started = 0, previous = 0, running = false;

// Convert map coordinates and height to the screen's isometric view.
function project(x, y, z = 0) {
  return [460 + 36 * (x - y), 275 + 18 * (x + y) - z];
}

function drawCampus() {
  let g = new Graphics();
  const face = (vertices, color) => g.poly(vertices.flatMap(v => project(...v))).fill(color);
  const floor = (x, y, w, d, z, color) =>
    face([[x,y,z],[x+w,y,z],[x+w,y+d,z],[x,y+d,z]],color);
  function block(x, y, w, d, height, roof, left, right, z = 0) {
    const top = z + height;
    face([[x,y+d,z],[x+w,y+d,z],[x+w,y+d,top],[x,y+d,top]],left);
    face([[x+w,y,z],[x+w,y+d,z],[x+w,y+d,top],[x+w,y,top]],right);
    floor(x,y,w,d,top,roof);
  }
  block(-6,-6,12,12,20,0x28685e,0x174746,0x113b41,-20);
  for (const i of [-4,0,4]) {
    floor(-5.6,i-.43,11.2,.86,0,0x536d7a);
    floor(i-.43,-5.6,.86,11.2,0,0x536d7a);
    for(let j=-5.2;j<5.4;j+=.55) {
      floor(j,i-.025,.24,.05,0,0x95aeb1);
      floor(i-.025,j,.05,.24,0,0x95aeb1);
    }
  }
  for(const [x,y] of [[5.6,0],[0,5.6]]) {
    floor(x-.44,y-.44,.88,.88,0,0x6cf5bf);
    for(const sign of [-1,1]){
      block(x-.055+(x?0:sign*.46), y-.055+(y?0:sign*.46),
        .11,.11,24,0xafffdf,0x33ca97,0x269577);
    }
    block(x-(x ? .07 : .52), y-(y ? .07 : .52), x ? .14 : 1.04, y ? .14 : 1.04,
      5,0xacffe0,0x5eeeb1,0x5eeeb1,24);
  }
  // Buildings cover any student passing behind the roof in the isometric view.
  app.stage.addChild(g, people);
  g = new Graphics();
  for (const [cx,cy,levels] of [[-2,-2,3],[-2,2,2],[2,-2,2],[2,2,1]]) {
    const x=cx-1.09, y=cy-.89, h=levels*20+9;
    floor(x+.18,y+.2,2.36,1.96,0,0x1c544f);
    block(x,y,2.18,1.78,h,0xe8f3f5,0xb7d5df,0x83a3bd);
    floor(x+.12,y+.12,1.94,1.54,h,0xc0d3dc);
    block(x+.28,y+.27,.55,.38,6,0xf0f6f8,0x98adbc,0x839bae,h);
    for(let n=0;n<levels;n++){
      for(let i=0;i<5;i++){
        const a=x+.14+.4*i, z=n*20+8;
        face([[a,y+1.78,z],[a+.26,y+1.78,z],[a+.26,y+1.78,z+10],[a,y+1.78,z+10]],0x35607b);
      }
      for(let i=0;i<4;i++) {
        const a=y+.15+.4*i, z=n*20+8;
        face([[x+2.18,a,z],[x+2.18,a+.24,z],[x+2.18,a+.24,z+10],[x+2.18,a,z+10]],0x274b66);
      }
    }
  }
  function tree(x,y) {
    const [a,b] = project(x,y);
    g.ellipse(a+3,b,10,4).fill(0x204d47);
    g.rect(a-1.8,b-14,3.6,14).fill(0x654a3d);
    g.circle(a,b-17,9).fill(0x238267);
    g.circle(a-2,b-20,7).fill(0x60bc86);
  }
  for(const i of [-3.1,-1.9,-.8,.8,1.9,3.1]) {
    tree(-5,i); tree(i,-5); tree(5,i); tree(i,5);
  }
  app.stage.addChild(g);
}

// Walk a given distance along a polyline. The server supplies the route.
function move(s, distance) {
  for (let i=1; i<s.path.length; i++) {
    const [x,y]=s.path[i-1], [u,v]=s.path[i];
    const length=Math.hypot(u-x,v-y);
    if (distance < length) {
      const fraction = distance/length;
      const a=x+(u-x)*fraction+s.lane, b=y+(v-y)*fraction+s.lane;
      s.dot.position.set(...project(a,b,3));
      return false;
    }
    distance-=length;
  }
  s.dot.visible=false;
  return true;
}

function reset() {
  for (const s of students) {
    s.dot.visible=true;
    move(s,s.initial);
  }
  get('arrived').textContent='0 / '+students.length;
  get('fps').textContent='—';
  elapsed=0;
  app.render();
}

async function connect() {
  count.disabled=true;
  button.disabled=true;
  status.textContent='Connecting…';
  status.classList.remove('on');
  try {
    const response = await fetch('/api/preview?count='+count.value, {cache:'no-store'});
    if (!response.ok) throw Error('Server error '+response.status);
    const data=await response.json();
    people.removeChildren().forEach(dot=>dot.destroy());
    students=data.students.map(s=>{
      const path=data.paths[s.path];
      let length=0;
      for (let i=1;i<path.length;i++) {
        length+=Math.hypot(path[i][0]-path[i-1][0],path[i][1]-path[i-1][1]);
      }
      const dot = new Graphics().circle(0,0,5).fill(0x402823).circle(0,0,3.6).fill(0xffb363);
      people.addChild(dot);
      return { ...s, path, dot, initial:s.offset*length };
    });
    reset();
    get('campus').textContent=data.name;
    status.textContent='Backend connected';
    status.classList.add('on');
    get('note').textContent='Python sent '+students.length+' students. Ready to start.';
    button.textContent='Start test';
    button.disabled=false;
  } catch(error) {
    status.textContent='Connection failed';
    get('note').textContent='Check the Python terminal, then refresh. '+error.message;
  } finally { count.disabled=false; }
}

function tick(now) {
  if (!running) return;
  if (previous) {
    elapsed+=(now-previous)/1000;
    frames++;
  } else { started=now; }
  previous=now;
  let arrived=0;
  for(const s of students) if(move(s,s.initial+s.speed*elapsed)) arrived++;
  get('arrived').textContent=arrived+' / '+students.length;
  app.render();
  if (now-started>300) get('fps').textContent=Math.round(1000*frames/(now-started));
  if(arrived<students.length) requestAnimationFrame(tick);
  else{
    running=false;
    count.disabled=button.disabled=false;
    button.textContent='Replay test';
    get('note').textContent='Test complete. FPS is the average for this run.';
  }
}

button.onclick=()=>{
  if (running) return;
  reset();
  running=true;
  frames=previous=0;
  button.textContent='Running…';
  button.disabled=count.disabled=true;
  get('note').textContent='Keep this tab in view while the test runs.';
  requestAnimationFrame(tick);
};
count.onchange=connect;

async function main() {
  await app.init({width:920,height:550,antialias:true,backgroundAlpha:0,
    resolution: Math.min(1.5,window.devicePixelRatio||1),autoDensity:false,autoStart:false});
  get('stage').appendChild(app.canvas);
  drawCampus();
  await connect();
}
main().catch(error=>{
  status.textContent='Graphics unavailable';
  get('note').textContent='Try Edge or Chrome with graphics acceleration enabled. '+error.message;
});
