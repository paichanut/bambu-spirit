#!/usr/bin/env python3
"""Direct LAN control of the Bambu Lab P2S ("Pai P2S") - no Bambu Studio clicking.

  python bambu.py status [--json] [--raw]
  python bambu.py snapshot [-o file.jpg]
  python bambu.py send <file.gcode.3mf> --plate N --ams-map 0,2 [--no-ams] [--bed-level] [--no-timelapse] --yes   (timelapse is on unless --no-timelapse)
  python bambu.py speed silent|standard|sport|ludicrous
  python bambu.py pause|resume|stop --yes
  python bambu.py light on|off
  Add --dry-run to any command that changes something: it reads the printer, prints the payload, sends nothing.

Secrets (IP, serial, access code) come from <project>\\.bambu.env if present
(BAMBU_IP=, BAMBU_SERIAL=, BAMBU_ACCESS_CODE=), else from Bambu Studio's own config.
They are never printed: every output line goes through redact().
"""
import argparse, ftplib, json, os, re, socket, ssl, subprocess, sys, time, zipfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
SECRETS = []


def redact(s):
    s = str(s)
    for x in SECRETS:
        if x:
            s = s.replace(x, '***')
    return s


def say(*a):
    print(redact(' '.join(str(x) for x in a)), flush=True)


def die(msg, code=1):
    say('ERROR', msg)
    sys.exit(code)


# ---------------------------------------------------------------- config
def read_env():
    """Shared Q: settings, then this PC's own ~/.bambu.local.env on top (e.g. BAMBU_MODE=lan where the printer is on the LAN)."""
    cfg = {}
    for envf in (os.path.join(ROOT, '.bambu.env'), os.path.join(os.path.expanduser('~'), '.bambu.local.env')):
        if os.path.exists(envf):
            for line in open(envf, encoding='utf-8'):
                m = re.match(r'\s*(BAMBU_\w+)\s*=\s*"?([^"\r\n]*)"?', line)
                if m:
                    cfg[m.group(1)] = m.group(2).strip()
    return cfg


def studio_serial():
    p = os.path.join(os.environ.get('APPDATA', ''), 'BambuStudio', 'BambuStudio.conf')
    raw = open(p, encoding='utf-8').read()
    j = json.loads(raw[:raw.rfind('}') + 1])
    for key in ('access_code', 'user_access_code'):
        for sn in (j.get(key) or {}):
            return sn
    return None


def use_cloud():
    """Cloud mode when forced (BAMBU_MODE=cloud) or when there is a cloud token but no LAN IP."""
    c = read_env()
    if c.get('BAMBU_MODE') == 'cloud':
        return True
    if c.get('BAMBU_MODE') == 'lan':
        return False
    return bool(c.get('BAMBU_CLOUD_TOKEN')) and not c.get('BAMBU_IP')


def load_cloud_cfg():
    c = read_env()
    tok, uid = c.get('BAMBU_CLOUD_TOKEN'), c.get('BAMBU_CLOUD_UID')
    serial = c.get('BAMBU_SERIAL') or studio_serial()
    host = c.get('BAMBU_CLOUD_HOST') or 'us.mqtt.bambulab.com'
    if not (tok and uid and serial):
        die('cloud mode needs BAMBU_CLOUD_TOKEN and BAMBU_CLOUD_UID in .bambu.env (run cloud_login.py)')
    SECRETS.extend([tok, serial, uid])
    return host, serial, 'u_' + uid, tok


def load_cfg():
    cfg = read_env()
    ip, serial, code = cfg.get('BAMBU_IP'), cfg.get('BAMBU_SERIAL'), cfg.get('BAMBU_ACCESS_CODE')
    if not (ip and serial and code):
        p = os.path.join(os.environ.get('APPDATA', ''), 'BambuStudio', 'BambuStudio.conf')
        if not os.path.exists(p):
            die('no .bambu.env and no BambuStudio.conf')
        raw = open(p, encoding='utf-8').read()
        j = json.loads(raw[:raw.rfind('}') + 1])
        for key in ('access_code', 'user_access_code'):
            d = j.get(key) or {}
            for sn, ac in d.items():
                if ac and not code:
                    serial, code = serial or sn, ac
        if not ip:
            m = re.search(r'"dev_ip"\s*:\s*"([0-9.]+)"', raw)
            ip = m.group(1) if m else None
    if not (ip and serial and code):
        die('missing ip/serial/access code (ip=%s serial=%s code=%s)' % (bool(ip), bool(serial), bool(code)))
    SECRETS.extend([code, serial])
    return ip, serial, code


# ---------------------------------------------------------------- finding the printer again
LOCAL_ENV = os.path.join(os.path.expanduser('~'), '.bambu.local.env')


def arp_table():
    """{mac: ip} of what this PC has talked to lately"""
    try:
        t = subprocess.run(['arp', '-a'], capture_output=True, text=True, errors='replace', timeout=15, stdin=subprocess.DEVNULL,
                           creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)).stdout
    except Exception:
        return {}
    return {m[1].lower(): m[0] for m in re.findall(r'(\d+\.\d+\.\d+\.\d+)\s+((?:[0-9a-fA-F]{2}-){5}[0-9a-fA-F]{2})', t)}


def save_local(key, value):
    """One setting in this PC's own ~/.bambu.local.env (never the shared file)."""
    lines = open(LOCAL_ENV, encoding='utf-8').read().splitlines() if os.path.exists(LOCAL_ENV) else []
    lines = [x for x in lines if not re.match(r'\s*%s\s*=' % key, x)] + ['%s=%s' % (key, value)]
    tmp = '%s.%d.tmp' % (LOCAL_ENV, os.getpid())
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    os.replace(tmp, LOCAL_ENV)


def find_printer(old_ip):
    """The router gave the printer another address: look for its MAC on the same /24. -> new IP (saved) or None. ~3 s."""
    from concurrent.futures import ThreadPoolExecutor
    mac = (read_env().get('BAMBU_MAC') or '').lower()
    if not mac or not re.fullmatch(r'\d+\.\d+\.\d+\.\d+', old_ip or ''):
        return None
    net = old_ip.rsplit('.', 1)[0]

    def knock(i):
        s = socket.socket(); s.settimeout(1)
        try:
            s.connect(('%s.%d' % (net, i), 8883))
            return '%s.%d' % (net, i)
        except OSError:
            return None
        finally:
            s.close()
    with ThreadPoolExecutor(64) as ex:
        up = [x for x in ex.map(knock, range(1, 255)) if x]
    ip = arp_table().get(mac)
    if ip not in up:
        return None
    if ip != old_ip:
        save_local('BAMBU_IP', ip)
    return ip


def remember_mac(ip):
    """Once, after a good login: note which network card the printer has."""
    if not read_env().get('BAMBU_MAC'):
        mac = {v: k for k, v in arp_table().items()}.get(ip)
        if mac:
            save_local('BAMBU_MAC', mac)


# ---------------------------------------------------------------- MQTT
def deep_merge(a, b):
    for k, v in b.items():
        if isinstance(v, dict) and isinstance(a.get(k), dict):
            deep_merge(a[k], v)
        else:
            a[k] = v
    return a


class Printer:
    def __init__(self):
        import paho.mqtt.client as mqtt
        self.cloud = use_cloud()
        if self.cloud:
            self.ip, self.serial, user, pw = load_cloud_cfg()
            self.code = None
        else:
            self.ip, self.serial, self.code = load_cfg()
            user, pw = 'bblp', self.code
        self.state, self.replies, self.got_full = {}, [], False
        try:
            self.c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id='claude-cli-%d' % os.getpid())
        except AttributeError:
            self.c = mqtt.Client(client_id='claude-cli-%d' % os.getpid())
        self.c.username_pw_set(user, pw)
        ctx = ssl.create_default_context()
        if not self.cloud:  # printer uses a self-signed cert on LAN; the cloud broker has a real one
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
        self.c.tls_set_context(ctx)
        self.c.on_message = self._on_msg
        self.connected = False
        self.c.on_connect = self._on_connect

    def _on_connect(self, c, u, flags, rc, *a):
        rc = getattr(rc, 'value', rc)
        self.connected = (rc == 0)
        self.rc = rc
        if self.connected:
            c.subscribe('device/%s/report' % self.serial)

    def _on_msg(self, c, u, msg):
        try:
            d = json.loads(msg.payload)
        except Exception:
            return
        self.replies.append(d)
        deep_merge(self.state, d)
        if 'gcode_state' in d.get('print', {}) and len(d['print']) > 30:
            self.got_full = True

    def connect(self, timeout=10):
        self.rc = None
        try:
            self.c.connect(self.ip, 8883, keepalive=30)
        except (socket.error, OSError) as e:
            new = None if self.cloud else find_printer(self.ip)
            if new and new != self.ip:
                say('printer moved to %s' % new)
                self.ip = new
                return self.connect(timeout)
            die('cannot reach %s on 8883: %s' % ('Bambu cloud' if self.cloud else 'printer', e))
        self.c.loop_start()
        t = time.time()
        while time.time() - t < timeout and self.rc is None:
            time.sleep(0.1)
        if not self.connected:
            die('MQTT connect refused (rc=%s) - %s' % (self.rc, 'cloud token expired? run cloud_login.py' if self.cloud
                                                        else 'access code wrong or LAN access off'))
        if not self.cloud:
            remember_mac(self.ip)
        time.sleep(0.3)

    def publish(self, payload):
        self.c.publish('device/%s/request' % self.serial, json.dumps(payload), qos=1)

    def pushall(self, wait=8):
        self.publish({'pushing': {'sequence_id': '1', 'command': 'pushall', 'version': 1, 'push_target': 1}})
        t = time.time()
        while time.time() - t < wait and not self.got_full:
            time.sleep(0.1)
        time.sleep(0.5)
        return self.state

    def command(self, payload, wait=6):
        """Send a control command and return the printer's reply to it (matched by sequence_id), or None."""
        seq = str(int(time.time()) % 100000)
        top = next(iter(payload))
        payload[top]['sequence_id'] = seq
        n0 = len(self.replies)
        self.publish(payload)
        t = time.time()
        while time.time() - t < wait:
            for d in self.replies[n0:]:
                r = d.get(top, {})
                if r.get('sequence_id') == seq and r.get('command') == payload[top]['command']:
                    return r
            time.sleep(0.1)
        return None

    def close(self):
        try:
            self.c.loop_stop()
            self.c.disconnect()
        except Exception:
            pass


# ---------------------------------------------------------------- status
def hms_code(e):
    a, c = int(e.get('attr', 0)), int(e.get('code', 0))
    return '%04X-%04X-%04X-%04X' % (a >> 16, a & 0xFFFF, c >> 16, c & 0xFFFF)


SPEED = {1: 'Silent', 2: 'Standard', 3: 'Sport', 4: 'Ludicrous'}


def summarize(st):
    p = st.get('print', {})
    out = {}
    out['state'] = p.get('gcode_state')
    out['job'] = p.get('subtask_name')
    out['percent'] = p.get('mc_percent')
    out['layer'] = '%s/%s' % (p.get('layer_num'), p.get('total_layer_num')) if p.get('total_layer_num') is not None else None
    rem = p.get('mc_remaining_time')
    if rem is not None:
        out['remaining_min'] = rem
        out['eta'] = time.strftime('%H:%M', time.localtime(time.time() + int(rem) * 60)) if rem else None
    out['speed'] = SPEED.get(p.get('spd_lvl'), p.get('spd_lvl'))
    out['stage'] = p.get('mc_print_stage')
    out['stg_cur'] = p.get('stg_cur')

    def t(k):
        v = p.get(k)
        return round(v) if isinstance(v, (int, float)) else v
    nozzle, nozzle_t = t('nozzle_temper'), t('nozzle_target_temper')
    # newer firmware (H2D/P2S style) can put extruder temps in device.extruder.info[].temp (low 16 bits = current, high = target)
    ext = (p.get('device') or {}).get('extruder', {}).get('info') if isinstance(p.get('device'), dict) else None
    if nozzle is None and ext:
        v = ext[0].get('temp')
        if isinstance(v, int):
            nozzle, nozzle_t = v & 0xFFFF, v >> 16
    out['nozzle'] = '%s/%s' % (nozzle, nozzle_t)
    out['bed'] = '%s/%s' % (t('bed_temper'), t('bed_target_temper'))
    if p.get('chamber_temper') is not None:
        out['chamber'] = t('chamber_temper')
    ams = p.get('ams') or {}
    slots = []
    tray_now = ams.get('tray_now')
    for unit in ams.get('ams', []) or []:
        for tr in unit.get('tray', []) or []:
            sid = int(unit.get('id', 0)) * 4 + int(tr.get('id', 0))
            name = '%s%d' % (chr(ord('A') + int(unit.get('id', 0))), int(tr.get('id', 0)) + 1)
            if not tr.get('tray_type'):
                slots.append({'slot': name, 'index': sid, 'empty': True})
                continue
            slots.append({'slot': name, 'index': sid, 'type': tr.get('tray_type'),
                          'color': (tr.get('tray_color') or '')[:6], 'remain': tr.get('remain'),
                          'name': tr.get('tray_sub_brands') or tr.get('tray_id_name') or '',
                          'active': str(sid) == str(tray_now)})
    out['ams'] = slots
    vt = p.get('vt_tray')
    if isinstance(vt, dict) and vt.get('tray_type'):
        out['external_spool'] = vt.get('tray_type')
    out['mapping'] = p.get('mapping') or []          # AMS index per filament of the running job
    out['hms'] = [hms_code(e) for e in p.get('hms', []) or []]
    pe = p.get('print_error')
    out['print_error'] = ('%08X' % pe) if pe else None
    lights = {l.get('node'): l.get('mode') for l in p.get('lights_report', []) or []}
    if lights:
        out['lights'] = lights
    out['wifi'] = p.get('wifi_signal')
    ips = []
    for n in ((p.get('net') or {}).get('info') or []):
        v = n.get('ip')
        if isinstance(v, int) and v:
            ips.append(socket.inet_ntoa(v.to_bytes(4, 'little')))
    if ips:
        out['printer_ip'] = ips[0]
    out['sdcard'] = p.get('sdcard')
    return out


def cmd_status(a):
    pr = Printer()
    pr.connect()
    st = pr.pushall()
    pr.close()
    if not st.get('print'):
        die('connected but no report received')
    if a.raw:
        say(json.dumps(st, indent=1, ensure_ascii=False))
        return
    s = summarize(st)
    if a.json:
        say(json.dumps(s, ensure_ascii=False))
        return
    say('State: %s   Job: %s' % (s['state'], s['job'] or '-'))
    line = 'Progress: %s%%   Layer: %s' % (s['percent'], s['layer'])
    if s.get('remaining_min'):
        line += '   Left: %dh%02dm   ETA: %s' % (s['remaining_min'] // 60, s['remaining_min'] % 60, s['eta'])
    say(line + '   Speed: %s' % s['speed'])
    say('Temps: nozzle %s  bed %s%s' % (s['nozzle'], s['bed'], ('  chamber %s' % s['chamber']) if 'chamber' in s else ''))
    for sl in s['ams']:
        if sl.get('empty'):
            say('  AMS %s: empty' % sl['slot'])
        else:
            say('  AMS %s: %s #%s %s remain %s%%%s' % (sl['slot'], sl['type'], sl['color'], sl['name'], sl['remain'],
                                                     '  <- in use' if sl['active'] else ''))
    if s.get('external_spool'):
        say('  External spool: %s' % s['external_spool'])
    say('HMS: %s   print_error: %s' % (', '.join(s['hms']) or 'none', s['print_error'] or 'none'))
    if s.get('lights'):
        say('Lights: %s' % s['lights'])
    say('Link: %s%s' % ('Bambu cloud' if use_cloud() else 'LAN', ('   printer IP: %s' % s['printer_ip']) if s.get('printer_ip') else ''))


# ---------------------------------------------------------------- camera
def find_ffmpeg():
    from shutil import which
    f = read_env().get('BAMBU_FFMPEG')          # this PC's ~/.bambu.local.env: Hermes is a packaged app with its own PATH and LOCALAPPDATA
    if f and os.path.exists(f):
        return f
    f = which('ffmpeg')
    if f:
        return f
    for base in dict.fromkeys(os.path.join(x, 'Microsoft', 'WinGet', 'Packages') for x in (
            os.environ.get('LOCALAPPDATA', ''), os.path.join(os.path.expanduser('~'), 'AppData', 'Local'))):
        if not os.path.isdir(base):
            continue
        for d in os.listdir(base):
            if 'FFmpeg' in d:
                for r, _, fs in os.walk(os.path.join(base, d)):
                    if 'ffmpeg.exe' in fs:
                        return os.path.join(r, 'ffmpeg.exe')
    die('ffmpeg not found')


def cmd_snapshot(a):
    if use_cloud():
        die('snapshot needs LAN access to the printer (RTSPS port 322) - set BAMBU_IP in .bambu.env')
    ip, serial, code = load_cfg()
    out = a.output or os.path.join(ROOT, 'captures', time.strftime('snap_%Y%m%d_%H%M%S.jpg'))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    url = 'rtsps://bblp:%s@%s:322/streaming/live/1' % (code, ip)
    args = [find_ffmpeg(), '-hide_banner', '-loglevel', 'error', '-y', '-rtsp_transport', 'tcp',
            '-timeout', '15000000', '-tls_verify', '0',   # self-signed printer certificate; ffmpeg 9 checks by default
            '-i', url, '-frames:v', '1', '-q:v', '2', out]
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=40)
    except subprocess.TimeoutExpired:
        die('camera timed out (is "LAN Only Liveview" on in the printer settings?)')
    if r.returncode != 0 or not os.path.exists(out) or os.path.getsize(out) < 1000:
        die('camera failed: %s' % (r.stderr.strip()[-400:] or r.returncode))
    say('saved %s (%d KB)' % (out, os.path.getsize(out) // 1024))


# ---------------------------------------------------------------- FTPS + print
class ImplicitFTPS(ftplib.FTP_TLS):
    """Implicit TLS on 990, and data channels reuse the control TLS session (vsftpd demands it)."""
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self._sock = None

    @property
    def sock(self):
        return self._sock

    @sock.setter
    def sock(self, value):
        if value is not None and not isinstance(value, ssl.SSLSocket):
            value = self.context.wrap_socket(value)
        self._sock = value

    def ntransfercmd(self, cmd, rest=None):
        conn, size = ftplib.FTP.ntransfercmd(self, cmd, rest)
        if self._prot_p:
            conn = self.context.wrap_socket(conn, server_hostname=self.host, session=self.sock.session)
        return conn, size


def ftps_upload(ip, code, local, remote_name):
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    ctx.maximum_version = ssl.TLSVersion.TLSv1_2     # P2S: TLS 1.3 uploads are cut off (Bambuddy issue 1401)
    f = ImplicitFTPS(context=ctx, timeout=60)
    f.connect(ip, 990)
    f.login('bblp', code)
    f.prot_p()
    size = os.path.getsize(local)
    problem = None
    with open(local, 'rb') as fh:
        try:
            f.storbinary('STOR /' + remote_name, fh, blocksize=64 * 1024)
        except ftplib.Error as e:                    # some P2S firmware answers 426 although the file arrived: the size decides
            problem = e
    try:
        remote_size = f.size('/' + remote_name)
    except Exception:
        remote_size = None
    try:
        f.quit()
    except Exception:
        pass
    if remote_size != size:
        die('upload not confirmed: printer has %s bytes, file has %s (%s)' % (remote_size, size, problem or 'no FTP error'))
    return size


def need_yes(a, what):
    if not a.yes:
        die('%s changes the real printer - add --yes (only when the user asked for it in chat)' % what)


def report_reply(r, what):
    if r is None:
        say('%s: sent, but no reply from printer within timeout (if nothing happened, Developer Mode is probably off)' % what)
        return 2
    res = str(r.get('result', '')).lower()
    if res and res not in ('success', 'ok'):
        say('%s: REFUSED result=%s reason=%s err=%s' % (what, r.get('result'), r.get('reason'), r.get('err_code')))
        return 3
    say('%s: ok (result=%s)' % (what, r.get('result') or 'n/a'))
    return 0


def read_slice(path, plate):
    """What a sliced .gcode.3mf needs: total filaments, the used ones, nozzle, plate type."""
    with zipfile.ZipFile(path) as z:
        if 'Metadata/plate_%d.gcode' % plate not in z.namelist():
            die('plate %d is not sliced in this file (no G-code inside)' % plate)
        cfg = json.loads(z.read('Metadata/project_settings.config'))
        info = {'total': len(cfg.get('filament_colour') or []), 'used': {}, 'nozzle': None, 'bed': cfg.get('curr_bed_type')}
        for pl in ET.fromstring(z.read('Metadata/slice_info.config')).iter('plate'):
            meta = {m.get('key'): m.get('value') for m in pl.findall('metadata')}
            if meta.get('index') != str(plate):
                continue
            info['nozzle'] = (meta.get('nozzle_diameters') or '').split(',')[0]
            info['minutes'], info['grams'] = int(float(meta.get('prediction') or 0)) // 60, meta.get('weight')
            info['objects'] = [[int(o.get('identify_id')), o.get('name')] for o in pl.findall('object')]
            for f in pl.findall('filament'):
                info.setdefault('weights', []).append(round(float(f.get('used_g') or 0), 2))
                info['used'][int(f.get('id'))] = (f.get('type') or '', (f.get('color') or '').lstrip('#')[:6])
    if not info['used']:
        die('slice_info has no filaments for plate %d' % plate)
    return info


def remember_job(name, info):
    """Grams, time, colours and objects of a job sent over LAN, for the finish card and Pai Handy (the cloud no longer knows them)."""
    path = os.path.join(ROOT, 'captures', 'lan_jobs.json')
    try:
        jobs = json.load(open(path, encoding='utf-8'))
    except Exception:
        jobs = {}
    jobs.pop(name, None)
    jobs[name] = {'at': time.strftime('%Y-%m-%d %H:%M'), 'grams': float(info.get('grams') or 0), 'hours': (info.get('minutes') or 0) / 60,
                  'colors': [[c, t.upper()] for t, c in info['used'].values()], 'weights': info.get('weights', []), 'objects': info.get('objects', [])}
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(dict(list(jobs.items())[-50:]), f, ensure_ascii=False, indent=1)
    os.replace(path + '.tmp', path)


def ams_maps(m):
    """CLI list -> (ams_mapping, ams_mapping2). -1 unused, 254 external spool, else AMS*4+slot."""
    flat = [-1 if x >= 254 else x for x in m]
    two = [{'ams_id': 255, 'slot_id': 255} if x < 0 else {'ams_id': 255, 'slot_id': 0} if x >= 254
           else {'ams_id': x // 4, 'slot_id': x % 4} for x in m]
    return flat, two


def print_payload(remote, name, plate, m, bed_level, timelapse):
    task = str(int(time.time() * 1000) % 2147483647 or 1)
    flat, two = ams_maps(m)
    return {'print': {
        'command': 'project_file', 'param': 'Metadata/plate_%d.gcode' % plate, 'url': 'ftp:///%s' % remote, 'file': remote,
        'md5': '', 'subtask_name': name, 'bed_type': 'auto', 'timelapse': bool(timelapse),
        'bed_leveling': bool(bed_level), 'auto_bed_leveling': 1 if bed_level else 2,       # 2 = the printer decides
        'flow_cali': False, 'extrude_cali_flag': 0, 'extrude_cali_manual_mode': 0, 'nozzle_offset_cali': 0,
        'vibration_cali': False, 'layer_inspect': False, 'use_ams': any(0 <= x < 254 for x in m),
        'ams_mapping': flat, 'ams_mapping2': two,
        'profile_id': '0', 'project_id': task, 'subtask_id': task, 'task_id': task}}


def cmd_send(a):
    if not a.dry_run:
        need_yes(a, 'send')
    if not os.path.exists(a.file):
        die('no such file: %s' % a.file)
    base = os.path.basename(a.file)
    if not base.endswith('.3mf'):
        die('expects a sliced .gcode.3mf (File > Export plate sliced file in Bambu Studio)')
    if use_cloud():
        die('send needs LAN access (FTPS upload) - set BAMBU_IP in .bambu.env')
    info = read_slice(a.file, a.plate)
    if a.no_ams:
        m = [254 if i + 1 in info['used'] else -1 for i in range(info['total'])]
    elif a.ams_map:
        m = [int(x) for x in a.ams_map.split(',')]
    else:
        die('give --ams-map (%d numbers, one per filament in the file) or --no-ams' % info['total'])
    if len(m) != info['total'] or any(x < -1 or 15 < x < 254 or x > 254 for x in m):
        die('--ams-map needs %d numbers: A1=0..A4=3, 254 external, -1 unused' % info['total'])
    pr = Printer()
    pr.connect()
    p = pr.pushall().get('print', {})
    s = summarize({'print': p})
    stop = []
    if s['state'] not in ('IDLE', 'FINISH', 'FAILED'):
        stop.append('printer is busy (%s)' % s['state'])
    if not p.get('sdcard'):
        stop.append('the printer reports no USB stick: FTPS can only store files on one')
    # 0300400C = "The task was canceled": stays in the report after a user's stop until the next job starts, not a fault
    canceled = s['state'] == 'FAILED' and s['print_error'] == '0300400C'
    # 0500-0100-0003-0004 = SD card nearly full: a warning, not a fault; the upload's size check below catches a real failure
    hms = [h for h in s['hms'] if not h.startswith('0500-0100-0003-0004')]
    if hms or (s['print_error'] and not canceled):
        stop.append('printer has codes: %s %s' % (' '.join(hms), s['print_error'] or ''))
    if info['nozzle'] and p.get('nozzle_diameter') and float(info['nozzle']) != float(p['nozzle_diameter']):
        stop.append('file is for a %s nozzle, printer has %s' % (info['nozzle'], p['nozzle_diameter']))
    slots = {x['index']: x for x in s['ams']}
    say('file: plate %d, %s min, %s g, nozzle %s, plate type %s' % (a.plate, info.get('minutes'), info.get('grams'), info['nozzle'], info['bed']))
    for i, (typ, col) in sorted(info['used'].items()):
        x = m[i - 1]
        if x < 0:
            stop.append('filament %d is used by the plate but mapped to -1' % i)
            continue
        if x == 254:
            say('  filament %d %s #%s -> external spool' % (i, typ, col))
            continue
        t = slots.get(x) or {}
        say('  filament %d %s #%s -> %s %s #%s' % (i, typ, col, t.get('slot', '?'), t.get('type', 'EMPTY'), t.get('color', '')))
        if t.get('type') != typ:
            stop.append('filament %d is %s but the slot has %s' % (i, typ, t.get('type', 'nothing')))
    remote = re.sub(r'[^\w.\-]', '_', base, flags=re.ASCII)
    payload = print_payload(remote, re.sub(r'(\.gcode)?\.3mf$', '', base), a.plate, m, a.bed_level, not a.no_timelapse)
    if a.dry_run:
        pr.close()
        say('DRY RUN, nothing uploaded or sent:', json.dumps(payload, ensure_ascii=False))
        say('would be refused now: ' + '; '.join(stop) if stop else 'all checks pass')
        return
    if stop:
        pr.close()
        die('not sending: ' + '; '.join(stop))
    say('uploading %s ...' % remote)
    say('uploaded %d KB' % (ftps_upload(pr.ip, pr.code, a.file, remote) // 1024))
    remember_job(payload['print']['subtask_name'], info)
    try:                                             # never let the speed plan stop a print
        import speed_plan
        st = speed_plan.write(payload['print']['subtask_name'], a.file, a.plate, on=not a.no_auto_speed)
        say('speed plan: %s' % (', '.join('layer %d %s' % (n, w) for n, w in st) or 'none'))
    except Exception as e:
        say('speed plan failed (print goes on): %s' % e)
    rc = report_reply(pr.command(payload, wait=10), 'print start')
    time.sleep(3)
    pr.state, pr.got_full = {}, False
    s = summarize(pr.pushall())
    pr.close()
    say('now: %s  job: %s  HMS: %s  print_error: %s' % (s['state'], s['job'], ', '.join(s['hms']) or 'none', s['print_error'] or 'none'))
    sys.exit(rc)


def control(a, payload, what, states=None):
    """Read the printer, check the state, then send the command (or only show it with --dry-run)."""
    pr = Printer()
    pr.connect()
    s = summarize(pr.pushall())
    why = ''
    if states and s['state'] not in states:
        why = 'printer is %s' % s['state']
    elif what == 'resume' and (s['hms'] or s['print_error']) and not a.fixed:
        why = 'printer shows %s %s - add --fixed only after the user says it is fixed' % (' '.join(s['hms']), s['print_error'] or '')
    if a.dry_run:
        pr.close()
        say('DRY RUN, nothing sent:', json.dumps(payload))
        say('would be refused now: ' + why if why else 'state allows it')
        return
    if why:
        pr.close()
        die('%s not sent: %s' % (what, why))
    rc = report_reply(pr.command(payload), what)
    pr.close()
    sys.exit(rc)


def simple_print_cmd(a, command):
    if not a.dry_run:
        need_yes(a, command)
    states = {'pause': ('RUNNING',), 'resume': ('PAUSE',), 'stop': ('RUNNING', 'PREPARE', 'PAUSE')}[command]
    control(a, {'print': {'command': command, 'param': ''}}, command, states)


def cmd_speed(a):
    lvl = {v.lower(): k for k, v in SPEED.items()}[a.level]
    control(a, {'print': {'command': 'print_speed', 'param': str(lvl)}}, 'speed ' + a.level, ('RUNNING', 'PREPARE', 'PAUSE'))


def cmd_light(a):
    control(a, {'system': {'command': 'ledctrl', 'led_node': 'chamber_light', 'led_mode': a.mode,
                           'led_on_time': 500, 'led_off_time': 500, 'loop_times': 0, 'interval_time': 0}}, 'light ' + a.mode)


def cmd_amsset(a):
    """Set what is loaded in an AMS slot (for spools without RFID): material, colour, temp range."""
    idx = {'PLA': 'GFL99', 'PETG': 'GFG99', 'TPU': 'GFU99', 'ABS': 'GFB99'}.get(a.type.upper(), 'GFL99')
    slot = {'A1': 0, 'A2': 1, 'A3': 2, 'A4': 3}[a.slot.upper()]
    pr = Printer()
    pr.connect()
    payload = {'print': {'command': 'ams_filament_setting', 'ams_id': 0, 'tray_id': slot, 'tray_info_idx': idx,
                         'tray_color': a.color.lstrip('#').upper() + 'FF', 'nozzle_temp_min': a.tmin, 'nozzle_temp_max': a.tmax,
                         'tray_type': a.type.upper(), 'sequence_id': '0'}}
    r = pr.command(payload)
    rc = report_reply(r, 'amsset %s %s %s' % (a.slot, a.type, a.color))
    pr.close()
    sys.exit(rc)


def main():
    ap = argparse.ArgumentParser(description='Bambu P2S LAN control')
    sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('status'); s.add_argument('--json', action='store_true'); s.add_argument('--raw', action='store_true')
    s = sub.add_parser('snapshot'); s.add_argument('-o', '--output')
    s = sub.add_parser('send'); s.add_argument('file'); s.add_argument('--plate', type=int, default=1)
    s.add_argument('--ams-map', help='comma list, one per filament in the slice: AMS index (A1=0..A4=3), -1 unused, 254 external')
    s.add_argument('--no-ams', action='store_true'); s.add_argument('--bed-level', action='store_true')
    s.add_argument('--no-auto-speed', action='store_true', help='no speed changes by layer (speed_plan.py) for this print')
    s.add_argument('--timelapse', action='store_true', help='default anyway (kept for old callers)')
    s.add_argument('--no-timelapse', action='store_true', help='user 2026-12-22: timelapse is on for every print unless this is given')
    s.add_argument('--yes', action='store_true'); s.add_argument('--dry-run', action='store_true')
    for c in ('pause', 'resume', 'stop'):
        s = sub.add_parser(c); s.add_argument('--yes', action='store_true'); s.add_argument('--dry-run', action='store_true')
        s.add_argument('--fixed', action='store_true', help='resume although a code is shown: the user said it is fixed')
    s = sub.add_parser('light'); s.add_argument('mode', choices=['on', 'off']); s.add_argument('--dry-run', action='store_true')
    s = sub.add_parser('speed'); s.add_argument('level', choices=[v.lower() for v in SPEED.values()]); s.add_argument('--dry-run', action='store_true')
    s = sub.add_parser('amsset'); s.add_argument('slot'); s.add_argument('type'); s.add_argument('color')
    s.add_argument('--tmin', type=int, default=190); s.add_argument('--tmax', type=int, default=220)
    a = ap.parse_args()
    if a.cmd == 'status': cmd_status(a)
    elif a.cmd == 'snapshot': cmd_snapshot(a)
    elif a.cmd == 'send': cmd_send(a)
    elif a.cmd in ('pause', 'resume', 'stop'): simple_print_cmd(a, a.cmd)
    elif a.cmd == 'light': cmd_light(a)
    elif a.cmd == 'speed': cmd_speed(a)
    elif a.cmd == 'amsset': cmd_amsset(a)


if __name__ == '__main__':
    main()
