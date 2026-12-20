"""Phone changes for Pai Handy's index.html (applied 2026-12-20; kept as the record of what changed).
Every replacement must match exactly once, or nothing is written.
  python -I mobile_patch.py <index.html>"""
import io, sys

p = sys.argv[1]
s = io.open(p, encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in s else '\n'
R = []


def rep(old, new):
    R.append((old.replace('\n', nl), new.replace('\n', nl)))


# ---- CSS: everything for phones sits in one block, wide screens are not touched
rep('@media(prefers-reduced-motion:reduce){*{transition:none!important}}', '''/* ---- phones and small tablets (under 1000 px). Wide screens keep the layout above. ---- */
.p-only{display:none}
@media(max-width:999px){
  .p-only{display:revert}
  button,a.btn,nav button,.sw,select,input[type=range],input[type=checkbox]{touch-action:manipulation;-webkit-tap-highlight-color:transparent}
  input,select,textarea{font-size:16px}                      /* under 16 px an iPhone zooms the page in on every tap */
  .ps input,.ps select{font-size:16px;min-height:44px}
  #watch .ph{flex-wrap:nowrap}#pat{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;margin-left:auto}#watch .ph>#live{margin-left:0;flex:none}
  /* Pause and Resume side by side; Stop alone at the end of the card, where a thumb does not land by accident */
  #prog{display:grid;grid-template-columns:1fr 1fr;column-gap:8px}#prog>*{grid-column:1/-1;min-width:0}
  #pr{display:contents}#pr>button{grid-column:auto;min-height:52px;font-size:16px}
  #pr>.stop{grid-column:1/-1;order:9;margin-top:26px;min-height:44px;font-size:15px;background:none}
  #stopnote{order:8;margin:22px 0 -20px;padding-top:14px;border-top:1px solid var(--line)}
  .seg button{font-size:15px}
  /* switches: the visible pill stays small, the place to tap is 52 x 48 */
  .set{min-height:56px}.set>.sw,.ps>.sw{overflow:visible}.sw::before{content:"";position:absolute;inset:-9px -8px}
  .set>select{max-width:46vw}
  .spool button{min-height:44px;font-size:15px}
  /* Prepare: a shorter plate, the settings right under it, search and tabs stay in reach while the list scrolls */
  .studio>.side{overflow:visible}.side>.ph:first-child{border-radius:8px 8px 0 0}.side>:last-child{border-radius:0 0 8px 8px}   /* sticky needs it */
  #vwrap{height:34vh;min-height:220px}#vimg{height:46vh}
  #view{touch-action:pan-y}
  #vz{position:absolute;right:8px;top:8px;display:grid;gap:6px}#vz button{width:44px;min-height:44px;padding:0;font-size:20px;background:#3a3f42;color:#fff;border-color:#555b5e}
  #pbar{position:sticky;top:calc(52px + env(safe-area-inset-top));z-index:1;background:var(--card);margin:0 -14px;padding:8px 14px 2px;border-bottom:1px solid var(--line)}
  #ptabs{margin:8px 0 6px}#ptabs button{font-size:13px;min-height:44px}
  .ps{grid-template-columns:minmax(0,1fr) 124px 40px;min-height:56px;font-size:15px}.ps .rs{width:40px;min-height:44px}
  #pset h3{margin:0;font-size:14px}#pset h3 button{display:flex;justify-content:space-between;align-items:center;text-align:left;border:0;border-top:1px solid var(--line);border-radius:0;background:none;min-height:52px;padding:6px 0;font:inherit;color:var(--ink);text-transform:none;letter-spacing:0}
  #pset h3:first-child button{border-top:0}#pset h3 small{color:var(--dim);font-weight:400}
  #pact{position:sticky;bottom:calc(56px + env(safe-area-inset-bottom));z-index:1;background:var(--card);border-top:1px solid var(--line);padding:10px 14px}#pact button{box-shadow:0 2px 10px #0006}
  #lbar{grid-template-columns:48px 1fr 48px;gap:8px}#lbar button{padding:0;font-size:18px}#llab{grid-column:1/-1;text-align:center}
  #lnum{min-height:44px}
  dialog{max-height:calc(100dvh - 24px);overflow:auto}
}
/* a phone held sideways: little height, so the bars get thin and the camera sits beside the status */
@media(max-width:999px) and (orientation:landscape) and (max-height:540px){
  header{position:static;min-height:44px;padding-top:calc(4px + env(safe-area-inset-top));padding-bottom:4px}
  main{padding:10px max(12px,env(safe-area-inset-right)) calc(60px + env(safe-area-inset-bottom)) max(12px,env(safe-area-inset-left))}
  nav button{min-height:44px}
  #watch{grid-template-columns:minmax(0,1fr) minmax(0,1fr);align-items:start}
  #job,#prog>.top,#prog>progress{order:-3}#pr>button:not(.stop){order:-2;margin-top:10px;min-height:46px}#pct{font-size:40px}#job{margin-bottom:6px}
  #vwrap,#vimg{height:calc(100dvh - 150px);min-height:180px}
  #pbar{top:0}#pact{bottom:calc(50px + env(safe-area-inset-bottom))}
  #toast{bottom:calc(54px + env(safe-area-inset-bottom))}
}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}''')

# ---- status card: ids for the phone layout, and a line that says what Stop does
rep('''      <div class="pb">
      <p id="job"></p>''', '''      <div class="pb" id="prog">
      <p id="job"></p>''')
rep('''      <div class="row">
        <button data-act="pause" data-ask="Pause this print?">Pause</button>''', '''      <div class="row" id="pr">
        <button data-act="pause" data-ask="Pause this print?">Pause</button>''')
rep('''      <div id="objs"></div>
      </div></section>''', '''      <div id="objs"></div>
      <p class="dim p-only" id="stopnote">Stopping ends the print for good. It cannot be resumed.</p>
      </div></section>''')

# ---- Prepare: search, zoom buttons, a Slice button that stays in reach
rep('''        <div class="seg" id="ptabs" role="group" aria-label="Process settings group"></div>''',
    '''        <div id="pbar"><input class="p-only" id="pq" type="search" placeholder="Search the settings" aria-label="Search the settings" autocomplete="off" enterkeyhint="search">
        <div class="seg" id="ptabs" role="group" aria-label="Process settings group"></div></div>''')
rep('''      <div id="vwrap"><canvas id="view"></canvas><div id="vmsg">''',
    '''      <div id="vwrap"><canvas id="view"></canvas><div id="vz" class="p-only"><button id="vzi" aria-label="Zoom in">+</button><button id="vzo" aria-label="Zoom out">−</button></div><div id="vmsg">''')
rep('''      <div class="ph"><span>Files</span></div><div class="pb" id="jobs"><span class="dim">Nothing yet</span></div>
    </section>''', '''      <div class="ph"><span>Files</span></div><div class="pb" id="jobs"><span class="dim">Nothing yet</span></div>
      <div class="pb p-only" id="pact" hidden><button class="main" id="pslice2"></button></div>
    </section>''')
rep('''<div id="lbar" hidden><input type="range" id="lnum" min="0" max="0" value="0" aria-label="Layer"><span class="num" id="llab"></span></div>''',
    '''<div id="lbar" hidden><button class="p-only" id="ldn" aria-label="One layer down">◀</button><input type="range" id="lnum" min="0" max="0" value="0" aria-label="Layer"><button class="p-only" id="lup" aria-label="One layer up">▶</button><span class="num" id="llab"></span></div>''')

# ---- JS
# a phone opens on the printer's status; the camera picture is fetched only where it is shown; slower status on other tabs
rep('''  if(!live&&s.online&&Date.now()-snapTry>=60000){snapTry=Date.now();snap()}''',
    '''  if(!live&&s.online&&(wide.matches||cur=='watch')&&Date.now()-snapTry>=60000){snapTry=Date.now();snap()}''')
rep('''  if(!document.hidden)timer=setTimeout(tick,3000);''',
    '''  if(!document.hidden)timer=setTimeout(tick,wide.matches||DEV.includes(cur)?3000:9000);''')
rep('''  if(n=='prepare'){loadJobs();if(!proc)loadProc();requestAnimationFrame(drawView)}if(n=='preview')pollJob()}''',
    '''  if(n=='prepare'){loadJobs();if(!proc)loadProc();requestAnimationFrame(drawView)}if(n=='preview')pollJob();if(n=='watch'&&!wide.matches&&last)tick()}''')
rep('''let t0='watch';try{t0=localStorage.tab||t0}catch(e){}tab(''',
    '''let t0='watch';try{t0=localStorage.tab||t0}catch(e){}if(!wide.matches)t0='watch';tab(''')

# Process list: on a phone the groups fold, and a search finds a setting on any page
rep('''let proc=null,mods={},pg='Quality';''', '''let proc=null,mods={},pg='Quality',pq='',shut={};''')
rep('''  box.replaceChildren(...page.groups.flatMap(g=>[...(g.name?[el('h3',{textContent:g.name})]:[]),...g.items.map(line)]))}''',
    '''  const phone=!wide.matches,q=phone?pq.trim().toLowerCase():'';$('ptabs').hidden=!proc||!!q;
  if(q){const hit=proc.pages.flatMap(p=>p.groups.flatMap(g=>g.items.filter(i=>(i.label+' '+g.name+' '+i.key.replace(/_/g,' ')).toLowerCase().includes(q)).map(i=>[p.name+' · '+g.name,i])));
    let was='';return box.replaceChildren(...(hit.length?hit.flatMap(([h,i])=>[...(h!=was?[el('h3',{textContent:was=h,style:'padding:12px 0 2px'})]:[]),line(i)]):[el('p',{className:'dim',textContent:'No setting with that name.',style:'margin:14px 0'})]))}
  box.replaceChildren(...page.groups.flatMap((g,gi)=>{const k=page.name+'/'+g.name,off=phone&&g.name&&(k in shut?shut[k]:gi>0),c=g.items.filter(i=>i.key in mods).length;
    const head=!g.name?[]:phone?[el('h3',{},(b=>{b.setAttribute('aria-expanded',!off);return b})(el('button',{onclick:()=>{shut[k]=!off;drawProc()}},el('span',{textContent:g.name+(c?' •':'')}),el('small',{textContent:g.items.length+(off?' ▸':' ▾')}))))]:[el('h3',{textContent:g.name})];
    return [...head,...(off?[]:g.items.map(line))]}))}
$('pq').oninput=e=>{pq=e.target.value;drawProc()};wide.addEventListener('change',()=>{if(proc)drawProc()});''')

# 3D plate with fingers: one finger sideways turns it, up and down scrolls the page, two fingers zoom and tilt
rep('''  c.addEventListener('pointerdown',e=>{d=[e.clientX,e.clientY];c.setPointerCapture(e.pointerId)});
  c.addEventListener('pointermove',e=>{if(!d)return;V.yaw-=(e.clientX-d[0])*.008;V.pitch=Math.max(.05,Math.min(1.5,V.pitch+(e.clientY-d[1])*.008));d=[e.clientX,e.clientY];drawView()});
  c.addEventListener('pointerup',()=>d=null);c.addEventListener('pointercancel',()=>d=null);''',
    '''  const P=new Map();let two=null;const span=()=>{const [a,b]=[...P.values()];return [Math.hypot(a[0]-b[0],a[1]-b[1]),(a[1]+b[1])/2]};
  const zoom=f=>{V.dist=Math.max(120,Math.min(2500,V.dist*f));drawView()};
  c.addEventListener('pointerdown',e=>{P.set(e.pointerId,[e.clientX,e.clientY]);d=[e.clientX,e.clientY];two=P.size==2?span():null;try{c.setPointerCapture(e.pointerId)}catch(x){}});
  c.addEventListener('pointermove',e=>{if(!P.has(e.pointerId))return;P.set(e.pointerId,[e.clientX,e.clientY]);
    if(P.size==2&&two){const n=span();V.dist=Math.max(120,Math.min(2500,V.dist*two[0]/Math.max(n[0],1)));V.pitch=Math.max(.05,Math.min(1.5,V.pitch+(n[1]-two[1])*.008));two=n;return drawView()}
    if(!d||P.size!=1)return;V.yaw-=(e.clientX-d[0])*.008;if(e.pointerType!='touch')V.pitch=Math.max(.05,Math.min(1.5,V.pitch+(e.clientY-d[1])*.008));d=[e.clientX,e.clientY];drawView()});
  const up=e=>{P.delete(e.pointerId);d=null;two=null};c.addEventListener('pointerup',up);c.addEventListener('pointercancel',up);
  $('vzi').onclick=()=>zoom(.8);$('vzo').onclick=()=>zoom(1.25);''')

# the second Slice button follows the first; layer steps
rep('''  pf=f;$('pname').textContent=f.name;$('pslice').disabled=false;$('pslice').textContent=sliced?'Open sliced file':'Slice plate';''',
    '''  pf=f;$('pname').textContent=f.name;$('pslice').disabled=false;$('pslice').textContent=$('pslice2').textContent=sliced?'Open sliced file':'Slice plate';$('pact').hidden=false;''')
rep('''  b.disabled=false;b.textContent=was};''', '''  b.disabled=false;b.textContent=was};
$('pslice2').onclick=()=>$('pslice').click();''')
rep('''$('lnum').oninput=()=>{clearTimeout(lt);lt=setTimeout(drawLayer,30)};''',
    '''$('lnum').oninput=()=>{clearTimeout(lt);lt=setTimeout(drawLayer,30)};
const lstep=n=>{const r=$('lnum');r.value=Math.max(0,Math.min(+r.max,+r.value+n));drawLayer()};$('ldn').onclick=()=>lstep(-1);$('lup').onclick=()=>lstep(1);''')

for old, new in R:
    n = s.count(old)
    if n != 1:
        sys.exit('NOT APPLIED: %d matches for: %s' % (n, old[:70].replace(nl, ' ')))
for old, new in R:
    s = s.replace(old, new)
io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('applied', len(R), 'changes;', len(s), 'chars')
