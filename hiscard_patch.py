"""History tab as picture cards (like Bambu Studio's Print History): the camera photo taken when the print ended, name, time,
filament, date and result. A card opens the details (summary page, photo, model files) in a dialog.
Run: python -I hiscard_patch.py index.html"""
import io
import sys

path = sys.argv[1]
s = io.open(path, encoding='utf-8', newline='').read()


def between(text, start, end, new):
    assert text.count(start) == 1 and text.count(end) == 1, (start[:40], text.count(start), text.count(end))
    a, b = text.index(start), text.index(end)
    assert a < b
    return text[:a] + new + text[b:]


JS = r"""  const st=/fail|cancel|stop|abort/i,ok=/finish|success|done/i;
  $('hlist').replaceChildren(...rows.map(h=>el('button',{className:'hc',type:'button',onclick:()=>hisShow(h)},
    h.photo||h.card?el('img',{alt:(h.photo?'Camera photo at the end of ':'Summary page of ')+h.title,loading:'lazy',src:'/api/history/file/'+(h.photo||h.card)}):el('span',{className:'none',textContent:'No photo'}),
    el('div',{},el('b',{textContent:h.title}),
      el('small',{textContent:[h.hours==null?'':h.hours+' h',h.grams==null?'':h.grams+' g',h.spools].filter(Boolean).join(' · ')||'\u00a0'}),
      el('small',{className:'hf'},el('span',{textContent:'#'+h.n+' · '+h.date}),el('em',{className:st.test(h.status)?'bad':ok.test(h.status)?'ok':'',textContent:h.status||''}))))))}
function hisShow(h){let d=$('hd');if(!d){d=el('dialog',{id:'hd'});document.body.append(d);d.onclick=e=>{if(e.target==d)d.close()}}
  const pic=(t,alt)=>el('img',{alt,src:'/api/history/file/'+t}),dd=(t,v)=>v==null||v===''?[]:[el('div',{},el('dt',{textContent:t}),el('dd',{textContent:String(v)}))];
  d.replaceChildren(el('div',{className:'hdh'},el('h2',{textContent:'#'+h.n+' '+h.title}),el('button',{type:'button',textContent:'Close',onclick:()=>d.close()})),
    el('div',{className:'hb'},
      el('dl',{},...dd('Date',h.date),...dd('Result',h.status),...dd('Filament',h.grams==null?null:h.grams+' g'),...dd('Spools',h.spools),...dd('Print time',h.hours==null?null:h.hours+' h'),...dd('Electricity (est.)',h.kwh==null?null:h.kwh+' kWh'+(h.power_thb==null?'':' · ฿'+h.power_thb))),
      ...(h.photo?[el('div',{},el('h3',{textContent:'Last photo from the printer camera'}),pic(h.photo,'Printer camera photo at the end of '+h.title))]:[el('p',{className:'dim',textContent:'No camera photo is kept for this print.'})]),
      ...(h.card?[el('div',{},el('h3',{textContent:'Summary page'}),pic(h.card,'Summary page of '+h.title))]:[]),
      el('div',{},el('h3',{textContent:'Model files'+(h.folder?' · '+h.folder:'')}),...(h.models.length?h.models.map(m=>el('div',{className:'hm'},
        el('span',{},m.name,el('small',{textContent:m.mb+' MB'})),el('button',{type:'button',textContent:m.sliced?'Open in Preview':'Open in Prepare',onclick:async e=>{await hisOpen(m,e.target);d.close()}}))):
        [el('p',{className:'dim',textContent:'No model file is kept for this print.'})]))));
  d.showModal()}
"""
s = between(s, "  const pic=(t,alt)=>el('img',{alt,loading:'lazy',data:{src:'/api/history/file/'+t}})", "$('hq').oninput=hisDraw;", JS)

CSS = """#hlist{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:14px}
.hc{display:block;width:100%;padding:0;text-align:left;font:inherit;color:inherit;border:1px solid var(--line);border-radius:10px;overflow:hidden;background:var(--head)}
.hc:hover,.hc:focus-visible{border-color:var(--go)}.hc img,.hc .none{display:block;width:100%;aspect-ratio:4/3;object-fit:cover;background:var(--sunk)}
.hc .none{display:grid;place-items:center;color:var(--dim);font-size:13px}.hc div{padding:8px 10px 10px}
.hc b,.hc small{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.hc b{font-size:14px}.hc small{color:var(--dim);font-size:13px;margin-top:4px;font-weight:400}
.hc .hf{display:flex;justify-content:space-between;gap:8px}.hc .hf span{flex:none}.hc em{font-style:normal;font-weight:650;overflow:hidden;text-overflow:ellipsis;color:var(--ink)}.hc em.ok{color:var(--go)}.hc em.bad{color:var(--bad)}
#hd{width:min(760px,calc(100vw - 24px))}.hdh{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;margin-bottom:12px}.hdh h2{margin:0;overflow-wrap:anywhere}.hdh button{width:auto;padding:6px 14px;flex:none}
@media(max-width:560px){#hlist{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.hc .hf{flex-wrap:wrap;gap:0 8px}}
"""
anchor = "#hq{margin-bottom:10px}"
assert s.count(anchor) == 1
s = s.replace(anchor, CSS + anchor)

io.open(path, 'w', encoding='utf-8', newline='').write(s)
print('applied; %d chars' % len(s))
