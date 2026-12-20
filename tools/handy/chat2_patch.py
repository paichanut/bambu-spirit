"""Machine Spirit chat, second round, for Pai Handy's index.html: the answer appears as it is written, the steps show
while waiting, a camera picture can come back, and a model file or a picture can be attached
(applied 2026-12-20, after link_patch.py and name_patch.py; kept as the record of what changed).
Every replacement must match exactly once.
  python -I chat2_patch.py <index.html>"""
import io, sys

p = sys.argv[1]
s = io.open(p, encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in s else '\n'
R = [('''#cform{display:grid;grid-template-columns:minmax(0,1fr) auto;''',
      '''#catt{margin:0 14px 8px;padding:6px 6px 6px 12px;border:1px solid var(--line);border-radius:10px;display:flex;align-items:center;gap:8px;font-size:14px}
#catt span{flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}#catt button{width:auto;min-height:36px;padding:2px 12px}
#cform #cadd{padding:6px 14px;font-size:20px;line-height:1}.cm.step{color:var(--dim);font-size:14px;background:none;padding:0 4px}
#cform{display:grid;grid-template-columns:auto minmax(0,1fr) auto;'''),
     ('''<form id="cform"><input id="cin"''',
      '''<div id="catt" hidden><span id="cattn"></span><button id="cattx" aria-label="Remove the attachment">Remove</button></div>
  <input type="file" id="cfile" hidden accept=".stl,.3mf,.obj,.amf,.ply,.jpg,.jpeg,.png">
  <form id="cform"><button type="button" id="cadd" aria-label="Attach a model file or a picture" title="Attach a model file or a picture">+</button><input id="cin"'''),
     ('''placeholder="Ask, or paste a model link"''', '''placeholder="Ask, paste a link, or attach"'''),
     ('''function chatCard(c){const pic=c.job?'/api/jobs/'+c.job+'/thumb':''', '''function chatCard(c){const pic=c.photo?'/api/chat/pic/'+c.photo:c.job?'/api/jobs/'+c.job+'/thumb':'''),
     ('''      c.job?el('button',{className:'main',textContent:'Open in Preview',onclick:()=>{$('chat').close();openJob(c.job)}})
           :el('a',{href:c.url,target:'_blank',rel:'noopener noreferrer',textContent:'Open on MakerWorld ↗'})))}''',
      '''      ...(c.job?[el('button',{className:'main',textContent:'Open in Preview',onclick:()=>{$('chat').close();openJob(c.job)}})]
           :c.url?[el('a',{href:c.url,target:'_blank',rel:'noopener noreferrer',textContent:'Open on MakerWorld ↗'})]:[])))}'''),
     ('''  const key=j.log.length+':'+j.busy+':'+(j.note||'');''', '''  cmat=j.material||'PLA';const key=j.log.length+':'+j.busy+':'+(j.note||'')+':'+(j.live||'').length;'''),
     ('''      ...(j.busy?[el('div',{className:'cm wait',textContent:j.note||'The Machine Spirit is thinking'})]:[]));box.scrollTop=box.scrollHeight}''',
      '''      ...(j.busy?[el('div',{className:'cm step',textContent:(j.note||'The Machine Spirit is thinking')+' …'}),...(j.live?[el('div',{className:'cm',textContent:j.live})]:[])]:[]));box.scrollTop=box.scrollHeight}'''),
     ('''  if(j.busy&&$('chat').open)ct=setTimeout(chatLoad,2000)}''', '''  if(j.busy&&$('chat').open)ct=setTimeout(chatLoad,900)}'''),
     ('''async function chatAsk(t){t=t.trim();if(!t)return;try{const [c,a]=await post('/api/chat',{text:t});if(!a.ok)toast(a.msg||'Not sent');else $('cin').value=''}catch(x){toast('The PC is not answering')}chatLoad()}''',
      '''let catt=null,cmat='PLA';
function chatAtt(a){catt=a;$('catt').hidden=!a;$('cattn').textContent=a?a.name:''}
async function chatAsk(t){t=t.trim();if(!t&&!catt)return;try{const [c,a]=await post('/api/chat',{text:t,job:catt&&catt.job||'',pic:catt&&catt.pic||''});
  if(!a.ok)toast(a.msg||'Not sent');else{$('cin').value='';chatAtt(null)}}catch(x){toast('The PC is not answering')}chatLoad()}
$('cadd').onclick=()=>$('cfile').click();$('cattx').onclick=()=>chatAtt(null);
$('cfile').onchange=async()=>{const f=$('cfile').files[0];$('cfile').value='';if(!f)return;const img=/\\.(jpe?g|png)$/i.test(f.name);
  if(f.size>(img?8:100)*1024*1024)return toast(img?'This picture is over 8 MB':'This file is over 100 MB');
  chatAtt({name:'Sending '+f.name});
  try{const r=await fetch(img?'/api/chat/pic':'/api/jobs?name='+encodeURIComponent(f.name)+'&material='+encodeURIComponent(cmat)+'&quality=standard',{method:'POST',headers:{'X-Handy':'1'},body:f}),j=await r.json();
    if(!r.ok){chatAtt(null);return toast(j.msg||'Not accepted')}
    chatAtt(img?{name:f.name,pic:j.pic}:{name:f.name+' (sliced for '+cmat+')',job:j.id})}catch(x){chatAtt(null);toast('The PC is not answering')}};'''),
     ('''Or paste a model link (MakerWorld, or a direct .stl / .3mf file): you get what the AMS holds, whether it fits, time, filament and colour changes.''',
      '''Or paste a model link (MakerWorld, or a direct .stl / .3mf file), or attach a model file with +: you get what the AMS holds, whether it fits, time, filament and colour changes. Ask for a camera picture, or attach a photo to have it looked at.''')]
R = [(a.replace('\n', nl), b.replace('\n', nl)) for a, b in R]
for old, new in R:
    n = s.count(old)
    if n != 1:
        sys.exit('NOT APPLIED: %d matches for: %s' % (n, old[:70].replace(nl, ' ')))
for old, new in R:
    s = s.replace(old, new)
io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('applied', len(R), 'changes;', len(s), 'chars')
