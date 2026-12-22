"""Print speed by layer, plain code (no LLM). User 2026-12-21.

bambu.py send reads the G-code and writes captures\\speed_plan.json; printer_watch_api.py follows it while printing.
A layer is "fast" when it is part of 3 or more layers in a row that use one and the same filament (never layers 1-2).
Every other layer is "standard": several colours, or a colour change. Jobs with one filament get no plan.

- standard: Sport or Ludicrous goes down to Standard. Silent is left alone.
- fast: Standard goes up to Ludicrous, ONLY when captures\\auto_speed_fast.flag exists.
Each change is made once, at the start of its layer, so a speed set by hand in between is kept.
Off switch: captures\\no_auto_speed.flag, or send --no-auto-speed for one print.

python speed_plan.py FILE.gcode.3mf [--plate N]    # only shows the plan
"""
import json, os, re, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CAP = os.path.join(ROOT, 'captures')
PLAN = os.path.join(CAP, 'speed_plan.json')
OFF = os.path.join(CAP, 'no_auto_speed.flag')
FAST = os.path.join(CAP, 'auto_speed_fast.flag')
FAST_SPEED = 'ludicrous'
MIN_RUN, FIRST = 3, 3

_LAYER = re.compile(r'M73 L(\d+)')                     # the number the printer reports as layer_num
_TOOL = re.compile(r'T(\d+)\s*(?:;.*)?$')
_EXTRUDE = re.compile(r'G[123] [^;]*[XY][^;]*E\d*\.?\d')   # a move that also pushes filament out


def layers(path, plate=1):
    """{layer: set of filaments that print on it}"""
    out, layer, tool = {}, 0, None
    with zipfile.ZipFile(path) as z, z.open('Metadata/plate_%d.gcode' % plate) as f:
        for raw in f:
            raw = raw.lstrip()                          # the first T of a print is indented
            c = raw[:1]
            if c not in (b'M', b'T', b'G'):
                continue
            line = raw.decode('utf-8', 'replace').rstrip()
            if c == b'M':
                m = _LAYER.match(line)
                if m:
                    layer = int(m.group(1))
                    out.setdefault(layer, set())
            elif c == b'T':
                m = _TOOL.match(line)
                if m and int(m.group(1)) < 255:         # T1000, T255 ... are not filaments
                    tool = int(m.group(1))
            elif layer and tool is not None and tool not in out[layer] and _EXTRUDE.match(line):
                out[layer].add(tool)
    return out


def steps(by_layer):
    """[[layer, 'fast' | 'standard'], ...]: where the wanted speed changes. Empty when nothing has to change."""
    if len(set().union(*by_layer.values())) < 2:
        return []
    nums = sorted(by_layer)
    fast, i = set(), 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and by_layer[nums[j + 1]] == by_layer[nums[i]]:
            j += 1
        run = [n for n in nums[i:j + 1] if n >= FIRST]
        if len(by_layer[nums[i]]) == 1 and len(run) >= MIN_RUN:
            fast.update(run)
        i = j + 1
    out, now = [], 'standard'
    for n in nums:
        want = 'fast' if n in fast else 'standard'
        if want != now:
            out.append([n, want])
            now = want
    return out


def write(job, path, plate=1, on=True):
    """Called at every send, so an old plan never stays behind for a new print."""
    st = steps(layers(path, plate)) if on else []
    with open(PLAN + '.tmp', 'w', encoding='utf-8') as f:
        json.dump({'job': job, 'steps': st, 'applied': -1}, f, ensure_ascii=False)
    os.replace(PLAN + '.tmp', PLAN)
    return st


def decide(s, plan, fast_on):
    """(new 'applied' value, speed to set or None) for the printer state s."""
    applied = plan.get('applied', -1)
    n = str(s.get('layer') or '').split('/')[0]
    if s.get('state') != 'RUNNING' or s.get('job') != plan.get('job') or not n.isdigit() or not plan.get('steps'):
        return applied, None
    idx = max([i for i, (layer, _) in enumerate(plan['steps']) if layer <= int(n)], default=-1)
    if idx <= applied:                                  # lower: the same job was started again
        return idx, None
    want, now = plan['steps'][idx][1], str(s.get('speed')).lower()
    if want == 'standard':
        return idx, 'standard' if now in ('sport', 'ludicrous') else None
    return idx, FAST_SPEED if fast_on and now == 'standard' else None


if __name__ == '__main__':
    a = sys.argv[1:]
    pl = int(a[a.index('--plate') + 1]) if '--plate' in a else 1
    by = layers(a[0], pl)
    print('layers %d, filaments %s' % (len(by), sorted(t + 1 for t in set().union(*by.values()))))
    print('steps', steps(by) or 'none (nothing to change)')
