"""One-off edit (already applied): "Printer setup" in Settings. The printer's address, serial number and access code are
typed on the page and kept in this PC's own ~/.bambu.local.env; the access code is never sent back to a browser.
Printer Spirit (Hermes) gets an on/off switch. Run: python -I setup_edit.py server.py index.html demo.js"""
import io
import sys

srv, page, demo = sys.argv[1:4]


def load(p):
    return io.open(p, encoding='utf-8', newline='').read()


def save(p, s):
    io.open(p, 'w', encoding='utf-8', newline='').write(s)


def once(s, old, new):
    assert s.count(old) == 1, (old[:60], s.count(old))
    return s.replace(old, new)


# ---------------------------------------------------------------- server
s = load(srv)
NL = '\r\n' if '\r\n' in s else '\n'
fix = lambda t: t.replace('\n', NL)

s = once(s, fix('import commands  # noqa: E402\n'), fix('''import commands  # noqa: E402

if os.environ.get('HANDY_LOCAL_ENV'):         # tests: a copy keeps its printer settings in its own file, never this PC's
    bambu.LOCAL_ENV = os.environ['HANDY_LOCAL_ENV']

    def _read_env():
        cfg = {}
        for envf in (os.path.join(bambu.ROOT, '.bambu.env'), bambu.LOCAL_ENV):
            if os.path.exists(envf):
                for line in open(envf, encoding='utf-8'):
                    m = re.match(r'\\s*(BAMBU_\\w+)\\s*=\\s*"?([^"\\r\\n]*)"?', line)
                    if m:
                        cfg[m.group(1)] = m.group(2).strip()
        return cfg
    bambu.read_env = _read_env
'''))

SETUP = fix('''def hermes_exe():
    """Hermes for Printer Spirit: None when it is switched off in Settings or not installed. The program is `hermes` on the
    PATH, or the full path under "hermes" in the settings file of this server (set by hand, never from the web)."""
    if AUTH.d.get('spirit') is False:
        return None
    p = str(AUTH.d.get('hermes') or '')
    return p if p and os.path.isfile(p) else shutil.which('hermes')


def setup_view():
    """What Settings shows about the printer connection. The access code never leaves this PC."""
    c = bambu.read_env()
    serial, l = c.get('BAMBU_SERIAL') or '', PRINTER.link
    p = str(AUTH.d.get('hermes') or '')
    return {'ip': c.get('BAMBU_IP') or '', 'serial': serial[-4:], 'has_code': bool(c.get('BAMBU_ACCESS_CODE')),
            'spirit': AUTH.d.get('spirit') is not False, 'hermes_found': bool((p and os.path.isfile(p)) or shutil.which('hermes')),
            'connected': bool(l and time.time() - l.last < 180)}


def setup_save(d, who):
    """Printer address, serial number, access code (only the ones given) and the Printer Spirit switch. -> (ok, message)"""
    now = bambu.read_env()
    ip, serial, code = (str(d.get(k) or '').strip() for k in ('ip', 'serial', 'code'))
    if ip == (now.get('BAMBU_IP') or ''):
        ip = ''
    if ip and not (re.fullmatch(r'\\d{1,3}(\\.\\d{1,3}){3}', ip) and all(int(x) < 256 for x in ip.split('.'))):
        return False, 'The address must look like 192.168.1.50'
    if serial and not re.fullmatch(r'[0-9A-Za-z]{10,20}', serial):
        return False, 'The serial number is 10 to 20 letters and digits'
    if code and not re.fullmatch(r'[0-9A-Za-z]{6,12}', code):
        return False, 'The access code is the 8 characters shown on the printer'
    done = []
    if ip or serial or code:
        if PRINTER.view().get('state') in ('RUNNING', 'PAUSE', 'PREPARE'):
            return False, 'A print is running: change the printer connection when it is done'
        for k, v in (('BAMBU_IP', ip), ('BAMBU_SERIAL', serial.upper()), ('BAMBU_ACCESS_CODE', code)):
            if v:
                bambu.save_local(k, v)
        if ip:
            bambu.save_local('BAMBU_MAC', '')     # another address: the network card is learned again after the next login
        bambu.save_local('BAMBU_MODE', 'lan')
        l, PRINTER.link = PRINTER.link, None      # connect again with the new values
        try:
            if l:
                l.close()
        except Exception:
            pass
        done.append('printer connection (%s)' % ', '.join(n for n, v in (('address', ip), ('serial', serial), ('access code', code)) if v))
    if isinstance(d.get('spirit'), bool):
        with AUTH.lock:
            AUTH.d['spirit'] = d['spirit']
            AUTH._save()
        done.append('Printer Spirit ' + ('on' if d['spirit'] else 'off'))
    if not done:
        return False, 'Nothing to change'
    print(time.strftime('%Y-%m-%d %H:%M:%S'), 'setup:', '; '.join(done), 'by', who, flush=True)
    return True, 'Saved: %s.%s' % ('; '.join(done), ' The printer connects within a minute.' if ip or serial or code else '')


''')
s = once(s, 'class FirstLayer:', SETUP + 'class FirstLayer:')
assert s.count("exe = shutil.which('hermes')") == 2
s = s.replace("exe = shutil.which('hermes')", 'exe = hermes_exe()')
s = once(s, "return False, 'Hermes is not installed on this PC'", "return False, 'Printer Spirit is switched off in Settings, or Hermes is not installed on this PC'")
s = once(s, fix("        if path == '/api/chat':\n            return self.out(200, CHAT.view())\n"),
         fix("        if path == '/api/setup':\n            return self.out(200, setup_view())\n        if path == '/api/chat':\n            return self.out(200, CHAT.view())\n"))
s = once(s, "        if self.path == '/api/inventory':     # Inventory tab: a new spool",
         fix("        if self.path == '/api/setup':         # Settings: printer connection, Printer Spirit on/off\n"
             "            ok, msg = setup_save(d, AUTH.name(self.token()) or '')\n"
             "            return self.out(200 if ok else 409, {'ok': ok, 'msg': msg})\n") +
         "        if self.path == '/api/inventory':     # Inventory tab: a new spool")
save(srv, s)

# ---------------------------------------------------------------- page
s = load(page)
s = once(s, '''    <section><div class="ph"><span>Display</span></div>''', '''    <section><div class="ph"><span>Printer setup</span><span class="dim" id="pscon"></span></div><div class="pb" id="ps">
      <p class="dim" style="margin-top:0">The printer must be in LAN Only mode with Developer Mode on. Its address, serial number and access code are on the printer's screen, under Settings. Leave a field empty to keep what is saved.</p>
      <label>Printer address (IP)<input id="psip" inputmode="decimal" autocomplete="off" placeholder="192.168.1.50"></label>
      <label>Serial number<input id="pssn" autocomplete="off" autocapitalize="characters"></label>
      <label>Access code<input id="pscode" type="password" autocomplete="new-password"></label>
      <div class="row"><button id="pssave" class="main">Save and connect</button></div><p class="dim" id="psmsg"></p>
      <div class="opt"><span id="pshl">Printer Spirit<small id="pshm"></small></span><button class="sw" id="psh" role="switch" aria-checked="false" aria-labelledby="pshl"></button></div>
    </div></section>
    <section><div class="ph"><span>Display</span></div>''')
s = once(s, "#hq{margin-bottom:10px}", "#ps label{display:block;font-size:13px;color:var(--dim);margin:8px 0}#ps input{display:block;width:100%;margin-top:4px}#ps .row{margin:10px 0 4px}#pshl small{display:block;color:var(--dim);font-weight:400}\n#hq{margin-bottom:10px}")
s = once(s, "if(n=='inventory')invLoad();", "if(n=='inventory')invLoad();if(n=='settings')setupLoad();")
s = once(s, "$('hq').oninput=hisDraw;", """$('hq').oninput=hisDraw;
/* Settings: printer connection. The access code is only ever sent to the PC, never read back */
async function setupLoad(){let s;try{s=await getj('/api/setup')}catch(x){return}
  $('psip').value=s.ip;$('pssn').value='';$('pssn').placeholder=s.serial?'saved, ends in '+s.serial:'on the printer screen';
  $('pscode').value='';$('pscode').placeholder=s.has_code?'saved, type a new one to change it':'8 characters';
  $('pscon').textContent=s.connected?'Connected':'Not connected';$('psh').setAttribute('aria-checked',s.spirit&&s.hermes_found);$('psh').disabled=!s.hermes_found;
  $('pshm').textContent=s.hermes_found?'Chat and the first-layer check, answered by Hermes on the PC':'Hermes is not installed on the PC: no chat and no first-layer check'}
$('pssave').onclick=async()=>{const b={};for(const [k,id] of [['ip','psip'],['serial','pssn'],['code','pscode']]){const v=$(id).value.trim();if(v)b[k]=v}
  $('pssave').disabled=true;try{const [c,j]=await post('/api/setup',b);$('psmsg').textContent=j.msg||'';if(c==200)setTimeout(setupLoad,1500)}catch(x){$('psmsg').textContent='The PC is not answering'}$('pssave').disabled=false};
$('psh').onclick=async()=>{try{const [c,j]=await post('/api/setup',{spirit:$('psh').getAttribute('aria-checked')!='true'});toast(j.msg||'')}catch(x){}setupLoad()};""")
save(page, s)

# ---------------------------------------------------------------- demo
s = load(demo)
s = once(s, "    if(p=='/api/chat')return J(CH);", "    if(p=='/api/chat')return J(CH);\n    if(p=='/api/setup')return J({ip:'192.168.1.50',serial:'1234',has_code:true,spirit:true,hermes_found:true,connected:true});")
save(demo, s)
print('ok')
