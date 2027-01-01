"""Adapt the public Apache-2.0 Space to a single GitHub Pages workspace.

Pass the original Space index.html, downloaded from
https://huggingface.co/spaces/xli431/EgoOddball/raw/7767e34c5edc0a379fc8a7d6e3e89a008758394d/index.html
Review changes before bumping the pinned checksum.
"""
import hashlib
from pathlib import Path
import re
import sys

raw = Path(sys.argv[1]).read_bytes()
if hashlib.sha256(raw).hexdigest() != 'efbf095b3efcca1071c99b459bd539492d2f77d337fa3663af05b90d2237d265':
    raise ValueError('Unexpected Space revision')
page = raw.decode()

def patch(old, new):
    global page
    if page.count(old) != 1:
        raise ValueError(old)
    page = page.replace(old, new)

patch('<title>EgoOddball · Robot failure monitor audit</title>', '''<!-- Adapted from xli431/EgoOddball Space (Apache-2.0). Added workspace navigation and in-memory delivery review. See tools/build_workspace.py. -->
<title>EgoOddball · Audit workspace</title>
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; media-src blob: data:; frame-src 'self'; connect-src 'none'; base-uri 'none'; form-action 'none'">''')
patch('<main><header>', '<link rel="stylesheet" href="workspace.css"><main><header>')
patch('Robot data &amp; monitor audit</small></header>', '''Audit workspace</small><a href="./" target="_blank" rel="noopener">Home ↗</a></header>
<div id="route"><span>Video QC → Visibility → Suppliers · Local snapshots stay in this tab. Export before leaving.</span><button id="wipe">Reset all</button></div>''')
nav = page.split('<nav>',1)[1].split('</nav>',1)[0]
buttons = dict(re.findall(r'(<button data-view="([^"]+)".*?</button>)',nav))
views = {v:k for k,v in buttons.items()}
views['visibility']='<button data-view="visibility"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2 12Q12 -3 22 12Q12 27 2 12Z M9 12a3 3 0 1 0 6 0a3 3 0 1 0 -6 0"/></svg>Visibility</button>'
views['suppliers']='<button data-view="suppliers"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 5h18v14H3zM3 10h18M10 10v9"/></svg>Suppliers</button>'
order = 'visual visibility suppliers batch bench csv robot demo review'.split()
assert set(order)==set(views)
patch(nav,''.join(views[k] for k in order))
patch('<div id="tools"></div>', '''<div id="tools"></div>
<iframe class="panel" id="visibility" hidden title="Contact visibility report" src="coverage.html"></iframe>
<iframe class="panel" id="suppliers" hidden title="Compare supplier costs" src="value.html"></iframe>''')
patch('<h3 id="vqHeading" tabindex="-1">Review clips</h3>', '''<h3 id="vqHeading" tabindex="-1">Review clips</h3>
<div class="actions"><button class="primary" id="sendCoverage">View visibility →</button><button id="sendBuyer">Send to suppliers →</button></div>
<small>Rate each second below, then send a snapshot. Resend after editing. Clearing this panel leaves sent copies in place.</small><div id="transferError" role="alert"></div>''')
patch('<script id="kit">','<script src="workspace.js"></script><script id="kit">')
patch('function setupVisual(){','let readQC;\nfunction setupVisual(){')
patch('let job=null,report=null,active=null,until=null;', '''let job=null,report=null,active=null,until=null;
 readQC=()=>report;''')
patch(' const views=[...document.querySelectorAll(\'[data-view]\')];', ''' const views=[...document.querySelectorAll('[data-view]')];
 let lastAudit=null;''')
patch('clearReport();for(let b of views)', '''if(['csv','robot','review'].includes(v)&&v!==lastAudit){clearReport();lastAudit=v}
  if(by(v)?.resizePanel)requestAnimationFrame(by(v).resizePanel);
  for(let b of views)''')
patch("if(!input.closest('#batch'))input.onchange=clearReport", "if(input.closest('#csv,#robot,#review'))input.onchange=clearReport")
patch('setupBrief();setupBatch();setupVisual();','''setupBrief();setupBatch();setupVisual();
 workspace(select,()=>readQC());''')
Path(__file__).resolve().parents[1].joinpath('docs/workspace.html').write_text("\n".join(line.rstrip() for line in page.splitlines())+"\n")
