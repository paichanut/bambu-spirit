"""The chat's name in Pai Handy's index.html: "Talk to the Printer's Machine Spirit" (short on phones: "Machine Spirit")
(applied 2026-12-20, after link_patch.py; kept as the record of what changed). Every replacement must match exactly once.
  python -I name_patch.py <index.html>"""
import io, sys

p = sys.argv[1]
s = io.open(p, encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in s else '\n'
R = [('''<button id="talk">Talk to my printer</button>''',
      '''<button id="talk" aria-label="Talk to the Printer's Machine Spirit"><span class="w-only">Talk to the Printer's </span>Machine Spirit</button>'''),
     ('''<h2 id="ctitle">Talk to my printer</h2>''', '''<h2 id="ctitle">Talk to the Printer's Machine Spirit</h2>'''),
     ('''j.note||'Hermes is thinking\'''', '''j.note||'The Machine Spirit is thinking\''''),
     ('''.p-only{display:none}''', '''.p-only{display:none}
@media(max-width:999px){.w-only{display:none}}''')]
R = [(a.replace('\n', nl), b.replace('\n', nl)) for a, b in R]
for old, new in R:
    n = s.count(old)
    if n != 1:
        sys.exit('NOT APPLIED: %d matches for: %s' % (n, old[:70].replace(nl, ' ')))
for old, new in R:
    s = s.replace(old, new)
io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('applied', len(R), 'changes;', len(s), 'chars')
