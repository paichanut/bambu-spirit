"""View-angle buttons (3D / Top / Front / Side) on the Prepare plate of Pai Handy's index.html
(applied 2026-12-20; kept as the record of what changed). Every replacement must match exactly once.
  python -I view_patch.py <index.html>"""
import io, sys

p = sys.argv[1]
s = io.open(p, encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in s else '\n'
R = [('''.p-only{display:none}''',
      '''.p-only{display:none}
#va{position:absolute;left:8px;top:8px;display:flex;gap:6px}#va button{width:auto;min-height:36px;padding:4px 11px;font-size:13px;background:#3a3f42;color:#fff;border-color:#555b5e}
@media(max-width:999px){#va button{min-height:44px;padding:4px 12px;font-size:14px}}'''),
     ('''<div id="vz" class="p-only">''',
      '''<div id="va" role="group" aria-label="View angle"><button data-v="iso">3D</button><button data-v="top">Top</button><button data-v="front">Front</button><button data-v="side">Side</button></div><div id="vz" class="p-only">'''),
     ('''  $('vzi').onclick=()=>zoom(.8);''',
      '''  $('va').onclick=e=>{const b=e.target.closest('button');if(!b)return;[V.yaw,V.pitch]={iso:[-.65,.6],top:[0,1.5],front:[0,.05],side:[-1.5708,.05]}[b.dataset.v];drawView()};
  $('vzi').onclick=()=>zoom(.8);''')]
R = [(a.replace('\n', nl), b.replace('\n', nl)) for a, b in R]
for old, new in R:
    n = s.count(old)
    if n != 1:
        sys.exit('NOT APPLIED: %d matches for: %s' % (n, old[:70].replace(nl, ' ')))
for old, new in R:
    s = s.replace(old, new)
io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('applied', len(R), 'changes;', len(s), 'chars')
