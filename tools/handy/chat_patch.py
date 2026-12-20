"""'Talk to my printer' chat for Pai Handy's index.html (applied 2026-12-20; kept as the record of what changed).
Every replacement must match exactly once, or nothing is written.
  python -I chat_patch.py <index.html>"""
import io, sys

p = sys.argv[1]
s = io.open(p, encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in s else '\n'
R = []


def rep(old, new):
    R.append((old.replace('\n', nl), new.replace('\n', nl)))


rep('''/* Models: search MakerWorld here,''',
    '''/* Talk to my printer: a chat with Hermes on the PC */
#talk{width:auto;flex:none;margin-left:auto;min-height:36px;padding:4px 14px;border-radius:18px;border:0;background:var(--go2);color:#fff;font-size:14px;font-weight:650;white-space:nowrap}
#talk+.cn{margin-left:10px}#conn{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:26vw}
#chat{width:min(560px,calc(100vw - 16px));padding:0;height:min(680px,calc(100dvh - 16px));max-height:none}
#chat[open]{display:grid;grid-template-rows:auto 1fr auto auto}
#chead{display:flex;align-items:center;gap:10px;padding:12px 10px 12px 18px;border-bottom:1px solid var(--line)}#chead h2{margin:0;flex:1}#chead button{width:auto;min-height:40px}
#clog{overflow:auto;padding:14px;display:flex;flex-direction:column;gap:10px;overscroll-behavior:contain}
.cm{max-width:86%;padding:9px 13px;border-radius:14px;white-space:pre-wrap;overflow-wrap:anywhere;background:var(--sunk);align-self:flex-start}
.cm.you{align-self:flex-end;background:var(--go);color:var(--on-go)}.cm.bad{color:var(--bad)}.cm.wait{color:var(--dim)}
#cq{display:flex;flex-wrap:wrap;gap:6px;padding:0 14px 8px}#cq button{width:auto;min-height:36px;padding:4px 12px;border-radius:18px;font-size:14px}
#cform{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px;padding:10px 14px calc(12px + env(safe-area-inset-bottom));border-top:1px solid var(--line)}#cform button{width:auto;padding:6px 20px}#cin{font-size:16px}
/* Models: search MakerWorld here,''')
rep('''    <span class="cn"><span id="dot"></span><span id="conn"></span></span></header>''',
    '''    <button id="talk">Talk to my printer</button>
    <span class="cn"><span id="dot"></span><span id="conn"></span></span></header>''')
rep('''<div id="toast" role="status" hidden></div>''',
    '''<dialog id="chat" aria-labelledby="ctitle"><div id="chead"><h2 id="ctitle">Talk to my printer</h2><button id="cclose">Close</button></div>
  <div id="clog" role="log" aria-live="polite"></div>
  <div id="cq"><button>How is the print going?</button><button>What is in the AMS?</button><button>Any problem right now?</button></div>
  <form id="cform"><input id="cin" maxlength="400" placeholder="Ask about the printer" aria-label="Your question" autocomplete="off" enterkeyhint="send"><button class="main">Send</button></form></dialog>
<div id="toast" role="status" hidden></div>''')
rep('''/* phone app: the page can be installed to the home screen */''',
    '''/* Talk to my printer: the question goes to Hermes on the PC with the printer's status; an answer takes up to a minute */
let ct=null,cn=-1;
async function chatLoad(){clearTimeout(ct);let j;try{j=await getj('/api/chat')}catch(x){return}
  const key=j.log.length+':'+j.busy;if(key!==cn){cn=key;const box=$('clog');
    box.replaceChildren(...(j.log.length?[]:[el('div',{className:'cm wait',textContent:'Ask anything about the printer: progress, time left, temperatures, what is in the AMS, an error code. Answers come from Hermes on the PC and take up to a minute. To pause, stop or send a print, use the buttons on the page.'})]),
      ...j.log.map(m=>el('div',{className:'cm '+(m.who=='you'?'you':m.bad?'bad':''),textContent:m.text})),...(j.busy?[el('div',{className:'cm wait',textContent:'Hermes is thinking'})]:[]));box.scrollTop=box.scrollHeight}
  for(const b of all('#cform button,#cq button'))b.disabled=j.busy;
  if(j.busy&&$('chat').open)ct=setTimeout(chatLoad,2000)}
async function chatAsk(t){t=t.trim();if(!t)return;try{const [c,a]=await post('/api/chat',{text:t});if(!a.ok)toast(a.msg||'Not sent');else $('cin').value=''}catch(x){toast('The PC is not answering')}chatLoad()}
$('talk').onclick=()=>{$('chat').showModal();cn=-1;chatLoad();if(wide.matches)$('cin').focus()};$('cclose').onclick=()=>$('chat').close();
$('cform').onsubmit=e=>{e.preventDefault();chatAsk($('cin').value)};$('cq').onclick=e=>{const b=e.target.closest('button');if(b)chatAsk(b.textContent)};
/* phone app: the page can be installed to the home screen */''')

for old, new in R:
    n = s.count(old)
    if n != 1:
        sys.exit('NOT APPLIED: %d matches for: %s' % (n, old[:70].replace(nl, ' ')))
for old, new in R:
    s = s.replace(old, new)
io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('applied', len(R), 'changes;', len(s), 'chars')
