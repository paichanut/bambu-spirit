"""Inventory tab for Pai Handy's index.html: the filament report of the Google Sheet (from filaments\\inventory.json,
read-only) and the next free code per material (applied 2026-12-20; kept as the record of what changed).
Every replacement must match exactly once.
  python -I inventory_patch.py <index.html>"""
import io, sys

p = sys.argv[1]
s = io.open(p, encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in s else '\n'
R = [('''#msites{display:grid;''',
      '''@media(min-width:1000px){.n-only{display:none}}
#inext{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px}
#inext div{border:1px solid var(--line);border-radius:10px;padding:10px 12px;background:var(--head)}#inext small{display:block;color:var(--dim);font-size:13px}
#inext b{display:block;font-size:22px;font-variant-numeric:tabular-nums;margin:2px 0}
#imake{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:8px;align-items:end;margin-top:14px}#icode{font-size:24px;font-weight:700;font-variant-numeric:tabular-nums;align-self:center}
#ibar{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px;margin-bottom:10px}#ibar .seg button{padding:6px 12px}
.is{border-top:1px solid var(--line)}.is:first-child{border-top:0}.is summary{display:grid;grid-template-columns:28px 104px minmax(0,1fr) auto;gap:10px;align-items:center;min-height:52px;cursor:pointer;list-style:none}
.is summary::-webkit-details-marker{display:none}.is i{width:26px;height:26px;border-radius:50%;border:1px solid var(--line)}
.is b{font-variant-numeric:tabular-nums}.is .nm{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.is .nm small{display:block;color:var(--dim);font-size:13px;overflow:hidden;text-overflow:ellipsis}
.is .lf{text-align:right;font-variant-numeric:tabular-nums;font-size:14px}.is .lf small{display:block;color:var(--dim);font-size:12px}
.is.empty summary{opacity:.55}.is dl{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px 14px;margin:4px 0 12px}.is dt{color:var(--dim);font-size:12px}.is dd{margin:0;overflow-wrap:anywhere;font-size:14px}
.is p{font-size:14px;color:var(--dim);margin:0 0 10px;overflow-wrap:anywhere}.is img{max-width:min(100%,320px);border-radius:8px;display:block;margin-bottom:12px}
#msites{display:grid;'''),
     ('''  nav button{font-size:12px}''', '''  nav button{font-size:11px;padding-left:2px;padding-right:2px}.is summary{grid-template-columns:26px 96px minmax(0,1fr) auto;gap:8px}'''),
     ('''<button role="tab" data-tab="settings">Settings</button>''',
      '''<button role="tab" data-tab="inventory" aria-label="Inventory"><span class="w-only">Inventory</span><span class="n-only">Stock</span></button><button role="tab" data-tab="settings">Settings</button>'''),
     ('''  <div class="tab" id="settings" hidden>''',
      '''  <div class="tab" id="inventory" hidden>
    <section><div class="ph"><span>Next code to use</span><span class="dim" id="iupd"></span></div><div class="pb">
      <div id="inext"></div>
      <div id="imake"><label>Material<select id="imat"></select></label><label>Colour<select id="icol"></select></label><div id="icode" aria-live="polite"></div></div>
      <p class="dim" style="margin:12px 0 0">Numbers run per material in the order spools arrive and are never used again. This page only reads the inventory: a new spool is added to the inventory file, then it shows here.</p>
    </div></section>
    <section><div class="ph"><span>Spools</span><span class="dim" id="itot"></span></div><div class="pb">
      <div id="ibar"><input id="iq" type="search" placeholder="Search code, brand, colour" aria-label="Search spools" autocomplete="off"><div class="seg" id="iseg"></div></div>
      <div id="ilist"></div><p class="dim" id="imsg"></p>
    </div></section>
  </div>

  <div class="tab" id="settings" hidden>'''),
     ('''  if(n=='models'){recentLoad();''', '''  if(n=='inventory')invLoad();
  if(n=='models'){recentLoad();'''),
     ('''tab(['models','prepare','preview','watch','control','filament','settings'].includes(t0)?t0:'watch');''',
      '''tab(['models','prepare','preview','watch','control','filament','inventory','settings'].includes(t0)?t0:'watch');'''),
     ('''let mdone=false,mpg=0,mbusy=false;''',
      '''/* Inventory: the filament report (same numbers as the Google Sheet) and the next free code per material */
const ICOL=[['BK','black'],['WH','white'],['GY','grey'],['BL','blue'],['RD','red'],['OR','orange'],['YL','yellow'],['YG','yellow-green'],['BR','brown'],['SK','skin'],['PK','pink'],['PU','purple'],['CL','clear'],['MC','multicolour'],['SV','silver'],['GD','gold']];
let INV=null,ifil='';
function invCode(){const n=INV&&INV.next.find(x=>x.prefix==$('imat').value);$('icode').textContent=n?n.prefix+'-'+n.number+'-'+$('icol').value:''}
function invDraw(){if(!INV)return;const q=$('iq').value.trim().toLowerCase(),pre={PLA:'PLA',PETG:'PET',TPU:'TPU',ASA:'ASA'}[ifil]||'';
  const rows=INV.spools.filter(s=>(!pre||s.code.startsWith(pre))&&(!q||[s.code,s.brand,s.material,s.colour,s.where,s.status].join(' ').toLowerCase().includes(q)));
  $('itot').textContent=rows.length+' of '+INV.spools.length;$('imsg').textContent=rows.length?'':'No spool matches.';
  const dd=(t,v)=>v===''||v==null?[]:[el('div',{},el('dt',{textContent:t}),el('dd',{textContent:String(v)}))];
  $('ilist').replaceChildren(...rows.map(s=>{const c=s.settings,pct=s.start_g?Math.round(100*s.left_g/s.start_g):0;
    return el('details',{className:'is'+(s.status=='empty'?' empty':'')},
      el('summary',{},el('i',{style:'background:'+(/^#[0-9a-f]{6}$/i.test(s.hex)?s.hex:'#888')}),el('b',{textContent:s.code}),
        el('span',{className:'nm'},s.colour||'',el('small',{textContent:[s.brand,s.material].filter(Boolean).join(' · ')})),
        el('span',{className:'lf'},s.status=='empty'?'empty':s.left_g+' g',el('small',{textContent:s.where&&s.where!='shelf'?'in '+s.where:s.status=='empty'?'':pct+'%'}))),
      el('dl',{},...dd('Location',s.where),...dd('Status',s.status),...dd('Left (g, est.)',s.left_g+' of '+s.start_g),...dd('Price (THB)',s.price),...dd('THB/g',s.per_g),
        ...dd('Bought',s.bought),...dd('Received',s.received),...dd('Settings status',c.status),...dd('Bambu Studio preset',c.preset),
        ...dd('Nozzle first layer (C)',c.nozzle_first_c),...dd('Nozzle other layers (C)',c.nozzle_c),...dd('Bed Textured PEI (C)',c.bed_textured_pei_c),
        ...dd('Bed Cool Plate SuperTack (C)',c.bed_cool_supertack_c),...dd('Fan %',c.fan_pct),...dd('Max vol. speed (mm3/s)',c.max_flow_mm3s),
        ...dd('Flow ratio',c.flow_ratio),...dd('Label temps',c.label),...dd('Shop',s.shop)),
      ...(c.notes?[el('p',{textContent:'Settings: '+c.notes})]:[]),...(s.notes?[el('p',{textContent:s.notes})]:[]),
      ...(s.buy_url?[el('p',{},el('a',{href:s.buy_url,target:'_blank',rel:'noopener noreferrer',textContent:'Buy link ↗'}))]:[]),
      ...(s.label?[el('img',{alt:'Label photo of '+s.code,loading:'lazy',data:{src:'/api/inventory/label/'+s.code}})]:[]))}));
  all('#ilist details').forEach(d=>d.ontoggle=()=>{const i=d.querySelector('img[data-src]');if(d.open&&i&&!i.src)i.src=i.dataset.src})}
async function invLoad(){try{INV=await getj('/api/inventory')}catch(x){$('imsg').textContent='The inventory cannot be read from the PC.';return}
  $('iupd').textContent=INV.updated?'updated '+INV.updated:'';
  $('inext').replaceChildren(...INV.next.map(n=>el('div',{},el('small',{textContent:n.material}),el('b',{textContent:n.prefix+'-'+n.number}),el('small',{textContent:'last used '+n.last}))));
  if(!$('imat').options.length){$('imat').replaceChildren(...INV.next.map(n=>el('option',{value:n.prefix,textContent:n.material})));
    $('icol').replaceChildren(...ICOL.map(([c,t])=>el('option',{value:c,textContent:c+' · '+t})));
    $('iseg').replaceChildren(...['All','PLA','PETG','TPU','ASA'].map((t,i)=>el('button',{textContent:t,data:{f:i?t:''}})));$('iseg').firstChild.setAttribute('aria-pressed','true')}
  invCode();invDraw()}
$('imat').onchange=$('icol').onchange=invCode;$('iq').oninput=invDraw;
$('iseg').onclick=e=>{const b=e.target.closest('button');if(!b)return;ifil=b.dataset.f;all('#iseg button').forEach(x=>x.setAttribute('aria-pressed',x==b?'true':'false'));invDraw()};
let mdone=false,mpg=0,mbusy=false;''')]
R = [(a.replace('\n', nl), b.replace('\n', nl)) for a, b in R]
for old, new in R:
    n = s.count(old)
    if n != 1:
        sys.exit('NOT APPLIED: %d matches for: %s' % (n, old[:70].replace(nl, ' ')))
for old, new in R:
    s = s.replace(old, new)
io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('applied', len(R), 'changes;', len(s), 'chars')
