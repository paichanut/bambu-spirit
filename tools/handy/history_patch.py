"""History tab and "add a spool" in the Inventory tab, for Pai Handy's index.html
(applied 2026-12-21, after chat2_patch.py and mesh_patch.py; kept as the record of what changed).
Every replacement must match exactly once.
  python -I history_patch.py <index.html>"""
import io, sys

p = sys.argv[1]
s = io.open(p, encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in s else '\n'
R = [('''<button role="tab" data-tab="settings">Settings</button>''',
      '''<button role="tab" data-tab="history">History</button><button role="tab" data-tab="settings">Settings</button>'''),
     ('''#ibar{display:grid;''',
      '''#iadd{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:8px;align-items:end;margin-top:14px}#iadd input[type=color]{padding:2px;min-height:44px}
@media(max-width:999px){nav button{font-size:10.5px;letter-spacing:-.2px}}
#hq{margin-bottom:10px}.is.hs summary{grid-template-columns:48px minmax(0,1fr) auto}.is.hs summary b{color:var(--dim)}.hs .bad{color:var(--warn)}
.hb{padding:4px 0 16px;display:grid;gap:12px}.hb img{display:block;width:100%;max-width:760px;border:1px solid var(--line);border-radius:10px;background:var(--sunk)}
.hb h3{margin:0 0 6px;font-size:14px}.hb dl{margin:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:8px}.hb dt{color:var(--dim);font-size:13px}.hb dd{margin:0;font-weight:650}
.hm{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px;align-items:center;margin-bottom:6px}.hm span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:14px}.hm small{color:var(--dim);margin-left:8px}.hm button{width:auto;padding:6px 14px}
#ibar{display:grid;'''),
     ('''      <p class="dim" style="margin:12px 0 0">Numbers run per material in the order spools arrive and are never used again. This page only reads the inventory: a new spool is added to the inventory file, then it shows here.</p>''',
      '''      <p class="dim" style="margin:12px 0 0">Numbers run per material in the order spools arrive and are never used again. To add a new spool, pick its material and colour above, fill this in and press Add: it gets the code shown, to write on the spool.</p>
      <form id="iadd"><label>Brand<input id="ibrand" maxlength="40" required autocomplete="off"></label><label>Type (optional)<input id="itype" maxlength="30" placeholder="PLA Matte, PLA+, TPU 95A" autocomplete="off"></label>
        <label>Colour name<input id="icname" maxlength="40" placeholder="as on the box" autocomplete="off"></label><label>Colour shown<input id="ihex" type="color" value="#888888"></label>
        <label>Weight (g)<input id="ig" type="number" min="1" max="20000" value="1000" inputmode="numeric" required></label><label>Price (฿)<input id="iprice" type="number" min="0" max="100000" step="0.01" inputmode="decimal" placeholder="not known"></label>
        <label>Shop<input id="ishop" maxlength="80" autocomplete="off"></label><label>Notes<input id="inote" maxlength="200" autocomplete="off"></label><button class="main" id="iaddb">Add spool</button></form>'''),
     ('''  <div class="tab" id="settings" hidden>''',
      '''  <div class="tab" id="history" hidden>
    <section><div class="ph"><span>Print history</span><span class="dim" id="htot"></span></div><div class="pb">
      <input id="hq" type="search" placeholder="Search name, date, filament" aria-label="Search prints" autocomplete="off">
      <div id="hlist"></div><p class="dim" id="hmsg"></p>
    </div></section>
  </div>

  <div class="tab" id="settings" hidden>'''),
     ('''function invCode(){const n=INV&&INV.next.find(x=>x.prefix==$('imat').value);$('icode').textContent=n?n.prefix+'-'+n.number+'-'+$('icol').value:''}''',
      '''const IHEX={BK:'#1a1a1a',WH:'#f4f4f4',GY:'#8e9089',BL:'#1f5fbf',RD:'#d7262e',OR:'#f27a1a',YL:'#f4d21f',YG:'#b5d334',BR:'#7a4b2a',SK:'#e8b796',PK:'#f29ac0',PU:'#7b3fa0',CL:'#e6ecef',MC:'#888888',SV:'#b8bcc0',GD:'#c9a227'};let ihexSet=false;
function invCode(){const n=INV&&INV.next.find(x=>x.prefix==$('imat').value),c=n?n.prefix+'-'+n.number+'-'+$('icol').value:'';$('icode').textContent=c;
  $('iaddb').textContent=c?'Add spool '+c:'Add spool';if(!ihexSet)$('ihex').value=IHEX[$('icol').value]||'#888888'}
$('ihex').oninput=()=>{ihexSet=true};
$('iadd').onsubmit=async e=>{e.preventDefault();const code=$('icode').textContent,b=$('iaddb');if(!code||!confirm('Add '+code+' to the inventory?'))return;b.disabled=true;
  try{const [c,a]=await post('/api/inventory',{prefix:$('imat').value,cc:$('icol').value,brand:$('ibrand').value,material:$('itype').value,colour:$('icname').value,
      hex:ihexSet?$('ihex').value:'',start_g:$('ig').value,price_thb:$('iprice').value,shop:$('ishop').value,notes:$('inote').value});
    if(!a.ok)toast(a.msg||'Not added');else{toast('Added '+a.code+'. Write this code on the spool.');$('iadd').reset();ihexSet=false;await invLoad()}}
  catch(x){toast('The PC is not answering')}b.disabled=false};
/* History: every print in the print log, with its summary page (the Google Slides look), the last camera photo and the model files */
let HIS=null;
async function hisLoad(){try{HIS=await getj('/api/history')}catch(x){$('hmsg').textContent='The print log cannot be read from the PC.';return}hisDraw()}
async function hisOpen(m,b){const was=b.textContent;b.disabled=true;b.textContent='Loading';
  try{const r=await fetch('/api/history/file/'+m.file);if(!r.ok)throw 0;const f=new File([await r.blob()],m.name);tab('prepare');await prepLoad(f);if(m.sliced)$('pslice').click()}
  catch(x){toast('The file cannot be read from the PC')}b.disabled=false;b.textContent=was}
function hisDraw(){if(!HIS)return;const q=$('hq').value.trim().toLowerCase(),rows=HIS.filter(h=>!q||[h.title,h.date,h.spools,h.status,h.folder].join(' ').toLowerCase().includes(q));
  $('htot').textContent=rows.length+' of '+HIS.length;$('hmsg').textContent=rows.length?'':HIS.length?'No print matches.':'No print is logged yet.';
  const pic=(t,alt)=>el('img',{alt,loading:'lazy',data:{src:'/api/history/file/'+t}}),dd=(t,v)=>v==null||v===''?[]:[el('div',{},el('dt',{textContent:t}),el('dd',{textContent:String(v)}))];
  $('hlist').replaceChildren(...rows.map(h=>el('details',{className:'is hs'},
    el('summary',{},el('b',{textContent:'#'+h.n}),el('span',{className:'nm'},h.title,el('small',{className:/fail/i.test(h.status)?'bad':'',textContent:h.date+' · '+h.status})),
      el('span',{className:'lf'},h.grams==null?'':h.grams+' g',el('small',{textContent:h.hours==null?'':h.hours+' h'}))),
    el('div',{className:'hb'},
      ...(h.card?[el('div',{},el('h3',{textContent:'Summary page'}),pic(h.card,'Summary page of '+h.title))]:
        [el('dl',{},...dd('Filament',h.grams==null?null:h.grams+' g'),...dd('Spools',h.spools),...dd('Print time',h.hours==null?null:h.hours+' h'),...dd('Electricity (est.)',h.kwh==null?null:h.kwh+' kWh'+(h.power_thb==null?'':' · ฿'+h.power_thb)))]),
      ...(h.photo?[el('div',{},el('h3',{textContent:'Last photo from the printer camera'}),pic(h.photo,'Printer camera photo at the end of '+h.title))]:[el('p',{className:'dim',textContent:'No camera photo is kept for this print.'})]),
      el('div',{},el('h3',{textContent:'Model files'+(h.folder?' · '+h.folder:'')}),...(h.models.length?h.models.map(m=>el('div',{className:'hm'},
        el('span',{},m.name,el('small',{textContent:m.mb+' MB'})),el('button',{textContent:m.sliced?'Open in Preview':'Open in Prepare',onclick:e=>hisOpen(m,e.target)}))):
        [el('p',{className:'dim',textContent:'No model file is kept for this print.'})]))))));
  all('#hlist details').forEach(d=>d.ontoggle=()=>{if(d.open)d.querySelectorAll('img[data-src]').forEach(i=>{if(!i.src)i.src=i.dataset.src})})}
$('hq').oninput=hisDraw;'''),
     ('''  if(n=='inventory')invLoad();''', '''  if(n=='inventory')invLoad();if(n=='history')hisLoad();'''),
     ('''$('pfile').onchange=async()=>{const f=$('pfile').files[0];$('pfile').value='';if(!f)return;''',
      '''$('pfile').onchange=()=>{const f=$('pfile').files[0];$('pfile').value='';prepLoad(f)};
async function prepLoad(f){if(!f)return;''')]
R = [(a.replace('\n', nl), b.replace('\n', nl)) for a, b in R]
for old, new in R:
    n = s.count(old)
    if n != 1:
        sys.exit('NOT APPLIED: %d matches for: %s' % (n, old[:70].replace(nl, ' ')))
for old, new in R:
    s = s.replace(old, new)
io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('applied', len(R), 'changes;', len(s), 'chars')
