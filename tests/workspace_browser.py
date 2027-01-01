"""Exercise the bundled demo in an isolated headless Chrome profile."""
import http.server
import shutil
import subprocess
import sys
import tempfile
import threading
from urllib.parse import unquote
from pathlib import Path

probe = """
addEventListener('error',e=>document.title='FAIL '+e.message);
window.addEventListener('load',async()=>{
 try{
  const get=id=>document.getElementById(id);
  const check=(x,msg)=>{if(!x)throw Error(msg)};
  const panel=id=>get(id).contentDocument;
  const click=id=>get(id).click();
  const nav=id=>document.querySelector('[data-view="'+id+'"]').click();
  const wait=()=>new Promise(resolve=>setTimeout(resolve,100));
  check(!get('bench').hidden&&get('pair').offsetWidth,'Missing overview');
  const more=get('more'),trigger=more.querySelector('summary');
  const exposed=btn=>{
    const r=btn.getBoundingClientRect();
    return r.width>0&&r.left>=0&&r.right<=innerWidth&&btn.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2));
  };
  for(const route of ['visual','batch','suppliers']){
    const step=document.querySelector('.delivery [data-jump="'+route+'"]');
    check(exposed(step),'Hidden delivery shortcut '+route);
    step.click();await wait();
    check(!get(route).hidden,'Incorrect delivery destination '+route);
    nav('bench');await wait();
  }
  trigger.click();await wait();
  for(const href of ['articles/','articles/what-is-egooddball.html'])
    check(exposed(more.querySelector('a[href="'+href+'"]')),'Hidden article link '+href);
  check(more.open&&exposed(more.querySelector('[data-view="robot"]')),'More tools clipped: '+getComputedStyle(more).overflow);
  for(const route of ['csv','visual','suppliers']){
    const btn=more.querySelector('[data-jump="'+route+'"]');
    check(exposed(btn),'Role hidden '+route);
    btn.click();await wait();
    check(!more.open&&!get(route).hidden,'Role routing '+route);
    trigger.click();await wait();
  }
  trigger.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));
  check(!more.open&&document.activeElement===trigger,'Escape');
  nav('bench');
  click('fixed');check(get('toyMetric').textContent==='0.50','Fixed length');
  click('early');check(get('toyMetric').textContent==='1.00','Early stop');
  click('costDemo');await wait();
  check(panel('suppliers').getElementById('table').textContent.includes('288'),'Sample prices missing');
  panel('suppliers').getElementById('clear').click();
  nav('bench');
  click('scanDemo');check(!get('visual').hidden,'Video QC not selected');
  for(let i=0;i<120&&get('vqOut').hidden;i++)await wait();
  check(!get('vqOut').hidden,get('vqStatus').textContent||'Scan did not finish');
  get('iqActivity').value='Operation';get('iqActivity').onchange();
  get('iqVisibility').value='Visible';get('iqVisibility').onchange();
  check(get('liveStats').textContent.includes('1 s visible'),'Live totals');
  click('sendCoverage');await wait();
  const c=panel('visibility'),b=panel('suppliers');
  check(!get('visibility').hidden,get('transferError').textContent||'Visibility did not open');
  check(c.getElementById('all').textContent==='8.3%',c.getElementById('all').textContent);
  c.querySelector('#output a').click();await wait();
  check(!get('suppliers').hidden&&!b.getElementById('staged').hidden,'Did not stage');
  b.getElementById('alias').value='Example';
  b.getElementById('price').value='1';
  b.getElementById('add').click();await wait();
  check(b.getElementById('table').textContent.includes('3,600'),b.getElementById('error').textContent||'Missing cost');
  nav('visual');check(get('iqVisibility').value==='Visible','Lost review');
  nav('suppliers');check(!b.getElementById('results').hidden,'Lost comparison');
  nav('csv');click('example');await wait();
  nav('visual');nav('csv');check(get('result').textContent.length>0,'Lost monitor report');
  get('more').open=true;nav('batch');check(!get('batch').hidden&&!get('more').open,'Menu');
  location.hash='results';await wait();check(!get('fiper').hidden&&!get('bench').hidden,'Legacy results');
  nav('visual');window.scrollTo(0,0);
  document.title='PASS '+innerWidth+' / '+document.documentElement.scrollWidth;
 }catch(e){document.title='FAIL '+e.message}
 new Image().src='/out/'+encodeURIComponent(document.title);
});
"""
class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_GET(self):
        if self.path.startswith('/out/'):
            self.server.out=unquote(self.path[5:])
            self.send_response(204)
            self.end_headers()
            done.set()
        else:
            super().do_GET()

with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)/'docs'
    shutil.copytree(Path(__file__).resolve().parents[1]/'docs',root)
    page=root/'index.html'
    src=page.read_text()
    page.write_text(src.replace('<script src="workspace.js?v=roles1">','<script>'+probe+'</script><script src="workspace.js?v=roles1">'))
    with http.server.ThreadingHTTPServer(('127.0.0.1',0),lambda *args: Handler(*args,directory=root)) as server:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        done=threading.Event()
        server.out='Timed out'
        with subprocess.Popen([sys.argv[1],'--headless','--disable-background-networking','--no-first-run','--user-data-dir='+tmp+'/profile',f'--window-size={sys.argv[2] if len(sys.argv)>2 else 1200},980',f'http://127.0.0.1:{server.server_port}/'],stderr=subprocess.DEVNULL) as proc:
            done.wait(22)
            proc.terminate()
        server.shutdown()
        print(server.out)
        if not server.out.startswith('PASS'):
            sys.exit(1)
