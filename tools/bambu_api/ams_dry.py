r"""AMS drying through the printer's local (LAN) API. No Bambu Studio clicking.

  python ams_dry.py status
  python ams_dry.py start [--hours 12]     # always PLA, 45 C
  python ams_dry.py stop                 # start/stop --dry-run: show the payload, send nothing
  python ams_dry.py auto [--dry-run]     # Hermes job ams-auto-dry, every 5 min (owner's rule 12a)

auto: humidity over the limit (38 %) and not drying -> start PLA drying, 45 C for 12 h, without asking. A drying that this job
started is stopped as soon as the humidity is down to the target (30 %). Both numbers are set on the Settings tab of Pai Handy
(owner, 2026-12-21; before: start over 30 %, always the full 12 h). Same for every filament in the AMS.
  - a drying started by hand or in Bambu Studio is never stopped by this job.
  - also while printing, if the printer allows it (it refuses e.g. with filament at the AMS outlet). During a print
    a refusal is silent and it is tried again every 5 min.
  - a drying that somebody stopped is not restarted before the time it would have ended, or until the humidity has
    been at or under the limit once.
  - <project>\captures\no_auto_dry.flag switches it off.
  - prints nothing unless it started a drying, or could not while the printer is not printing (one message).
Success means the printer itself then reports a drying time, not just that the command was sent.
Payload: DevDryer::CtrlStartDrying / CtrlStopDrying in the BambuStudio source (mode 1 = on, 0 = off, duration in hours).
"""
import argparse, contextlib, io, json, os, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bambu  # noqa: E402

try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass
ROOT = bambu.ROOT
CAP = os.path.join(ROOT, 'captures')
LOG = os.path.join(CAP, 'watch.log')
FLAG = os.path.join(CAP, 'no_auto_dry.flag')
STATE = os.path.join(os.path.expanduser('~'), '.p2s_auto_dry.json')
IDLE_STATES = ('IDLE', 'FINISH', 'FAILED')
SETTINGS = os.path.join(CAP, 'auto_dry.json')   # {"limit": 38, "target": 30}; set on the Settings tab of Pai Handy
LIMIT, TARGET = 38, 30             # %, the same for every filament; used when nothing is set
LIMITS = tuple(range(20, 51))      # start drying over this
TARGETS = tuple(range(10, 46))     # stop drying at this; always under the limit
FILAMENT, TEMP, HOURS = 'PLA', 45, 12
MAX_TRIES = 3
NEED_SIGNATURE = 0x20000000        # bit in print.fun: control commands must be signed (Developer Mode off)
REASONS = {0: 'printer busy', 1: 'not enough power', 2: 'AMS busy', 3: 'filament is at the AMS outlet', 4: 'already starting',
           5: 'not possible in 2D mode', 6: 'already drying', 7: 'updating', 8: 'needs the AMS power adapter',
           9: 'drying is stopping', 10: 'filament at the AMS outlet, unload it by hand'}


def log(s, dry=False):
    try:
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write('%s [dry%s] %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), ' dry-run' if dry else '', bambu.redact(s)))
    except Exception:
        pass


def settings():
    """{'on': automatic drying on?, 'limit': start over this %, 'target': stop at this %}.
    One place for this job, Pai Handy and the humidity messages."""
    try:
        with open(SETTINGS, encoding='utf-8') as f:
            d = json.load(f)
        limit, target = d.get('limit'), d.get('target')
    except (OSError, ValueError, AttributeError):
        limit = target = None
    limit = limit if limit in LIMITS else LIMIT
    target = target if target in TARGETS else TARGET
    return {'on': not os.path.exists(FLAG), 'limit': limit, 'target': min(target, limit - 1)}


def set_on(on):
    if on:
        with contextlib.suppress(FileNotFoundError):
            os.remove(FLAG)
    else:
        with open(FLAG, 'w', encoding='utf-8') as f:
            f.write('switched off ' + time.strftime('%Y-%m-%d %H:%M:%S'))


def set_limit(limit=None, target=None):
    """Change one or both. ValueError when out of range or the target is not under the limit."""
    now = settings()
    limit = now['limit'] if limit is None else limit
    target = now['target'] if target is None else target
    if limit not in LIMITS or target not in TARGETS or target >= limit:
        raise ValueError('limit')
    with open(SETTINGS + '.tmp', 'w', encoding='utf-8') as f:
        json.dump({'limit': limit, 'target': target}, f)
    os.replace(SETTINGS + '.tmp', SETTINGS)


def read(pr):
    pr.got_full = False
    p = pr.pushall(wait=12).get('print', {})
    units = (p.get('ams') or {}).get('ams') or []
    u = units[0] if units else {}
    try:
        signed = bool(int(str(p.get('fun') or '0'), 16) & NEED_SIGNATURE)
    except ValueError:
        signed = False
    return {'state': (p.get('gcode_state') or '').upper(), 'ams': bool(units), 'ams_id': int(u.get('id') or 0),
            'left': int(u.get('dry_time') or 0), 'hum': int(float(u.get('humidity_raw') or -1)), 'temp': u.get('temp'),
            'why_not': [REASONS.get(r, 'reason %s' % r) for r in u.get('dry_sf_reason') or []],
            'limit': settings()['limit'], 'target': settings()['target'], 'signed': signed}


def payload(s, start, temp=TEMP, hours=HOURS, filament='PLA'):
    return {'print': {
        'command': 'ams_filament_drying', 'ams_id': s['ams_id'], 'mode': 1 if start else 0,
        'filament': filament if start else '', 'temp': temp if start else 0, 'duration': hours if start else 0,
        'humidity': 0, 'rotate_tray': False, 'cooling_temp': 45 if start else 0, 'close_power_conflict': False}}


def order(pr, s, start, temp=TEMP, hours=HOURS, filament='PLA'):
    """Send the command and wait until the printer reports the result. (ok, text)"""
    r = pr.command(payload(s, start, temp, hours, filament), wait=8)
    reply = 'no reply' if r is None else 'result=%s reason=%s err=%s' % (r.get('result'), r.get('reason'), r.get('err_code'))
    for _ in range(6):
        time.sleep(5)
        now = read(pr)
        if bool(now['left']) == start:
            return True, '%s, %d min on the timer' % (reply, now['left'])
    why = '; '.join(now['why_not'])
    if now['signed']:
        why = (why + '; ' if why else '') + 'Developer Mode looks off'
    return False, reply + (' (%s)' % why if why else '')


def load():
    try:
        return json.load(open(STATE, encoding='utf-8'))
    except Exception:
        return {}


def save(st):
    with open(STATE, 'w', encoding='utf-8') as f:
        json.dump(st, f)


def auto(pr, dry_run):
    s = read(pr)
    if not s['state'] or not s['ams']:
        return
    st, now = load(), time.time()
    if s['left']:                          # drying (started by anyone): remember when it should end
        mine = bool(st.get('auto'))        # only a drying this job started is stopped at the target
        if mine and 0 <= s['hum'] <= s['target'] and not os.path.exists(FLAG):
            if dry_run:
                log('would stop drying (humidity %d%%, target %d%%)' % (s['hum'], s['target']), True)
                return
            ok, text = order(pr, s, False)
            log('auto stop at %d%% (target %d%%): %s, %s' % (s['hum'], s['target'], 'OK' if ok else 'FAILED', text))
            if ok:
                save({})
                print('✅ AMS humidity %d%% (target %d%%): drying stopped.' % (s['hum'], s['target']))
                return
        if not dry_run:
            save({'until': now + s['left'] * 60, 'auto': mine})
        return
    if s['hum'] < 0 or os.path.exists(FLAG):
        return
    if s['hum'] <= s['limit']:
        if st and not dry_run:
            save({})
        return
    if now < st.get('until', 0) - 15 * 60:
        return                             # somebody stopped it early
    idle = s['state'] in IDLE_STATES
    if s['why_not'] and not idle:
        return                             # printing and the printer does not allow it now: next try in 5 min
    if dry_run:
        log('would start %s %d C %d h (humidity %d%%, over %d%%)' % (FILAMENT, TEMP, HOURS, s['hum'], s['limit']), True)
        return
    if s['why_not']:
        ok, text = False, '; '.join(s['why_not'])
    else:
        ok, text = order(pr, s, True)
    log('auto start %d C %d h: %s, %s' % (TEMP, HOURS, 'OK' if ok else 'FAILED', text))
    if ok:
        st = {'until': now + HOURS * 3600, 'auto': True}
        print('♨️ AMS humidity %d%% (over %d%%): drying started, %s %d °C, until %d%% or %d h.' % (
            s['hum'], s['limit'], FILAMENT, TEMP, s['target'], HOURS))
    elif idle:
        st['tries'] = st.get('tries', 0) + 1
        if st['tries'] == MAX_TRIES:
            print('⚠️ AMS humidity %d%% (over %d%%) but drying could not be started: %s. Still trying every 5 min.'
                  % (s['hum'], s['limit'], text))
    save(st)


def send(text):
    """Through notify-line-telegram.ps1 -> `hermes send`, so Hermes knows about it."""
    try:
        r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                            os.path.join(ROOT, 'notify-line-telegram.ps1'), '-Text', text, '-NoLine'],
                           capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=120, stdin=subprocess.DEVNULL)
        log('notify: ' + ' / '.join(r.stdout.split('\n')).strip()[-200:])
        return 'Telegram sent' in r.stdout
    except Exception as e:
        log('notify failed: %s' % e)
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('mode', choices=['status', 'start', 'stop', 'auto'])
    ap.add_argument('--temp', type=int, default=TEMP, choices=[TEMP]); ap.add_argument('--hours', type=int, default=HOURS)
    ap.add_argument('--filament', default=FILAMENT, choices=[FILAMENT]); ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    if a.mode == 'auto':
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                pr = bambu.Printer(); pr.connect()
                try:
                    auto(pr, a.dry_run)
                finally:
                    pr.close()
        except (Exception, SystemExit) as e:    # printer-watch reports connection problems; stay quiet here
            log('auto failed: %s %s' % (e, buf.getvalue().strip()[-200:]))
            return 0
        line = buf.getvalue().strip()
        if line and not send(line):
            print(line)                         # Hermes delivers the job's output itself then
        return 0
    pr = bambu.Printer(); pr.connect()
    try:
        s = read(pr)
        if a.mode == 'status':
            print('state %s  humidity %d%% (start over %d%%, stop at %d%%)  AMS %s C  drying: %s  cannot dry now: %s  Developer Mode: %s' % (
                s['state'], s['hum'], s['limit'], s['target'], s['temp'], '%d min left' % s['left'] if s['left'] else 'no',
                ', '.join(s['why_not']) or '-', 'looks off' if s['signed'] else 'looks on'))
            return 0
        if a.dry_run:
            print('DRY RUN, nothing sent: ' + json.dumps(payload(s, a.mode == 'start', a.temp, a.hours, a.filament)))
            return 0
        if a.mode == 'start' and s['state'] not in IDLE_STATES:
            print('printer is %s: not starting' % s['state'])
            return 1
        ok, text = order(pr, s, a.mode == 'start', a.temp, a.hours, a.filament)
        log('%s: %s, %s' % (a.mode, 'OK' if ok else 'FAILED', text))
        print('%s: %s - %s' % (a.mode, 'OK' if ok else 'FAILED', text))
        return 0 if ok else 1
    finally:
        pr.close()


if __name__ == '__main__':
    sys.exit(main())
