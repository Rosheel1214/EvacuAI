// The live chart and gate queues. The map, clock and controls are in emergency.js,
// which sends an 'evacuai:paint' message each time it draws a moment of the simulation.
const $=id=>document.getElementById(id);
const svg=$('chart').querySelector('svg'),names=['basic','smart'];
const pad={left:28,right:9,top:8,bottom:18};
let runs,times,end,size,w,h,now=0,moving,aim,past;

const x=t=>pad.left+(w-pad.left-pad.right)*t/end;
const y=n=>h-pad.bottom-(h-pad.top-pad.bottom)*n/size;
// How many students are out at time t? The list of exit times is sorted.
const out=(name,t)=>times[name].filter(v=>v<=t+1e-8).length;

function add(kind,attributes,parent=svg){
  const el=document.createElementNS('http://www.w3.org/2000/svg',kind);
  for(const [key,value] of Object.entries(attributes)) el.setAttribute(key,value);
  parent.append(el);
  return el;
}
// A step goes up at the moment each student gets out.
function steps(name,until){
  let path='M'+x(0)+' '+y(0),count=0;
  for(const t of times[name]){
    if(t>until+1e-8) break;
    path+='H'+x(t)+'V'+y(++count);
  }
  return path+'H'+x(Math.min(until,end));
}
function draw(){
  if(!runs) return;
  w=svg.clientWidth;h=svg.clientHeight;
  if(w<80 || h<60) return;
  svg.replaceChildren();
  svg.setAttribute('viewBox','0 0 '+w+' '+h);
  for(const n of [0,size/2,size]){
    add('line',{class:'grid',x1:pad.left,x2:w-pad.right,y1:y(n),y2:y(n)});
    add('text',{x:pad.left-6,y:y(n)+4,'text-anchor':'end'}).textContent=Math.round(n);
  }
  const gap=end>45?20:10;
  for(let t=0;t<=end-(t?4:0);t+=gap)
    add('text',{x:x(t),y:h-4,'text-anchor':t?'middle':'start'}).textContent=t+' s';
  for(const e of runs.scenario.events)
    add('line',{class:'problem',x1:x(e.time),x2:x(e.time),y1:pad.top,y2:h-pad.bottom});
  for(const name of names) add('path',{class:'ahead '+name,d:steps(name,end)});
  past={};moving={};
  for(const name of names) past[name]=add('path',{class:name});
  aim=add('line',{class:'aim',y1:pad.top,y2:h-pad.bottom,visibility:'hidden'});
  moving.line=add('line',{class:'now',y1:pad.top,y2:h-pad.bottom});
  for(const name of names) moving[name]=add('circle',{class:name,r:4});
  update();
}
function update(){
  if(!moving) return;
  moving.line.setAttribute('x1',x(now));moving.line.setAttribute('x2',x(now));
  for(const name of names){
    const count=out(name,now);
    past[name].setAttribute('d',steps(name,now));
    moving[name].setAttribute('cx',x(now));moving[name].setAttribute('cy',y(count));
    $(name+'Now').textContent=count;
  }
  $('moment').textContent='at '+now.toFixed(1)+' s';
}
document.addEventListener('evacuai:paint',({detail:d})=>{
  now=d.time;
  if(d.runs!==runs){
    runs=d.runs;
    size=runs.basic.students.length;
    end=Math.max(runs.basic.duration,runs.smart.duration);
    times=Object.fromEntries(names.map(name=>[name,
      runs[name].students.filter(s=>s.end!==null).map(s=>s.end/runs[name].hz).sort((a,b)=>a-b)]));
    draw();
  } else update();
  $('walking').textContent=d.walking;
  $('waiting').textContent=d.waiting;
  for(const g of d.gates){
    if(!g.queue){
      g.queue=document.createElement('span');
      g.queue.className='queue';
      g.count.before(g.queue);
    }
    g.queue.textContent=g.waiting+' waiting';
    g.queue.classList.toggle('busy',g.waiting>0);
  }
});

// Point at the chart to read both methods. Click to move the simulation there.
function pointed(e){
  const box=svg.getBoundingClientRect();
  const t=(e.clientX-box.left-pad.left)/(w-pad.left-pad.right)*end;
  return Math.round(Math.min(end,Math.max(0,t))*5)/5;
}
svg.onpointermove=e=>{
  if(!aim) return;
  const t=pointed(e),tip=$('tip');
  aim.setAttribute('x1',x(t));aim.setAttribute('x2',x(t));aim.setAttribute('visibility','visible');
  tip.replaceChildren(...[['',t.toFixed(1)+' s'],['basic','Nearest'],['smart','AI plan']].map(([name,words])=>{
    const row=document.createElement('div');
    if(!name){row.textContent=words;return row;}
    const b=document.createElement('b');
    b.textContent=out(name,t)+' ';
    row.style.setProperty('--key','var(--'+name+')');
    row.append(b,words);
    return row;
  }));
  tip.hidden=false;
  const side=x(t)>w/2;
  tip.style.left=side?'auto':x(t)+10+'px';
  tip.style.right=side?w-x(t)+10+'px':'auto';
};
svg.onpointerleave=()=>{$('tip').hidden=true;aim?.setAttribute('visibility','hidden');};
svg.onclick=e=>{
  const clock=$('clock');
  if(clock.disabled) return;
  clock.value=pointed(e);
  clock.dispatchEvent(new Event('input'));
};
new ResizeObserver(draw).observe($('chart'));
