"""'Recently printed' at the top of the Models tab of Pai Handy's index.html
(applied 2026-12-20; kept as the record of what changed). Every replacement must match exactly once.
  python -I recent_patch.py <index.html>"""
import io, sys

p = sys.argv[1]
s = io.open(p, encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in s else '\n'
R = [('''#msites{display:grid;''',
      '''#rlist{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(150px,190px);gap:10px;overflow-x:auto;padding-bottom:6px;scroll-snap-type:x proximity}
#rlist .mc{scroll-snap-align:start}#rlist .none{display:grid;place-items:center;aspect-ratio:4/3;background:var(--sunk);color:var(--dim);font-size:13px}
.dots{display:flex;gap:4px;margin-top:6px}.dots i{width:14px;height:14px;border-radius:50%;border:1px solid var(--line)}
#msites{display:grid;'''),
     ('''  <div class="tab" id="models" hidden>
''',
      '''  <div class="tab" id="models" hidden>
    <section id="rbox" hidden><div class="ph"><span>Recently printed</span><span class="dim" id="rtot"></span></div><div class="pb"><div id="rlist"></div></div></section>
'''),
     ('''  if(n=='models'&&!mdone)msearch(0);''', '''  if(n=='models'){recentLoad();if(!mdone)msearch(0)}'''),
     ('''let mdone=false,mpg=0,mbusy=false;''',
      '''async function recentLoad(){let r;try{r=await getj('/api/recent')}catch(x){return}
  $('rbox').hidden=!r.length;$('rtot').textContent=r.length?'last '+r.length:'';
  $('rlist').replaceChildren(...r.map(j=>el('div',{className:'mc'},
    j.pic?el('img',{src:'/api/recent/'+j.pic,alt:'',loading:'lazy',decoding:'async',onerror:e=>e.target.replaceWith(el('div',{className:'none',textContent:'No picture'}))}):el('div',{className:'none',textContent:'No picture'}),
    el('div',{},el('b',{textContent:j.name}),el('small',{textContent:j.at}),
      ...(j.grams?[el('small',{textContent:(j.hours>=1?Math.floor(j.hours)+' h ':'')+Math.round(j.hours%1*60)+' min · '+j.grams+' g'})]:[]),
      ...(j.colors.length?[el('div',{className:'dots'},...j.colors.map(c=>el('i',{title:c[1],style:'background:#'+c[0]})))]:[])))))}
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
