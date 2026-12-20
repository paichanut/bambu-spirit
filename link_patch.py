"""Model links in the 'Talk to my printer' chat of Pai Handy's index.html: progress note, picture, numbers and an
Open in Preview button under the answer (applied 2026-12-20; kept as the record of what changed).
Every replacement must match exactly once.
  python -I link_patch.py <index.html>"""
import io, sys

p = sys.argv[1]
s = io.open(p, encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in s else '\n'
R = [('''.cm.you{align-self:flex-end;''',
      '''.cc{align-self:flex-start;max-width:86%;border:1px solid var(--line);border-radius:14px;overflow:hidden;background:var(--card)}
.cc img{display:block;width:100%;max-height:220px;object-fit:contain;background:var(--sunk)}.cc div{padding:10px 13px;display:grid;gap:6px}
.cc b{overflow-wrap:anywhere}.cc span{color:var(--dim);font-size:14px}.cc button,.cc a{width:auto;justify-self:start}
.cm.you{align-self:flex-end;'''),
     ('''      ...j.log.map(m=>el('div',{className:'cm '+(m.who=='you'?'you':m.bad?'bad':''),textContent:m.text})),...(j.busy?[el('div',{className:'cm wait',textContent:'Hermes is thinking'})]:[]));box.scrollTop=box.scrollHeight}''',
      '''      ...j.log.flatMap(m=>[...(m.card?[chatCard(m.card)]:[]),el('div',{className:'cm '+(m.who=='you'?'you':m.bad?'bad':''),textContent:m.text})]),
      ...(j.busy?[el('div',{className:'cm wait',textContent:j.note||'Hermes is thinking'})]:[]));box.scrollTop=box.scrollHeight}'''),
     ('''  const key=j.log.length+':'+j.busy;''', '''  const key=j.log.length+':'+j.busy+':'+(j.note||'');'''),
     ('''async function chatLoad(){''',
      '''function chatCard(c){const pic=c.job?'/api/jobs/'+c.job+'/thumb':c.cover?c.cover+'?x-oss-process=image/resize,w_600/format,webp':'';
  return el('div',{className:'cc'},...(pic?[el('img',{src:pic,alt:'Picture of the model',referrerPolicy:'no-referrer',onerror:e=>e.target.remove()})]:[]),
    el('div',{},el('b',{textContent:c.title||'Model'}),...(c.line?[el('span',{textContent:c.line})]:[]),
      c.job?el('button',{className:'main',textContent:'Open in Preview',onclick:()=>{$('chat').close();openJob(c.job)}})
           :el('a',{href:c.url,target:'_blank',rel:'noopener noreferrer',textContent:'Open on MakerWorld ↗'})))}
async function chatLoad(){'''),
     ('''Ask anything about the printer: progress, time left, temperatures, what is in the AMS, an error code.''',
      '''Ask anything about the printer: progress, time left, temperatures, what is in the AMS, an error code. Or paste a model link (MakerWorld, or a direct .stl / .3mf file): you get what the AMS holds, whether it fits, time, filament and colour changes.'''),
     ('''<input id="cin" maxlength="400" placeholder="Ask about the printer"''', '''<input id="cin" maxlength="700" placeholder="Ask, or paste a model link"''')]
R = [(a.replace('\n', nl), b.replace('\n', nl)) for a, b in R]
for old, new in R:
    n = s.count(old)
    if n != 1:
        sys.exit('NOT APPLIED: %d matches for: %s' % (n, old[:70].replace(nl, ' ')))
for old, new in R:
    s = s.replace(old, new)
io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('applied', len(R), 'changes;', len(s), 'chars')
