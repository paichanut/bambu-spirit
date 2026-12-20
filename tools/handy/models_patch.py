"""Models tab for Pai Handy's index.html (applied 2026-12-20; kept as the record of what changed).
Every replacement must match exactly once, or nothing is written.
  python -I models_patch.py <index.html>"""
import io, sys

p = sys.argv[1]
s = io.open(p, encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in s else '\n'
R = []


def rep(old, new):
    R.append((old.replace('\n', nl), new.replace('\n', nl)))


rep('''/* ---- phones and small tablets (under 1000 px). Wide screens keep the layout above. ---- */''',
    '''/* Models: search MakerWorld here, the same words on the other sites one tap away */
#mf{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px}#mf select{grid-column:1}#mf button{width:auto;padding:6px 22px}
#mlist{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px;margin:14px 0}
.mc{display:block;color:inherit;text-decoration:none;border:1px solid var(--line);border-radius:10px;overflow:hidden;background:var(--head)}
.mc:hover{border-color:var(--go)}.mc img{display:block;width:100%;aspect-ratio:4/3;object-fit:cover;background:var(--sunk)}
.mc div{padding:8px 10px 10px}.mc b{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;font-size:14px;line-height:1.3;min-height:36px}
.mc small{display:block;color:var(--dim);font-size:13px;margin-top:4px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#msites{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:8px}
#msites a{display:block;min-height:56px;padding:8px 12px;border:1px solid var(--line);border-radius:8px;color:inherit;text-decoration:none;background:var(--card)}
#msites a:hover{border-color:var(--go)}#msites b{display:block}#msites span{color:var(--dim);font-size:13px}
/* ---- phones and small tablets (under 1000 px). Wide screens keep the layout above. ---- */''')
rep('''  input,select,textarea{font-size:16px}                      /* under 16 px''',
    '''  nav button{font-size:12px}#mlist{grid-template-columns:1fr 1fr}
  input,select,textarea{font-size:16px}                      /* under 16 px''')
rep('''      <button role="tab" data-tab="prepare">Prepare</button>''',
    '''      <button role="tab" data-tab="models">Models</button><button role="tab" data-tab="prepare">Prepare</button>''')
rep('''  <div class="tab" id="prepare" hidden><div class="studio">''',
    '''  <div class="tab" id="models" hidden>
    <section><div class="ph"><span>Models</span><span class="dim" id="mtot"></span></div><div class="pb">
      <form id="mf"><input id="mq" type="search" placeholder="Search MakerWorld" aria-label="Search models" autocomplete="off" enterkeyhint="search" maxlength="80"><button class="main">Search</button>
        <select id="msort" aria-label="Sort by"><option value="">Best match</option><option value="likes">Most liked</option><option value="downloads">Most downloaded</option><option value="new">Newest</option><option value="hot">Popular now</option></select></form>
      <div id="mlist"></div><p class="dim" id="mmsg"></p>
      <div class="row" id="mpage" hidden><button id="mprev">Previous</button><button id="mnext">Next</button></div>
      <h3>The same search on other sites</h3><div id="msites"></div>
      <p class="dim" style="margin:14px 0 0">A result opens on its own site. To print one: download the 3MF or STL there, then Prepare, Add. A MakerWorld print profile opens in Preview as it is.</p>
    </div></section>
  </div>

  <div class="tab" id="prepare" hidden><div class="studio">''')
rep('''  if(n=='prepare'){loadJobs();if(!proc)loadProc();requestAnimationFrame(drawView)}''',
    '''  if(n=='models'&&!mdone)msearch(0);
  if(n=='prepare'){loadJobs();if(!proc)loadProc();requestAnimationFrame(drawView)}''')
rep('''tab(['prepare','preview','watch','control','filament','settings'].includes(t0)?t0:'watch');''',
    '''tab(['models','prepare','preview','watch','control','filament','settings'].includes(t0)?t0:'watch');''')
rep('''/* the Process panel: Bambu Studio's own tabs and setting names;''',
    '''/* Models: MakerWorld answers a search through the PC; the other sites refuse programs, so they get a link with the same words */
const SITES=[['MakerWorld','Bambu Lab, print profiles ready to print',q=>'https://makerworld.com/en/search/models?keyword='+q],
  ['Printables','Parts, tools, things for the house',q=>'https://www.printables.com/search/models?q='+q],
  ['Thingiverse','A very large number of free models',q=>'https://www.thingiverse.com/search?q='+q+'&type=things'],
  ['Thangs','Search by words and by 3D shape',q=>'https://thangs.com/search/'+q+'?scope=all'],
  ['Cults3D','Good-looking models, free and paid',q=>'https://cults3d.com/en/search?q='+q],
  ['MyMiniFactory','Figures and characters',q=>'https://www.myminifactory.com/search#/?query='+q],
  ['Creality Cloud','All kinds of models',q=>'https://www.crealitycloud.com/search?keyword='+q],
  ['CGTrader','Professional 3D models, not all printable',q=>'https://www.cgtrader.com/3d-print-models?keywords='+q],
  ['Yeggi','Search engine over many sites',q=>'https://www.yeggi.com/q/'+q+'/'],
  ['STLFinder','Search engine over many sites',q=>'https://www.stlfinder.com/3dmodels/?search='+q]];
let mdone=false,mpg=0,mbusy=false;const kfmt=n=>n>=1000?(n/1000).toFixed(n>=10000?0:1)+'k':String(n);
function msites(){const q=encodeURIComponent($('mq').value.trim());
  $('msites').replaceChildren(...SITES.map(([n,d,u])=>el('a',{href:q?u(q):new URL(u('x')).origin+'/',target:'_blank',rel:'noopener noreferrer'},el('b',{textContent:n+' ↗'}),el('span',{textContent:d}))))}
async function msearch(pg){if(mbusy)return;mbusy=true;mdone=true;mpg=pg;msites();$('mmsg').textContent='Searching';
  let j;try{const r=await fetch('/api/models?q='+encodeURIComponent($('mq').value.trim())+'&sort='+$('msort').value+'&page='+pg);j=await r.json()}catch(x){j={ok:false,msg:'The PC is not answering.'}}
  mbusy=false;const it=j.items||[];
  $('mlist').replaceChildren(...it.map(m=>el('a',{className:'mc',href:m.url,target:'_blank',rel:'noopener noreferrer'},
    ...(m.cover?[el('img',{src:m.cover+'?x-oss-process=image/resize,w_400/format,webp',alt:'',loading:'lazy',decoding:'async',referrerPolicy:'no-referrer',onerror:e=>{const i=e.target;if(i.src!=m.cover)i.src=m.cover;else i.remove()}})]:[]),
    el('div',{},el('b',{textContent:m.title}),el('small',{textContent:m.by}),el('small',{textContent:'♥ '+kfmt(m.likes)+' · ↓ '+kfmt(m.downloads)})))));
  $('mmsg').textContent=!j.ok?j.msg||'No answer':it.length?'':'Nothing found on MakerWorld. Try the other sites below.';
  $('mtot').textContent=j.ok&&j.total?kfmt(j.total)+' on MakerWorld · page '+(pg+1):'';
  $('mpage').hidden=!(j.ok&&(pg>0||it.length==20));$('mprev').disabled=pg<1;$('mnext').disabled=it.length<20;if(pg)$('models').scrollIntoView()}
$('mf').onsubmit=e=>{e.preventDefault();$('mq').blur();msearch(0)};$('msort').onchange=()=>msearch(0);$('mq').oninput=msites;
$('mprev').onclick=()=>msearch(mpg-1);$('mnext').onclick=()=>msearch(mpg+1);
/* the Process panel: Bambu Studio's own tabs and setting names;''')

for old, new in R:
    n = s.count(old)
    if n != 1:
        sys.exit('NOT APPLIED: %d matches for: %s' % (n, old[:70].replace(nl, ' ')))
for old, new in R:
    s = s.replace(old, new)
io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('applied', len(R), 'changes;', len(s), 'chars')
