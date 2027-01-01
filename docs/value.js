'use strict';
const coverageSummary = typeof module==='undefined' ? summarize : require('./coverage.js');
function requireValue(ok,message='Invalid or incomplete review data.'){if(!ok)throw Error(message)}
function contactFlags(frames,n){
  requireValue(Array.isArray(frames)&&frames.length===n,'Expected one detector sample per second.');
  const valid=b=>Array.isArray(b)&&b.length===4&&b.every(x=>Number.isFinite(x)&&x>=0&&x<=1)&&b[0]<b[2]&&b[1]<b[3];
  const near=frames.map(({hands,target,t},i)=>{
    requireValue(t===i&&Array.isArray(hands)&&hands.length<=2&&hands.every(valid)&&
      (target===null||valid(target.box)),'Invalid detection boxes or sample times.');
    return !!target&&hands.some(h=>{
      const b=target.box;
      return Math.min(h[2],b[2])>Math.max(h[0],b[0])&&Math.min(h[3],b[3])>Math.max(h[1],b[1]);
    });
  });
  return frames.map((f,i)=>({
    hand:f.hands.length>0,target:!!f.target,interaction:near[i],
    hidden:!!(f.hands.length&&!f.target&&near[i-1]&&near[i+1])
  }));
}
function dualReview(files){
  const m=files.find(x=>x.protocol==='TQ-0.8-dev1');
  const a=files.find(x=>x.reviewer==='A'), b=files.find(x=>x.reviewer==='B');
  requireValue(files.length===3&&new Set([m,a,b]).size===3&&m&&a&&b&&/^[a-f0-9]{64}$/.test(m.id)&&
    m.id===a.id&&m.id===b.id,'Select a matching manifest and complete A and B reports.');
  const size=Object.values(m.clips).reduce((s,n)=>s+n,0);
  requireValue(size===Object.keys(a.labels).length&&size===Object.keys(b.labels).length,'Both reviewers must finish all seconds.');
  const conflicts=[],truth=[];
  const clips=Object.entries(m.clips).map(([sha256,duration],j)=>{
    requireValue(Number.isSafeInteger(duration)&&duration>0&&duration<=size);
    const seconds=Array.from({length:duration},(_,i)=>{
      const k=sha256+'/'+i,x=a.labels[k],y=b.labels[k];
      for(const z of [x,y])requireValue(z&&['hand','target','operation'].every(f=>['Yes','No','Unknown'].includes(z[f]))&&
        (z.operation==='Yes'?['Clear','Hidden','Poor','Out','Unknown'].includes(z.view):z.view==='NA'));
      const diff=['hand','target','operation','view'].filter(f=>x[f]!==y[f]);
      if(diff.length)conflicts.push({clip:j+1,second:i,fields:diff});
      const agree=f=>x[f]===y[f]&&x[f]!=='Unknown'?x[f]==='Yes':null;
      const op=agree('operation'),view=op&&x.view===y.view?x.view:'Unknown';
      truth.push({hand:agree('hand'),target:agree('target'),interaction:op,hidden:view==='Unknown'?null:view==='Hidden'});
      const activity=op===null?'Unclear':op===false?'Non-operation':'Operation';
      const visibility=op?({Clear:'Visible',Hidden:'Hidden',Unknown:'Unclear',Poor:'Not applicable',Out:'Not applicable'})[view]:'Unrated';
      return {start:i,end:i+1,activity,visibility};
    });
    return {sha256,duration,seconds};
  });
  return {reports:[{version:'visual-0.7',source:'Paired labels',clips}],truth,conflicts};
}
function accuracy(flags,truth){
  return Object.fromEntries(['hand','target','interaction','hidden'].map(f=>{
    let tp=0,fp=0,tn=0,fn=0,excluded=0;
    truth.forEach((row,i)=>{
      if(row[f]===null)excluded++;
      else if(flags[i][f])row[f]?tp++:fp++;
      else row[f]?fn++:tn++;
    });
    return [f,{tp,fp,tn,fn,excluded,precision:tp+fp?tp/(tp+fp):null,recall:tp+fn?tp/(tp+fn):null,
      accuracy:tp+fp+tn+fn?(tp+tn)/(tp+fp+tn+fn):null}];
  }));
}
function analyzeDelivery(files,price){
  requireValue(Number.isFinite(price)&&price>=0&&price<=1e12,'Enter the price for these clips only.');
  const preds=files.filter(x=>x.version==='iq-candidates-0.7');
  const reviews=files.filter(x=>x.version!=='iq-candidates-0.7');
  const paired=reviews.some(x=>x.reviewer||x.protocol);
  const {reports,truth,conflicts}=paired?dualReview(reviews):{reports:reviews};
  const summary=coverageSummary(reports),clips=reports.flatMap(r=>r.clips);
  const keys=clips.map(c=>c.sha256.toLowerCase());
  const signals=[], flags=[];
  const detected=preds.flatMap(p=>{
    requireValue(p.sampleHz===1&&Array.isArray(p.clips)&&p.clips.length);
    return p.clips;
  });
  if(preds.length)requireValue(detected.length===clips.length,'Detection batch size mismatch.');
  let sampled=0, skipped=0;
  clips.forEach((c,j)=>{
    const d=detected.find(v=>v.sha256.toLowerCase()===keys[j]);
    if(preds.length)requireValue(d&&Number.isFinite(d.duration)&&Math.abs(d.duration-c.duration)<.1,'Detection fingerprint or duration mismatch.');
    const frames=d?d.frames:c.candidates;
    if(!d&&(!frames||!frames.length))return;
    if(!d&&frames.length!==c.seconds.length){skipped++;return;}
    const result=contactFlags(frames,c.seconds.length);
    result.forEach((r,i)=>{
      flags.push(r);
      if(r.interaction||r.hidden)signals.push({clip:j+1,second:i,reason:r.hidden?'Target gap':'Box overlap'});
    });
    sampled+=result.length;
  });
  const {Visible,Unclear,Unrated,Hidden}=summary.totals;
  const metrics=truth&&sampled?accuracy(flags,truth):null;
  return {keys,entry:{basis:paired?'Paired TQ':'Video QC',example:summary.example,price,
    recordedSeconds:summary.duration,visibleSeconds:Visible,hiddenSeconds:Hidden,
    unresolvedSeconds:Unclear+Unrated,visibleShare:summary.visibleRecordingShare,
    costPerVisibleHour:Visible?price*3600/Visible:null,
    sampled,skipped,signals,metrics,conflicts,intervals:summary.clips}};
}
if(typeof module!=='undefined')module.exports={analyzeDelivery,contactFlags,accuracy};
