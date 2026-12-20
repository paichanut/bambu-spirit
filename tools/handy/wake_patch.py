"""Wake Up & Ready (a print that starts by itself so that it is finished by a set time) in Pai Handy's index.html
(applied 2026-12-21, after history_patch.py; kept as the record of what changed). Every replacement must match exactly once.
  python -I wake_patch.py <index.html>"""
import io, sys

p = sys.argv[1]
s = io.open(p, encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in s else '\n'
R = [('''  <div id="sdmsg" role="status"></div>''',
      '''  <h3>Wake Up &amp; Ready</h3>
  <p class="dim" style="margin:0 0 8px">Say when the print must be finished. The AMS dries first; the print starts by itself once the AMS humidity is at the drying limit, and at the latest in time to be finished, whatever the humidity is then. It starts with nobody here: leave the bed empty and the plate on.</p>
  <label>Finished by<input type="time" id="sdwt" value="08:00"></label>
  <div id="sdmsg" role="status"></div>'''),
     ('''<button id="sdchk">Check only</button>''', '''<button id="sdchk">Check only</button><button id="sdwk">Wake Up &amp; Ready</button>'''),
     ('''<div class="note" id="vnote" hidden></div>''',
      '''<div class="note" id="vnote" hidden></div>
        <div class="note" id="vwake" hidden style="border-color:var(--go)"><span id="vwaket"></span> <button id="vwakex" style="width:auto;min-height:36px;padding:2px 14px;margin-top:8px">Cancel Wake Up &amp; Ready</button></div>'''),
     ('''  $('vnote').hidden=!bad.length;$('vnote').textContent=bad.join('. ');''',
      '''  $('vnote').hidden=!bad.length;$('vnote').textContent=bad.join('. ');
  const wk=j&&j.wake;$('vwake').hidden=!wk;if(wk){$('vwaket').textContent=wk.text;$('vwakex').hidden=wk.state!='waiting'}'''),
     ('''  drawJob(j);if(['uploading','slicing','starting'].includes(j.state)&&cur=='preview')jt=setTimeout(pollJob,2500)}''',
      '''  drawJob(j);if(['uploading','slicing','starting'].includes(j.state)&&cur=='preview')jt=setTimeout(pollJob,2500);
  else if(j.wake&&j.wake.state=='waiting'&&cur=='preview')jt=setTimeout(pollJob,30000)}'''),
     ('''$('sdchk').onclick=()=>sendJob(true);$('sdgo').onclick=()=>sendJob(false);''',
      '''$('sdchk').onclick=()=>sendJob(true);$('sdgo').onclick=()=>sendJob(false);
$('sdwk').onclick=async()=>{const j=jobNow,slots={},t=$('sdwt').value;for(const s of $('sdfil').querySelectorAll('select')){if(!s.value){$('sdmsg').textContent='Choose a slot for every filament.';return}slots[s.dataset.fil]=s.value}
  if(!$('sdbed').checked||!$('sdplate').checked){$('sdmsg').textContent='Tick both boxes under the camera picture first: the bed is empty, and the right plate is on it.';return}
  if(!t){$('sdmsg').textContent='Say when it must be finished.';return}
  if(!confirm('Wake Up & Ready: have '+j.name+' finished by '+t+'? The print starts by itself, also with nobody here.'))return;
  for(const i of ['sdchk','sdgo','sdwk'])$(i).disabled=true;$('sdmsg').textContent='Checking';
  try{const [c,a]=await post('/api/jobs/'+j.id+'/wake',{slots,bed_clear:true,build_plate:j.plan.build_plate,timelapse:$('sdtl').checked,bed_level:$('sdlv').checked,ready_by:t});
    if(a.ok){$('sd').close();toast(a.msg)}else $('sdmsg').textContent=(a.msg||'Not set').split('\\n').filter(x=>!x.startsWith('DRY RUN')).join('\\n')}
  catch(x){$('sdmsg').textContent='The PC is not answering.'}
  for(const i of ['sdchk','sdgo','sdwk'])$(i).disabled=false;pollJob()};
$('vwakex').onclick=async()=>{if(!jobNow||!confirm('Cancel Wake Up & Ready for '+jobNow.name+'?'))return;try{const [c,a]=await post('/api/jobs/'+jobNow.id+'/wake',{cancel:true});toast(a.msg)}catch(x){toast('The PC is not answering')}pollJob()};'''),
     ('''['models','prepare','preview','watch','control','filament','inventory','settings'].includes(t0)''',
      '''['models','prepare','preview','watch','control','filament','inventory','history','settings'].includes(t0)''')]
R = [(a.replace('\n', nl), b.replace('\n', nl)) for a, b in R]
for old, new in R:
    n = s.count(old)
    if n != 1:
        sys.exit('NOT APPLIED: %d matches for: %s' % (n, old[:70].replace(nl, ' ')))
for old, new in R:
    s = s.replace(old, new)
io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('applied', len(R), 'changes;', len(s), 'chars')
