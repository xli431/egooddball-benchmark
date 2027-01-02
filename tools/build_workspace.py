"""Adapt the public Apache-2.0 Space to a single GitHub Pages workspace.

Pass the original Space index.html, downloaded from
https://huggingface.co/spaces/xli431/EgoOddball/raw/30ad0da7ac34cd4ad623ee2eb6b8986ba2bbada8/index.html
Review changes before bumping the pinned checksum.
"""
import hashlib
from pathlib import Path
import re
import sys

raw = Path(sys.argv[1]).read_bytes()
if hashlib.sha256(raw).hexdigest() != 'dbb9f066a5af6335c9aa54c207f1163cca2ca4f4b97251140553b0bccbc80c5f':
    raise ValueError('Unexpected Space revision')
page = raw.decode()

def patch(old, new):
    global page
    if page.count(old) != 1:
        raise ValueError(old)
    page = page.replace(old, new)

patch('<title>EgoOddball · Robot failure monitor audit</title>', '''<!-- Adapted from xli431/EgoOddball Space (Apache-2.0). Added workspace navigation and in-memory delivery review. See tools/build_workspace.py. -->
<title>EgoOddball · Evaluation &amp; Data Quality for Robot Learning</title>
<meta name="description" content="A shared review toolkit for egocentric data providers and buyers. Measure interaction visibility, check delivery requirements and compare robot failure monitors.">
<link rel="canonical" href="https://xli431.github.io/egooddball-benchmark/">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; media-src blob: data:; frame-src 'self'; connect-src 'none'; base-uri 'none'; form-action 'none'">''')
patch('<main><header>', '<link rel="stylesheet" href="workspace.css?v=articles1"><main><header>')
patch('Robot data &amp; monitor audit</small></header>', '''<span>Evaluation &amp; Data Quality for Robot Learning</span></small>
<div class="links"><a href="about.html" target="_blank" rel="noopener">About ↗</a><a href="https://huggingface.co/spaces/xli431/EgoOddball" target="_blank" rel="noopener">Hugging Face ↗</a></div></header>''')
nav = page.split('<nav>',1)[1].split('</nav>',1)[0]
buttons = dict(re.findall(r'(<button data-view="([^"]+)".*?</button>)',nav))
views = {v:k for k,v in buttons.items()}
views['visibility']='<button data-view="visibility"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2 12Q12 -3 22 12Q12 27 2 12Z M9 12a3 3 0 1 0 6 0a3 3 0 1 0 -6 0"/></svg>Visibility</button>'
views['suppliers']='<button data-view="suppliers"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 5h18v14H3zM3 10h18M10 10v9"/></svg>Suppliers</button>'
primary = 'bench csv visual suppliers'.split()
extra = 'robot visibility batch demo review'.split()
assert set(primary+extra)==set(views)
views['bench']=views['bench'].replace('Benchmark','Overview')
views['csv']=views['csv'].replace('Audit your CSV','Monitor audit')
def role(view, icon, name, context, action):
    svg = re.search(r'(<svg .*?</svg>)', views[icon]).group(1)
    return (f'<button class="role" data-jump="{view}">{svg}'
            f'<span><strong>{name}</strong><span>{context}</span></span>'
            f'<b>{action} →</b></button>')

roles = ''.join([
    role('csv', 'robot', 'Robot researchers',
         'Import CSV or LeRobot logs. Compare your monitor with a timer.', 'Monitor audit'),
    role('visual', 'visual', 'Data collection teams',
         'Rate each second of video. See visible and hidden time update as you go.', 'Video QC'),
    role('suppliers', 'suppliers', 'Data buyers',
         'Compare reviewed footage, unresolved time and cost per visible hour.', 'Suppliers'),
])
patch('<nav>'+nav+'</nav>', '<nav aria-label="Workspace">'+''.join(views[k] for k in primary)+
      '<details id="more"><summary>More ▾</summary><div class="menu">'
      '<div class="reading"><a href="articles/what-is-egooddball.html" target="_blank" rel="noopener">What is EgoOddball? ↗</a>'
      '<a href="articles/" target="_blank" rel="noopener">All articles ↗</a></div>'
      '<h3>Start with your role</h3>'+roles+
      '<h3>More tools</h3><div class="toolList">'+''.join(views[k] for k in extra)+
      '<button id="wipe">Reset all</button></div></div></details></nav>')
start=page.index('<div class="intro">',page.index('<article id="bench"'))
end=page.index('<div class="grasp">',start)
intro=page[start:end]
paths=intro[intro.index('<div class="paths">'):intro.index('<div class="hero">')]
paths=paths.replace('Check my recordings →','Check episode mix →').replace('Inspect a sample →','Inspect episode lengths →')
patch(intro,'''<div class="lead"><div><h1>Can your monitor beat a clock?</h1>
<p>Replay ACT on PushT and compare three monitors on the same runs. Inspect recorded UR3 faults separately. <a href="replay/index.html" target="_blank" rel="noopener"><b>Open benchmark results ↗</b></a></p></div>
<button class="primary" id="guided">Try guided audit →</button></div>
<div class="delivery" role="group" aria-label="Egocentric data delivery workflow">
<button data-jump="visual"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="5" width="14" height="14" rx="3"/><path d="m16 10 6-4v12l-6-4M6 12h6m-3-3v6"/></svg><span><b>Data providers</b><small>Review footage</small></span></button>
<span aria-hidden="true">→</span>
<button data-jump="batch"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="4" y="4" width="16" height="18" rx="3"/><rect x="8" y="2" width="8" height="5" rx="2"/><path d="m8 14 3 3 5-6"/></svg><span><b>EgoOddball</b><small>Check delivery rules</small></span></button>
<span aria-hidden="true">→</span>
<button data-jump="suppliers"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 3v18h18M7 16v-4m5 4V6m5 10V9"/></svg><span><b>Data buyers</b><small>Compare costs</small></span></button>
</div>
<div class="hero"><div>''')
patch('Synthetic grasp · Schematic','Synthetic grasp')
patch('White line = replay position. Gold clock = alarm. Switch the recording rule to compare the same grasps.', 'Switch to <strong>Fixed length</strong> to test the same alarm. White = playback. Gold = alarm.')

patch('<div class="line"><h3>From logs to a decision</h3>', '''<div class="quick" aria-label="Start with your data">
<button id="startCSV"><b>Audit CSV →</b><span>Check monitor scores</span></button>
<button id="startRobot"><b>LeRobot →</b><span>Inspect evaluation logs</span></button>
<button id="scanDemo"><b>Try Video QC →</b><span>Scan a 12 s sample</span></button>
<button id="costDemo"><b>Compare suppliers →</b><span>Try two sample prices</span></button>
</div>
<div class="line"><h3>From logs to a decision</h3>''')
patch('<details class="benefits">','<details class="extras"><summary>Explore episode metadata by role</summary>'+paths+'</details><details class="benefits">')
patch('<h2>Audit your own monitor</h2>', '<div class="line"><h2>Audit your monitor</h2><button data-jump="robot">Use LeRobot logs →</button></div>')
i=page.index('<section id="iqStart">')
j=page.index('<section id="vqInputs">',i)
optional=page[i:j]
patch(optional,'')
patch('<div id="vqOut" hidden>',optional+'<div id="vqOut" hidden>')
patch('<div class="intro"><small>Interaction quality · v0.7 · Local only</small>', '<div class="intro"><small>1 · Scan &nbsp; / &nbsp; 2 · Rate &nbsp; / &nbsp; 3 · Check coverage or cost</small>')
patch("by('iqRange').textContent=stamp(x.start)", '''const batch=iqStats(report.clips.flatMap(c=>c.seconds));
  const pending=report.clips.flatMap(c=>c.seconds).reduce((n,z)=>n+((z.activity==='Unrated'||(z.activity==='Operation'&&z.visibility==='Unrated'))?z.end-z.start:0),0);
  by('liveStats').textContent='All clips  ·  '+showTime(batch.visible)+' visible  /  '+showTime(batch.hidden)+' hidden  /  '+showTime(pending)+' left to rate';
  by('iqRange').textContent=stamp(x.start)''')
patch('<div id="tools"></div>', '''<div id="tools"></div>
<iframe class="panel" id="visibility" hidden title="Contact visibility report" src="coverage.html"></iframe>
<iframe class="panel" id="suppliers" hidden title="Compare supplier costs" src="value.html"></iframe>''')
patch('<h3 id="vqHeading" tabindex="-1">Review clips</h3>', '''<h3 id="vqHeading" tabindex="-1">Review clips</h3>
<div class="liveRow"><b id="liveStats" role="status"></b><button id="sendCoverage">View visibility →</button><button class="primary" id="sendBuyer">Price this batch →</button></div>
<small>Rate each second below, then send a snapshot. Resend after editing. Clearing this panel leaves sent copies in place.</small><div id="transferError" role="alert"></div>''')
patch('<script id="kit">','<script src="workspace.js?v=roles1"></script><script id="kit">')
patch('function setupVisual(){','let readQC;\nfunction setupVisual(){')
patch('let job=null,report=null,active=null,until=null;', '''let job=null,report=null,active=null,until=null;
 readQC=()=>report;''')
patch(' const views=[...document.querySelectorAll(\'[data-view]\')];', ''' const views=[...document.querySelectorAll('[data-view]')];
 let lastAudit=null;''')
patch('clearReport();for(let b of views)', '''if(['csv','robot','review'].includes(v)&&v!==lastAudit){clearReport();lastAudit=v}
  document.getElementById('more').open=false;
  if(by(v)?.resizePanel)requestAnimationFrame(by(v).resizePanel);
  for(let b of views)''')
patch("if(!input.closest('#batch'))input.onchange=clearReport", "if(input.closest('#csv,#robot,#review'))input.onchange=clearReport")
patch('for(let b of views)b.onclick=()=>select(b.dataset.view);', '''for(let b of views)b.onclick=()=>{
   select(b.dataset.view);
   if(b.closest('details'))by('more').querySelector('summary').focus({preventScroll:true});
   window.scrollTo(0,0);
  };''')
patch('setupBrief();setupBatch();setupVisual();','''setupBrief();setupBatch();setupVisual();
 workspace(select,()=>readQC());''')
Path(__file__).resolve().parents[1].joinpath('docs/index.html').write_text("\n".join(line.rstrip() for line in page.splitlines())+"\n")
