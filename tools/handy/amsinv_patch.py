"""AMS cards of Pai Handy's index.html show our inventory code and the estimated grams left of the spool the
inventory places in that slot (applied 2026-12-21, after wake_patch.py; kept as the record of what changed).
Page only. Every replacement must match exactly once.
  python -I amsinv_patch.py <index.html>"""
import io, sys

p = sys.argv[1]
s = io.open(p, encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in s else '\n'
R = [('''#ibar{display:grid;''',
      '''.spool .inv{margin-top:6px;font-size:13px;color:var(--dim)}.spool .inv b{display:block;font-size:15px;color:var(--ink);font-variant-numeric:tabular-nums}
#ibar{display:grid;'''),
     ('''  block('spools',[slots,L.loaded],()=>''', '''  amsInv();block('spools',[slots,L.loaded,ainvN],()=>'''),
     ('''textContent:a.slot==L.loaded?'In the nozzle':a.ext?'Holder at the back':a.empty?'Empty':a.name||'Ready'}),''',
      '''textContent:a.slot==L.loaded?'In the nozzle':a.ext?'Holder at the back':a.empty?'Empty':a.name||'Ready'}),...amsLine(a),'''),
     ('''async function tick(){''',
      '''/* the spool our inventory places in each AMS slot: its code and what is left (start weight minus every logged print) */
let AINV=null,ainvN=0,ainvAt=0;
async function amsInv(){if(Date.now()-ainvAt<120000)return;ainvAt=Date.now();
  try{const d=await getj('/api/inventory'),m={};for(const x of d.spools)if(/^[A-D][1-4]$/.test(x.where||'')&&x.status!='empty')m[x.where]=x;AINV=m;ainvN++}catch(e){}}
function amsLine(a){if(a.ext||a.empty||!AINV)return [];const x=AINV[a.slot];if(!x)return [el('div',{className:'inv',textContent:'No inventory spool is noted for this slot'})];
  const same=!a.type||String(x.material||'').toUpperCase().includes(a.type.toUpperCase());
  return [el('div',{className:'inv'},el('b',{textContent:x.code}),'about '+x.left_g+' g left'+(x.start_g?' ('+Math.round(100*x.left_g/x.start_g)+'%)':'')+(same?'':'. Inventory says '+x.material+': check'))]}
async function tick(){''')]
R = [(a.replace('\n', nl), b.replace('\n', nl)) for a, b in R]
for old, new in R:
    n = s.count(old)
    if n != 1:
        sys.exit('NOT APPLIED: %d matches for: %s' % (n, old[:70].replace(nl, ' ')))
for old, new in R:
    s = s.replace(old, new)
io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('applied', len(R), 'changes;', len(s), 'chars')
