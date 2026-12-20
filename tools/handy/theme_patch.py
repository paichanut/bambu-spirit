"""Dark mode switch for Pai Handy's index.html: off (light) by default, kept per browser
(applied 2026-12-20; kept as the record of what changed). Before this the page followed the device's setting.
Every replacement must match exactly once.
  python -I theme_patch.py <index.html>"""
import io, sys

p = sys.argv[1]
s = io.open(p, encoding='utf-8', newline='').read()
nl = '\r\n' if '\r\n' in s else '\n'
R = [('''--warnbg:#fff1d6;color-scheme:light dark}''', '''--warnbg:#fff1d6;color-scheme:light}'''),
     ('''@media(prefers-color-scheme:dark){:root{''', ''':root[data-theme=dark]{color-scheme:dark;'''),
     ('''--warnbg:#3a2c10}}''', '''--warnbg:#3a2c10}
.opt{display:flex;align-items:center;justify-content:space-between;gap:12px;min-height:44px}.opt>.sw{flex:0 0 52px;width:52px}'''),
     ('''<meta name="theme-color" content="#262e30">''',
      '''<meta name="theme-color" content="#262e30">
<script>try{if(localStorage.getItem('handy_dark')=='1')document.documentElement.dataset.theme='dark'}catch(e){}</script>'''),
     ('''    <section><div class="ph"><span>About</span></div>''',
      '''    <section><div class="ph"><span>Display</span></div><div class="pb"><div class="opt"><span id="darkl">Dark mode</span><button class="sw" id="dark" role="switch" aria-checked="false" aria-labelledby="darkl"></button></div></div></section>
    <section><div class="ph"><span>About</span></div>'''),
     ('''gl.clearColor(.15,.16,.17,1);''',
      '''gl.clearColor(...(document.documentElement.dataset.theme=='dark'?[.15,.16,.17,1]:[.42,.44,.45,1]));'''),
     ('''/* phone app: the page can be installed to the home screen */''',
      '''/* dark mode: off unless switched on here; remembered in this browser */
const darkSet=on=>{if(on)document.documentElement.dataset.theme='dark';else delete document.documentElement.dataset.theme;$('dark').setAttribute('aria-checked',on?'true':'false')};
darkSet(document.documentElement.dataset.theme=='dark');
$('dark').onclick=()=>{const on=$('dark').getAttribute('aria-checked')!='true';darkSet(on);try{localStorage.setItem('handy_dark',on?'1':'0')}catch(e){}drawView()};
/* phone app: the page can be installed to the home screen */''')]
R = [(a.replace('\n', nl), b.replace('\n', nl)) for a, b in R]
for old, new in R:
    n = s.count(old)
    if n != 1:
        sys.exit('NOT APPLIED: %d matches for: %s' % (n, old[:70].replace(nl, ' ')))
for old, new in R:
    s = s.replace(old, new)
io.open(p, 'w', encoding='utf-8', newline='').write(s)
print('applied', len(R), 'changes;', len(s), 'chars')
