r"""Build process_schema.json: Bambu Studio's Process panel (pages, groups, order, names, units, ranges, list options)
taken from Bambu Studio's own source, limited to the settings the installed Studio's P2S preset really has.

  python make_process_schema.py <folder with PrintConfig.cpp and Tab.cpp> [--exclude process_exclude.json]

Source: https://github.com/bambulab/BambuStudio  src/libslic3r/PrintConfig.cpp (definitions), src/slic3r/GUI/Tab.cpp
(TabPrint::build = the panel's layout). Text settings (file name format, post-processing scripts, notes) are left out
on purpose: a web page must not be able to set a script that runs on the PC.
process_exclude.json = {"keys": [...], "values": {key: [option, ...]}}: what the test found the command line cannot take.
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
KIND = {'coBool': 'bool', 'coBools': 'bool', 'coInt': 'int', 'coInts': 'int', 'coFloat': 'num', 'coFloats': 'num',
        'coPercent': 'pct', 'coPercents': 'pct', 'coFloatOrPercent': 'fop', 'coFloatsOrPercents': 'fop', 'coEnum': 'enum', 'coEnums': 'enum'}
SKIP = {'layer_height'}                      # has its own preset picker on the page
STR = r'"((?:[^"\\]|\\.)*)"'


def unesc(s):
    return s.replace('\\"', '"').replace('\\n', ' ').replace('\\\\', '\\')


def definitions(text):
    out, named = {}, {}
    parts = re.split(r'def\s*=\s*this->add(?:_nullable)?\(\s*"([^"]+)"\s*,\s*(co\w+)\s*\)\s*;', text)
    for i in range(1, len(parts) - 2, 3):
        key, typ, body = parts[i], parts[i + 1], parts[i + 2]
        if key in out:
            continue
        m = re.search(r'(\w+)\s*=\s*$', parts[i - 1])      # "auto def_top_fill_pattern = def = this->add(...)"
        if m:
            named[m[1]] = key
        d = {'type': typ}
        m = re.search(r'def->label\s*=\s*(?:L\()?' + STR, body)
        d['label'] = unesc(m[1]) if m else ''
        m = re.search(r'def->full_label\s*=\s*(?:L\()?' + STR, body)
        d['full_label'] = unesc(m[1]) if m else ''
        m = re.search(r'def->sidetext\s*=\s*(?:L\(|u8)?\(?\s*(?:u8)?' + STR, body)
        d['unit'] = unesc(m[1]).replace('\ufffd', '°') if m else ''
        for name in ('min', 'max'):
            m = re.search(r'def->%s\s*=\s*(-?[\d.]+)\s*;' % name, body)
            d[name] = float(m[1]) if m else None
        d['values'] = re.findall(r'enum_values\.(?:emplace_back|push_back)\(\s*' + STR, body)
        d['labels'] = [unesc(x) for x in re.findall(r'enum_labels\.(?:emplace_back|push_back)\(\s*(?:L\()?' + STR, body)]
        m = re.search(r'enum_values\s*=\s*(\w+)->enum_values', body)      # the same list as another setting
        if m and not d['values'] and named.get(m[1]) in out:
            d['values'], d['labels'] = out[named[m[1]]]['values'], out[named[m[1]]]['labels']
        m = re.search(r'def->tooltip\s*=(.*?);\s*\n', body, re.S)
        d['tip'] = unesc(''.join(re.findall(STR, m[1])))[:400] if m else ''
        out[key] = d
    return out


def layout(text):
    """[(page, group, key)] in the order of TabPrint::build."""
    a = text.index('void TabPrint::build()')
    b = re.search(r'\n(?:void|static|bool|int|wxSizer\*|std::\w+)\s+\w+[:\w]*\(', text[a + 30:])
    body = text[a: a + 30 + (b.start() if b else len(text))]
    page = group = ''
    rows = []
    for line in body.splitlines():
        m = re.search(r'add_options_page\(\s*L\(' + STR, line)
        if m:
            page, group = m[1], ''
            continue
        m = re.search(r'new_optgroup\(\s*L\(' + STR, line)
        if m:
            group = m[1]
            continue
        if ('option' in line or 'optgroup' in line) and page:
            for key in re.findall(r'"([a-z0-9_]+)"', line):
                rows.append((page, group, key))
    return rows


def main():
    src = sys.argv[1]
    exclude = {'keys': [], 'values': {}}
    if '--exclude' in sys.argv:
        with open(sys.argv[sys.argv.index('--exclude') + 1], encoding='utf-8') as f:
            exclude = json.load(f)
    with open(os.path.join(src, 'PrintConfig.cpp'), encoding='utf-8', errors='replace') as f:
        defs = definitions(f.read())
    with open(os.path.join(src, 'Tab.cpp'), encoding='utf-8', errors='replace') as f:
        rows = layout(f.read())
    r = subprocess.run([sys.executable, os.path.join(HERE, 'slice_job.py'), 'defaults', '--layer', '0.2'], capture_output=True, encoding='utf-8')
    preset = json.loads(r.stdout.strip().splitlines()[-1])['values']
    pages, seen, left = [], set(), []
    for page, group, key in rows:
        d = defs.get(key)
        if not d or key in seen or key not in preset or key in SKIP or key in exclude['keys']:
            continue
        kind = KIND.get(d['type'])
        if not kind:
            left.append('%s (%s)' % (key, d['type']))
            seen.add(key)
            continue
        item = {'key': key, 'label': d['label'] or d['full_label'] or key.replace('_', ' ').capitalize(), 'kind': kind, 'tip': d['tip']}
        if kind == 'enum':
            bad = set(exclude['values'].get(key, []))
            labels = d['labels'] + d['values'][len(d['labels']):]
            item['options'] = [[v, l] for v, l in zip(d['values'], labels) if v not in bad]
            if not item['options']:
                continue
        elif kind != 'bool':
            item.update(unit='%' if kind == 'pct' else d['unit'], lo=d['min'], hi=d['max'])
            if kind == 'pct' and item['lo'] is None:
                item['lo'] = 0
        seen.add(key)
        if not pages or pages[-1]['name'] != page:
            pages.append({'name': page, 'groups': []})
        if not pages[-1]['groups'] or pages[-1]['groups'][-1]['name'] != group:
            pages[-1]['groups'].append({'name': group, 'items': []})
        pages[-1]['groups'][-1]['items'].append(item)
    pages = [p for p in pages if p['groups']]
    out = {'source': 'Bambu Studio source (PrintConfig.cpp, Tab.cpp TabPrint::build), filtered to the installed P2S preset', 'pages': pages}
    with open(os.path.join(HERE, 'process_schema.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    n = sum(len(g['items']) for p in pages for g in p['groups'])
    print('settings in the panel:', n, '| preset has', len(preset))
    for p in pages:
        print(' ', p['name'], sum(len(g['items']) for g in p['groups']), '-', ', '.join(g['name'] or '(no heading)' for g in p['groups']))
    print('in the panel layout but left out (text or other types):', ', '.join(left) or 'none')
    print('in the preset but not in the panel layout:', ', '.join(sorted(k for k in preset if k not in seen and k in defs and k not in SKIP)) or 'none')


if __name__ == '__main__':
    main()
