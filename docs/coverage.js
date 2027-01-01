'use strict';
function summarize(reports) {
  const tags = ['Visible','Partial','Hidden','Unrated','Unclear','Not applicable','Non-operation','Unusable'];
  const blank = () => Object.fromEntries(tags.map(t => [t,0]));
  const totals = blank(), seen = new Set(), clips = [];
  let duration = 0, example = null;
  for (const report of reports) {
    if (report?.version !== 'visual-0.7' || !Array.isArray(report.clips) || !report.clips.length)
      throw Error('Choose a Video QC visual.json export with version visual-0.7.');
    const synthetic = /^Synthetic/i.test(report.source);
    if (example !== null && synthetic !== example) throw Error('Keep synthetic examples separate from local reviews.');
    example = synthetic;
    for (const c of report.clips) {
      if (!/^[a-f0-9]{64}$/i.test(c?.sha256) || !Number.isFinite(c.duration) || c.duration<=0 ||
          !Array.isArray(c.seconds) || c.seconds.length!==Math.ceil(c.duration))
        throw Error('Missing clip fingerprint, duration or review intervals.');
      const key = c.sha256.toLowerCase();
      if (seen.has(key)) throw Error('Repeated clip. Select a single review per video to avoid double counting.');
      seen.add(key);
      const counts = blank(), ranges = [];
      c.seconds.forEach(({start,end,activity,visibility},i)=>{
        if (start!==i || end!==Math.min(i+1,c.duration) ||
            !['Operation','Non-operation','Unusable','Unrated','Unclear'].includes(activity) ||
            !(activity==='Operation'?tags.slice(0,6).includes(visibility):visibility==='Unrated'))
          throw Error('Invalid time grid or review label. Re-export the review.');
        const tag=activity==='Operation'?visibility:activity;
        totals[tag]+=end-start;
        counts[tag]+=end-start;
        const last=ranges[ranges.length-1];
        if(last?.tag===tag) last.end=end;
        else ranges.push({tag,start,end});
      });
      duration+=c.duration;
      clips.push({clip:clips.length+1,duration:c.duration,counts,ranges});
    }
  }
  if (!clips.length) throw Error('No clips selected.');
  const judged=totals.Visible+totals.Partial+totals.Hidden;
  return {schema:'contact-coverage-1',example,unit:'seconds',duration,totals,judged,
    visibleRecordingShare:totals.Visible/duration,visibleJudgedShare:judged?totals.Visible/judged:null,clips};
}
if(typeof module!=='undefined') module.exports=summarize;
