'use strict';
const get=id=>document.getElementById(id);
const rows=[];
let unit='',epoch=0,staged=null;
function unstage(){
  staged=null;
  get('staged').hidden=true;
}
function stageDelivery(data){
  const check=analyzeDelivery(data,0);
  if(rows.length&&(rows[0].entry.example!==check.entry.example||rows[0].entry.basis!==check.entry.basis)){
    if(!confirm('Different review type or demo mode. Clear previous suppliers to continue?'))return false;
    reset();
  }
  if((staged||get('files').files.length)&&!confirm('Replace the pending review?'))return false;
  epoch++;
  get('files').value='';
  get('error').textContent='';
  staged=data;
  get('staged').hidden=false;
  get('staged').textContent=(check.entry.example?'Synthetic sample':'Review snapshot')+' · '+check.keys.length+' clip(s) · '+number(check.entry.visibleSeconds)+' s visible. Enter an alias and batch price. Choosing a file replaces this snapshot.';
  return true;
}
get('files').onchange=()=>{epoch++;unstage()};
const number=n=>n===null?'N/A':n.toLocaleString('en-US',{maximumFractionDigits:3});
const percent=n=>n===null?'N/A':(100*n).toFixed(1)+'%';
function add(parent,tag,text){
  const node=document.createElement(tag);
  node.textContent=text;
  parent.append(node);
  return node;
}
function grid(parent,headers,values){
  const wrap=add(parent,'div','');
  wrap.className='scroll';
  const table=add(wrap,'table','');
  const title=table.createTHead().insertRow();
  headers.forEach(h=>add(title,'th',h));
  const body=table.createTBody();
  values.forEach(line=>{
    const tr=body.insertRow();
    line.forEach((v,i)=>add(tr,i?'td':'th',v));
  });
}
function render(){
  get('results').hidden=!rows.length;
  get('table').replaceChildren();
  get('details').replaceChildren();
  get('currency').disabled=!!rows.length;
  if(!rows.length)return;
  const data=rows.map(r=>r.entry);
  get('scope').textContent=(data[0].example?'Synthetic • Invented labels and prices':'Imported • '+data[0].basis)+' · '+unit;
  grid(get('table'),['Supplier','Price','Recorded (s)','Visible (s)','Visible share','Hidden (s)','Unresolved (s)','Cost / visible h'],
    data.map(d=>[d.alias,number(d.price),number(d.recordedSeconds),number(d.visibleSeconds),percent(d.visibleShare),
      number(d.hiddenSeconds),number(d.unresolvedSeconds),number(d.costPerVisibleHour)]));
  get('note').textContent=data.some(d=>d.unresolvedSeconds)?
    'Provisional costs. Unresolved reviews may change the comparison. No supplier ranking is assigned.':'Compare only equivalent review scopes. No supplier ranking is assigned.';
  data.forEach((d,index)=>{
    const panel=add(get('details'),'section','');
    panel.className='report';
    add(panel,'b',d.basis+' · '+d.intervals.length+' clip(s)');
    add(panel,'h3',d.alias);
    if(d.conflicts){
      add(panel,'p',d.conflicts.length+' seconds with at least one reviewer disagreement. Only disagreements on operation or view affect visible time. Reviewer independence must be confirmed separately.');
      if(d.conflicts.length){
        const details=add(panel,'details','');
        add(details,'summary','Locate disagreements');
        add(details,'p',d.conflicts.map(c=>'#'+c.clip+' @ '+c.second+' s · '+c.fields.join(', ')).join(' | '));
      }
    }
    if(d.skipped)add(panel,'p',d.skipped+' clip(s) with incomplete detector samples skipped for flags only. Manual time is retained.');
    if(d.sampled){
      const overlaps=d.signals.filter(s=>s.reason==='Box overlap').length;
      add(panel,'p',d.sampled+' samples · '+overlaps+' possible interactions · '+(d.signals.length-overlaps)+' possible occlusions. Review these flags manually.');
      if(d.signals.length){
        const details=add(panel,'details','');
        add(details,'summary','Locate automatic flags');
        add(details,'p',d.signals.map(s=>'#'+s.clip+' @ '+s.second+' s · '+s.reason).join(' | '));
      }
    }else add(panel,'p','No detector samples. Manual estimates only.');
    if(d.metrics){
      add(panel,'h3','Detector checks against paired labels');
      grid(panel,['Signal','TP','FP','TN','FN','Excluded','Precision','Recall','Accuracy'],
        Object.entries(d.metrics).map(([k,v])=>[k,v.tp,v.fp,v.tn,v.fn,v.excluded,percent(v.precision),percent(v.recall),percent(v.accuracy)]));
      add(panel,'small','Hand and target use still-frame presence. Interaction compares overlap with operation during most of the second. Hidden compares target gaps with agreed occlusion during operations. Disagreement and unknown labels are excluded per signal. N/A indicates a zero denominator.');
    }
    const remove=add(panel,'button','Remove delivery');
    remove.onclick=()=>{epoch++;rows.splice(index,1);render()};
  });
}
function reset(){
  epoch++;unstage();rows.length=0;unit='';
  for(const id of ['files','alias','price'])get(id).value='';
  get('error').textContent='';
  render();
}
get('reset').onclick=get('clear').onclick=reset;
get('add').onclick=async()=>{
  const ticket=++epoch;
  get('error').textContent='';
  try{
    const files=Array.from(get('files').files),alias=get('alias').value.trim(),currency=get('currency').value.trim().toUpperCase();
    const price=get('price').valueAsNumber;
    requireValue(alias&&/^[A-Z]{3}$/.test(currency)&&(staged||files.length),'Enter an alias, a three-letter currency and select review files.');
    requireValue(!rows.some(r=>r.entry.alias.toLowerCase()===alias.toLowerCase()),'Use a distinct supplier alias.');
    requireValue(files.reduce((s,f)=>s+f.size,0)<=20000000,'Select at most 20 MB per delivery.');
    const docs=staged||await Promise.all(files.map(async f=>JSON.parse(await f.text())));
    if(ticket!==epoch)return;
    const r=analyzeDelivery(docs,price);
    requireValue(staged||!r.entry.example,'Use the synthetic demo separately. Import local reviews only.');
    requireValue(!rows.length||(rows[0].entry.example===r.entry.example&&rows[0].entry.basis===r.entry.basis&&unit===currency),'Clear the workspace before changing currency, review method or demo mode.');
    const existing=new Set(rows.flatMap(x=>x.keys));
    requireValue(!r.keys.some(k=>existing.has(k)),'A clip already appears in the comparison.');
    r.entry.alias=alias;unit=currency;rows.push(r);unstage();
    get('files').value=get('alias').value=get('price').value='';
    render();get('results').scrollIntoView();
  }catch(e){if(ticket===epoch)get('error').textContent=e.constructor===Error?e.message:'Invalid input. Check the review format.'}
};
get('print').onclick=()=>window.print();
get('save').onclick=()=>{
  const link=document.createElement('a');
  link.href=URL.createObjectURL(new Blob([JSON.stringify({schema:'visible-cost-1',currency:unit,deliveries:rows.map(r=>r.entry)},null,2)],{type:'application/json'}));
  link.download='dataset-value.json';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),3000);
};
get('demo').onclick=()=>{
  if(rows.length&&!confirm('Replace this comparison with invented examples?'))return;
  reset();unit='USD';
  for(const letter of ['a','b']){
    const sha256=letter.repeat(64),id='c'.repeat(64),duration=10;
    const m={protocol:'TQ-0.8-dev1',clips:{[sha256]:duration},id};
    const review=reviewer=>{
      const labels={};
      for(let i=0;i<duration;i++){
        const op=i<8;
        const view=i===3?'Hidden':i<(letter==='a'?7:5)?'Clear':'Out';
        labels[sha256+'/'+i]={hand:'Yes',target:i===3?'No':'Yes',operation:op?'Yes':'No',
          view:!op?'NA':i===1&&reviewer==='B'?'Unknown':view};
      }
      return {reviewer,id,labels};
    };
    const box=[.2,.3,.4,.6];
    const frames=Array.from({length:duration},(_,t)=>({t,hands:[box],target:t===3?null:{box:t<7?box:[.7,.7,.9,.9]}}));
    const r=analyzeDelivery([m,review('A'),review('B'),{version:'iq-candidates-0.7',sampleHz:1,clips:[{sha256,duration,frames}]}],letter==='a'?.4:.3);
    r.entry.alias='Example '+letter.toUpperCase();r.entry.example=true;rows.push(r);
  }
  render();get('results').scrollIntoView();
};
