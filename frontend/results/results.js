// Shows the saved evaluation. Nothing is calculated again here, only added up.
const $=id=>document.getElementById(id);
const sum=(list,key)=>list.reduce((total,g)=>total+g[key],0);
const one=v=>v.toFixed(1);

function tile(number,words){
  const box=document.createElement('div'),b=document.createElement('b');
  b.textContent=number;box.append(b,words);
  $('tiles').append(box);
}
async function get(name){
  const response=await fetch('/evaluation/'+name);
  if(!response.ok) throw new Error('Unable to load '+name);
  return response;
}
try{
  const data=await (await get('summary.json')).json();
  const groups=data.groups,big=groups.filter(g=>g.size===100),small=groups.filter(g=>g.size===25);
  const runs=sum(big,'crowds'),saved=big.reduce((t,g)=>t+g.saved_average*g.crowds,0)/runs;
  const slower=sum(groups,'slower'),all=sum(groups,'crowds');
  $('answer').textContent='Yes, when the gates are crowded. With 100 students the AI was faster in '
    +sum(big,'faster')+' of '+runs+' tests. With 25 students the time was the same in '+sum(small,'equal')
    +' of '+sum(small,'crowds')+', because there are few queues to avoid. The AI was slower in '
    +slower+' of all '+all+' tests.';
  tile(one(saved)+' s','saved on average with 100 students, compared with Nearest gate');
  tile(sum(big,'faster')+' of '+runs,'tests won by the AI with 100 students');
  const gate=big.find(g=>g.scenario==='3-main-gate-closed').methods;
  tile(one(gate.fixed.stranded)+' → '+one(gate.ai.stranded),'students left behind when the main gate closes, without and with new routes');
  tile(data.runs.toLocaleString('en'),'simulations: '+data.crowds+' random crowds of each size, in 5 scenarios, with 3 methods');

  for(const name of ['time','stranded','waiting','wins']){
    const picture=new DOMParser().parseFromString(await (await get(name+'.svg')).text(),'image/svg+xml');
    $(name).append(document.importNode(picture.documentElement,true));
  }
  let last;
  for(const g of groups){
    const {fixed,nearest,ai}=g.methods,row=document.createElement('tr');
    if(g.size!==last) row.className='first';
    const values=[g.size===last?'':g.size,g.name,one(nearest.last_out),one(ai.last_out),one(g.saved_average),
      one(g.saved_least)+' to '+one(g.saved_most),g.faster,g.equal,g.slower,one(nearest.longest_queue),
      one(ai.longest_queue),one(fixed.stranded),one(nearest.stranded),one(ai.stranded)];
    for(const value of values){
      const cell=document.createElement('td');
      cell.textContent=value;row.append(cell);
    }
    if(g.saved_average<0) [3,4].forEach(i=>row.children[i].classList.add('worse'));
    last=g.size;
    $('all').querySelector('tbody').append(row);
  }
  const t=data.topics;
  $('astar').textContent='A* explored '+t.astar_explored+' points to find '+t.routes+' routes. The same search without its heuristic explored '+t.no_heuristic_explored+'.';
  $('bayes').textContent='Over '+t.bayes_days.toLocaleString('en')+' random days when Gate N might open late, using Bayes’ rule gave '
    +one(t.bayes_average.with_report)+' s on average, against '+one(t.bayes_average.nearest)+' s for Nearest gate. Its worst day was '
    +one(t.bayes_worst.with_report)+' s, because the guard’s report can be wrong.';
  $('left').textContent='In '+data.ai_left_more_behind+' of '+all+' tests the AI left more students behind than Nearest gate, and in '
    +data.ai_left_fewer_behind+' it left fewer. This happened only when Main Block was blocked.';
  $('cost').textContent='The first AI plan for 100 students takes about '+Math.round(data.ai_first_plan_ms[100]/1000)
    +' seconds to work out. Nearest gate needs almost no time.';
}catch(error){
  console.error(error);
  $('answer').textContent='The results could not be loaded. Run python -m backend.evaluate, then refresh this page.';
}
