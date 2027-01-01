'use strict';
const el=id=>document.getElementById(id);
const time=n=>Number(n.toFixed(3))+' s';
const pct=n=>n===null?'N/A':(n*100).toFixed(1)+'%';
const colors=['#6333c9','#b797f7','#b04454','#758399','#c5782b','#e4ce96','#4b5266','#2b193f'];
let report, reviewInputs, revision=0;
function clear(){
  revision++;
  report=reviewInputs=null;
  el('files').value='';
  el('error').textContent='';
  el('output').hidden=true;
  for(const id of ['list','bars','legend','source','all','rated','total','judged','pending'])el(id).replaceChildren();
}
function display(data,names){
  report=summarize(data);
  if(window!==window.parent)reviewInputs=data;
  const {totals,duration,clips,judged}=report;
  el('source').textContent=(report.example?'Synthetic example · Invented labels':'Imported reviews')+' · '+clips.length+(clips.length===1?' clip':' clips');
  el('all').textContent=pct(report.visibleRecordingShare);
  el('rated').textContent=pct(report.visibleJudgedShare);
  el('total').textContent=time(totals.Visible)+' of '+time(duration);
  el('judged').textContent=judged?time(totals.Visible)+' of '+time(judged):'No judged operations';
  el('pending').textContent=time(totals.Unrated+totals.Unclear);
  Object.entries(totals).forEach(([name,n],i)=>{
    const bar=document.createElement('div'),dot=document.createElement('i'),label=document.createElement('span');
    bar.style.width=n/duration*100+'%';
    bar.style.background=dot.style.background=colors[i];
    label.append(dot,name+' · '+time(n));
    el('bars').append(bar);
    el('legend').append(label);
  });
  clips.forEach(({clip,duration,counts,ranges},i)=>{
    const details=document.createElement('details'), title=document.createElement('summary');
    title.textContent='#'+clip+' · '+String(names[i]||'Clip')+' · '+time(duration)+' · Hidden '+time(counts.Hidden);
    details.append(title);
    details.ontoggle=()=>{
      if(!details.open||details.children.length>1)return;
      for(const r of ranges){
        const row=document.createElement('div');
        row.textContent=time(r.start)+' – '+time(r.end)+'　'+r.tag;
        details.append(row);
      }
    };
    el('list').append(details);
  });
  el('output').hidden=false;
}
el('files').onchange=async e=>{
  const files=Array.from(e.target.files);
  clear();
  const ticket=revision;
  if(!files.length)return;
  try{
    if(files.reduce((n,f)=>n+f.size,0)>20000000)throw Error('Select up to 20 MB total.');
    const data=await Promise.all(files.map(async f=>JSON.parse(await f.text())));
    if(ticket===revision)display(data,data.flatMap(d=>d?.clips?.map(c=>c.name)));
  }catch(err){
    if(ticket===revision)el('error').textContent=err instanceof SyntaxError||err instanceof TypeError?'Invalid report. Choose a visual.json file.':err.message;
  }
};
el('demo').onclick=()=>{
  clear();
  const seconds=['Visible','Visible','Partial','Hidden','Hidden','Non-operation','Unrated','Unclear','Visible','Visible'].map((x,i)=>({
    start:i,end:i+1,activity:i>=5&&i<=7?x:'Operation',visibility:i>=5&&i<=7?'Unrated':x}));
  display([{version:'visual-0.7',source:'Synthetic example',clips:[{duration:10,sha256:'a'.repeat(64),seconds}]}],['Example grasp']);
};
el('reset').onclick=clear;
el('print').onclick=()=>window.print();
el('download').onclick=()=>{
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}));
  a.download='contact-coverage.json';
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),3000);
};

// Retain reports in memory only until this panel is cleared or replaced.
function connectBuyer(transfer){
  const next=document.querySelector('#output a[href="value.html"]');
  next.removeAttribute('href');
  next.setAttribute('role','button');
  next.tabIndex=0;
  next.style.cursor='pointer';
  next.textContent='Use this review for pricing →';
  next.onclick=()=>{
    try{transfer(structuredClone(reviewInputs))}
    catch(e){el('error').textContent=e.message}
  };
  next.onkeydown=e=>{if(['Enter',' '].includes(e.key)){e.preventDefault();next.click()}};
}
function receiveReview(data){
  summarize(data);
  if(report&&!confirm('Replace the visibility snapshot with the latest Video QC review?'))return false;
  clear();
  display(data,data.flatMap(d=>d.clips.map(c=>c.name)));
  return true;
}
