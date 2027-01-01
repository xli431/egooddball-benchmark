'use strict';
// The bundled Space and both panels share one origin. No cross-origin messaging or persisted state.
function workspace(selectView,readQC){
  const nav=document.querySelector('main>nav');
  const panels=['visibility','suppliers'];
  const find=id=>document.getElementById(id);
  const message=text=>{find('transferError').textContent=text};
  function open(id){
    selectView(id);
    window.scrollTo(0,0);
  }
  function transfer(data){
    const buyer=find('suppliers').contentWindow;
    if(!buyer.stageDelivery)throw Error('Comparison is still loading. Try again.');
    if(buyer.stageDelivery(data)){
      open('suppliers');
      buyer.document.getElementById('alias').focus({preventScroll:true});
      buyer.document.getElementById('setup').scrollIntoView({block:'start'});
    }
  }
  function prepare(panel){
    const frame=find(panel);
    const setup=()=>{
      const win=frame.contentWindow;
      const doc=win.document;
      if(!doc.body||!doc.querySelector('main')||frame._doc===doc)return;
      frame._doc=doc;
      doc.querySelector('header').hidden=true;
      doc.querySelector('header').style.display='none';
      doc.body.style.cssText='min-height:0;margin:0;padding:0 3%;max-width:none';
      for(const a of doc.links)if(a.origin!==location.origin){
        a.target='_blank';a.rel='noopener';
      }
      if(panel==='visibility')win.connectBuyer(transfer);
      const resize=()=>{if(!frame.hidden)frame.style.height=Math.ceil(doc.body.getBoundingClientRect().height+36)+'px'};
      new ResizeObserver(resize).observe(doc.body);
      frame.resizePanel=resize;
      resize();
    };
    frame.addEventListener('load',setup);
    if(frame.contentDocument?.readyState==='complete')setup();
  }
  for(const p of panels)prepare(p);
  find('sendCoverage').onclick=()=>{
    message('');
    try{
      const panel=find('visibility').contentWindow;
      if(!panel.receiveReview)throw Error('Visibility is still loading. Try again.');
      if(panel.receiveReview([structuredClone(readQC())]))open('visibility');
    }catch(e){message(e.message)}
  };
  find('sendBuyer').onclick=()=>{
    message('');
    try{transfer([structuredClone(readQC())])}catch(e){message(e.message)}
  };
  find('wipe').onclick=()=>{
    if(confirm('Discard all unsaved work in every panel and reload?'))location.reload();
  };
  const extra=find('more');
  document.addEventListener('click',e=>{if(!extra.contains(e.target))extra.open=false});
  document.addEventListener('keydown',e=>{
    if(e.key==='Escape'&&extra.open){extra.open=false;extra.querySelector('summary').focus()}
  });
  for(const btn of document.querySelectorAll('[data-jump]'))btn.onclick=()=>{
    const target=btn.dataset.jump;
    open(target);
    const title=find(target).querySelector('h2')||find(target);
    title.tabIndex=-1;
    title.focus({preventScroll:true});
  };
  extra.addEventListener('focusout',event=>{
    if(event.relatedTarget&&!extra.contains(event.relatedTarget))extra.open=false;
  });
  find('scanDemo').onclick=()=>{
    open('visual');
    if(!readQC()&&find('vqCancel').disabled&&!find('vqFiles').files.length)find('vqTry').click();
    else if(readQC())find('vqOut').scrollIntoView();
  };
  find('costDemo').onclick=()=>{
    open('suppliers');
    const doc=find('suppliers').contentDocument;
    if(doc?.getElementById('results')?.hidden&&doc.getElementById('staged').hidden&&
        !doc.getElementById('alias').value&&!doc.getElementById('files').files.length&&!doc.getElementById('price').value)
      doc.getElementById('demo').click();
  };
  const go=()=>{
    const id=location.hash.slice(1);
    if(id==='results'){
      selectView('bench');
      document.querySelector('[data-set="fiper"]').click();
      document.querySelector('.modes').scrollIntoView();
      return;
    }
    if(id==='start'){location.replace('about.html#start');return}
    if(Array.from(nav.querySelectorAll('[data-view]')).some(b=>b.dataset.view===id))open(id);
  };
  window.addEventListener('hashchange',go);
  go();
}
