"""Every control command Pai Handy can send to the P2S: one place for payloads, limits and "allowed now?" checks.

build(act, arg, p) -> (payload, '') or (None, reason).   p = the printer's report ('print' part).   Nothing is sent from here.
Payloads follow the BambuStudio source (DeviceManager.cpp, DeviceCore/*.cpp, read 2026-12-20) and the P2S model file N7.json
(nozzle 0-300 C, bed 0-110 C). Which of them were really tried on the printer: see README.md.
"""
import re

ACTIVE = ('RUNNING', 'PREPARE', 'SLICING', 'PAUSE')
NOZZLE_MAX, BED_MAX = 300, 110
LEVELS = ('low', 'medium', 'high')
FILAMENTS = {'PLA': ('GFL99', 190, 240), 'PETG': ('GFG99', 220, 270), 'TPU': ('GFU99', 200, 250), 'ABS': ('GFB99', 240, 280),
             'ASA': ('GFB98', 240, 280), 'PLA-CF': ('GFL98', 190, 240), 'PA-CF': ('GFN98', 260, 300), 'PC': ('GFC99', 260, 280)}
FANS = {'part': 1, 'aux': 2, 'chamber': 3}
DETECTORS = {'spaghetti': ('spaghetti_detector', 7, 42), 'pileup': ('pileup_detector', 10, 43), 'clump': ('clump_detector', 13, 44),
             'airprint': ('airprint_detector', 16, 45)}                       # module, first bit in xcam.cfg, support bit in fun
SWITCHES = {'recovery': ('auto_recovery', 16, None), 'sound': ('sound_enable', 22, 8), 'tangle': ('filament_tangle_detect', 23, 9),
            'blob': ('nozzle_blob_detect', 24, 13), 'refill': ('auto_switch_filament', 18, None)}   # field, bit in cfg, support bit in fun


def bits(v, at, n=1):
    try:
        return (int(str(v or '0'), 16) >> at) & ((1 << n) - 1)
    except ValueError:
        return 0


def units(p):
    return (p.get('ams') or {}).get('ams') or []


def tray(p, slot):
    """'A2' -> (ams_id, slot_id, tray) ; 'EXT' -> (255, 0, external spool)"""
    if slot == 'EXT':
        v = p.get('vir_slot') or [p.get('vt_tray') or {}]
        return 255, 0, v[0]
    m = re.fullmatch(r'([A-D])([1-4])', slot)
    if m:
        a, s = ord(m[1]) - 65, int(m[2]) - 1
        for u in units(p):
            if int(u.get('id', -1)) == a:
                for t in u.get('tray') or []:
                    if int(t.get('id', -1)) == s:
                        return a, s, t
    return None


def mid_temp(t):
    lo, hi = int(t.get('nozzle_temp_min') or 0), int(t.get('nozzle_temp_max') or 0)
    return (lo + hi) // 2 if 150 <= lo <= hi <= NOZZLE_MAX else 0


def settings(p):
    """Current value of everything on the Settings tab. Only what this printer says it supports."""
    cfg, fun, x = p.get('cfg'), p.get('fun'), p.get('xcam') or {}
    xc = '%x' % int(x.get('cfg') or 0)
    out = {k: bool(bits(cfg, b)) for k, (_, b, s) in SWITCHES.items() if s is None or bits(fun, s)}
    det = {k: {'on': bool(bits(xc, b)), 'level': LEVELS[min(bits(xc, b + 1, 2), 2)]} for k, (_, b, s) in DETECTORS.items() if bits(fun, s)}
    r = {'switches': out, 'detectors': det, 'plate_check': bool(x.get('buildplate_marker_detector')),
         'record': bool(bits(cfg, 3)), 'timelapse': bool(bits(cfg, 5)), 'ams_insert': bool(bits(cfg, 0)), 'ams_powerup': bool(bits(cfg, 1)),
         'ams_remain': bool(bits(cfg, 17))}
    if bits(fun, 12):
        r['door'] = bits(cfg, 20, 2)
    if bits(fun, 62):
        r['heat_guard'] = bool(bits(cfg, 32, 2))
    if bits(p.get('fun2'), 4):
        r['purify'] = bits(cfg, 36, 2)
    return r


def extras(p):
    """Live values the plain summary does not have."""
    dev = p.get('device') or {}
    duct = dev.get('airduct') or {}
    fans = {}
    for part in duct.get('parts') or []:
        name = {v: k for k, v in FANS.items()}.get(int(part.get('id', 0)) >> 4)
        if name:
            fans[name] = int(part.get('state') or 0) & 0xFF
    ch = ((dev.get('ctc') or {}).get('info') or {}).get('temp')
    return {'fans': fans, 'duct': duct.get('modeCur'), 'ducts': [m.get('modeId') for m in duct.get('modeList') or []],
            'chamber': ch & 0xFFFF if isinstance(ch, int) else None, 'door_open': bool(bits(p.get('stat'), 23)),
            'nozzle_size': p.get('nozzle_diameter'), 'usb': bool(p.get('sdcard')), 'wifi': p.get('wifi_signal'),
            'loaded': {254: 'EXT', 255: None}.get(_int((p.get('ams') or {}).get('tray_now')), _slot(_int((p.get('ams') or {}).get('tray_now')))),
            'skipped': p.get('s_obj') or []}


def _int(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return 255


def _slot(n):
    return '%s%d' % (chr(65 + n // 4), n % 4 + 1) if 0 <= n < 16 else None


def build(act, arg, p):
    st = (p.get('gcode_state') or '').upper()
    active = st in ACTIVE
    no = lambda why: (None, why)
    pr = lambda **k: ({'print': k}, '')
    num = lambda s, lo, hi: int(s) if re.fullmatch(r'\d{1,3}', s) and lo <= int(s) <= hi else None
    onoff = {'on': True, 'off': False}.get(arg)

    # ---- allowed at any time
    if act == 'light' and onoff is not None:
        return {'system': {'command': 'ledctrl', 'led_node': 'chamber_light', 'led_mode': arg, 'led_on_time': 500, 'led_off_time': 500,
                           'loop_times': 1, 'interval_time': 1000}}, ''
    if act == 'speed' and arg in ('1', '2', '3', '4'):
        return pr(command='print_speed', param=arg) if active else no('Speed can only be changed during a print')
    if act in ('pause', 'resume', 'stop'):
        if st not in {'pause': ('RUNNING',), 'resume': ('PAUSE',), 'stop': ACTIVE}[act]:
            return no('Not possible right now (printer is %s)' % st)
        return pr(command=act, param='')
    if act == 'fan':
        name, _, v = arg.partition(':')
        v = num(v, 0, 100)
        if name not in extras(p)['fans'] or v is None or v % 10:
            return no('This fan cannot be set')
        return pr(command='set_fan', fan_index=FANS[name], speed=v)
    if act == 'duct' and arg.isdigit() and int(arg) in extras(p)['ducts']:
        return pr(command='set_airduct', modeId=int(arg), submode=-1)
    if act == 'switch':
        name, _, v = arg.partition(':')
        if name not in settings(p)['switches'] or v not in ('on', 'off'):
            return no('Not supported by this printer')
        k = {SWITCHES[name][0]: v == 'on'}
        if name == 'recovery':
            k['option'] = int(v == 'on')
        return pr(command='print_option', **k)
    if act == 'detector':
        name, _, v = arg.partition(':')
        if name == 'plate' and v in ('on', 'off'):
            mod, on, lvl = 'buildplate_marker_detector', v == 'on', ''
        elif name in settings(p)['detectors'] and v in ('off',) + LEVELS:
            mod, on, lvl = DETECTORS[name][0], v != 'off', '' if v == 'off' else v
        else:
            return no('Not supported by this printer')
        x = {'command': 'xcam_control_set', 'module_name': mod, 'control': on, 'enable': on, 'print_halt': True}
        if lvl:
            x['halt_print_sensitivity'] = lvl
        return {'xcam': x}, ''
    if act == 'door' and arg in ('0', '1', '2') and 'door' in settings(p):
        return {'system': {'command': 'set_door_stat', 'config': int(arg)}}, ''
    if act == 'heatguard' and onoff is not None and 'heat_guard' in settings(p):
        return pr(command='set_against_continued_heating_mode', enable=onoff)
    if act == 'purify' and arg in ('0', '1', '2') and 'purify' in settings(p):
        return pr(command='print_option', air_purification=int(arg))
    if act in ('record', 'timelapse') and onoff is not None:
        return {'camera': {'command': 'ipcam_record_set' if act == 'record' else 'ipcam_timelapse', 'control': 'enable' if onoff else 'disable'}}, ''
    if act == 'amsread':
        name, _, v = arg.partition(':')
        s = settings(p)
        if name not in ('insert', 'powerup', 'remain') or v not in ('on', 'off'):
            return no('Unknown command')
        want = {k: s['ams_' + k] for k in ('insert', 'powerup', 'remain')}
        want[name] = v == 'on'
        return pr(command='ams_user_setting', ams_id=-1, startup_read_option=want['powerup'], tray_read_option=want['insert'],
                  calibrate_remain_flag=want['remain'])
    if act == 'clearerror':
        if not p.get('print_error'):
            return no('There is no error message to clear')
        return pr(command='clean_print_error', subtask_id=str(p.get('subtask_id') or '0'), print_error=int(p['print_error']))
    if act == 'skip':
        ids = [int(x) for x in arg.split(',') if re.fullmatch(r'\d{1,9}', x)]
        if not ids or st not in ('RUNNING', 'PAUSE'):
            return no('Objects can only be skipped during a print')
        return pr(command='skip_objects', obj_list=ids)
    if act == 'dry' and onoff is not None:
        if onoff and active:
            return no('Cannot dry while printing')
        return pr(command='ams_filament_drying')                  # the server sends this one through ams_dry.order()

    # ---- only while no print is running: each of these can ruin one
    if act not in ('nozzle', 'bed', 'home', 'move', 'extrude', 'load', 'unload', 'rfid', 'filament', 'calibrate'):
        return no('Unknown command')
    if active or not st:
        return no('Locked while a print is running')
    if act in ('nozzle', 'bed'):
        v = num(arg, 0, NOZZLE_MAX if act == 'nozzle' else BED_MAX)
        if v is None:
            return no('Temperature must be 0 to %d °C' % (NOZZLE_MAX if act == 'nozzle' else BED_MAX))
        return pr(command='set_nozzle_temp', extruder_index=0, target_temp=v) if act == 'nozzle' else pr(command='set_bed_temp', temp=v)
    if act == 'home':
        return pr(command='back_to_center')
    if act == 'move':
        m = re.fullmatch(r'([XYZ]):(-?)(1|10)', arg)
        if not m:
            return no('Unknown move')
        return pr(command='xyz_ctrl', axis=m[1], dir=-1 if m[2] else 1, mode=int(m[3] == '10'))
    if act == 'extrude':
        if arg not in ('10', '-10'):
            return no('Unknown command')
        if float(p.get('nozzle_temper') or 0) < 170:
            return no('Heat the nozzle to at least 170 °C first')
        return pr(command='gcode_line', param='M83 \nG0 E%s.0 F900\n' % arg)
    if act == 'calibrate':
        opt = {'level': 2, 'vibration': 4, 'both': 6}.get(arg)
        return pr(command='calibration', option=opt) if opt else no('Unknown calibration')
    now = tray(p, extras(p)['loaded'] or '')
    if act == 'unload':
        if not now:
            return no('No filament is loaded')
        t = mid_temp(now[2]) or 220
        return pr(command='ams_change_filament', curr_temp=t, tar_temp=t, ams_id=now[0], target=255, slot_id=255)
    slot, _, rest = arg.partition(':')
    t = tray(p, slot)
    if not t:
        return no('No such slot')
    if act == 'load':
        new = mid_temp(t[2])
        if slot == 'EXT' or not t[2].get('tray_type') or not new:
            return no('This slot is empty or its filament type is not set')
        old = mid_temp(now[2]) if now else 0
        return pr(command='ams_change_filament', curr_temp=old or new, tar_temp=new, ams_id=t[0], target=t[0] * 4 + t[1], slot_id=t[1])
    if act == 'rfid':
        return no('Only AMS slots have a tag reader') if slot == 'EXT' else pr(command='ams_get_rfid', ams_id=t[0], slot_id=t[1], mode=0)
    typ, _, col = rest.partition(':')                             # act == 'filament'
    if typ not in FILAMENTS or not re.fullmatch(r'[0-9A-Fa-f]{6}', col):
        return no('Choose a material and a colour')
    if typ == 'TPU' and slot != 'EXT':
        return no('TPU never goes in the AMS: use the external holder')
    idx, lo, hi = FILAMENTS[typ]
    return pr(command='ams_filament_setting', ams_id=t[0], slot_id=t[1], tray_id=254 if slot == 'EXT' else t[1], tray_info_idx=idx,
              setting_id='', tray_color=col.upper() + 'FF', nozzle_temp_min=lo, nozzle_temp_max=hi, tray_type=typ)
