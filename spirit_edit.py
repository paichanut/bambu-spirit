"""One-off edit (already applied): the chat is called "Printer Spirit", and the server gets the first-layer watch.
Run: python -I spirit_edit.py server.py index.html demo.js README.md"""
import io
import sys

srv, page, demo, readme = sys.argv[1:5]


def load(p):
    return io.open(p, encoding='utf-8', newline='').read()


def save(p, s):
    io.open(p, 'w', encoding='utf-8', newline='').write(s)


def once(s, old, new):
    assert s.count(old) == 1, (old[:50], s.count(old))
    return s.replace(old, new)


# ---- page
s = load(page)
s = once(s, '''<button id="talk" aria-label="Talk to the Printer's Machine Spirit"><span class="w-only">Talk to the Printer's </span>Machine Spirit</button>''',
         '<button id="talk" aria-label="Printer Spirit">Printer Spirit</button>')
s = once(s, '''<h2 id="ctitle">Talk to the Printer's Machine Spirit</h2>''', '<h2 id="ctitle">Printer Spirit</h2>')
s = once(s, "'The Machine Spirit is thinking'", "'Printer Spirit is thinking'")
assert 'Machine Spirit' not in s
save(page, s)

# ---- demo and README
for p in (demo, readme):
    s = load(p)
    s = s.replace('The Machine Spirit', 'Printer Spirit').replace('Machine Spirit', 'Printer Spirit')
    save(p, s)

# ---- server
s = load(srv)
n = s.count('The Machine Spirit')
assert n == 6, n
s = s.replace('The Machine Spirit', 'Printer Spirit')
NL = '\r\n' if '\r\n' in s else '\n'
WATCH = '''class FirstLayer:
    """Printer Spirit watches the first layer of every print. Once the printer reports layer 2 to 6 of a print, this takes
    one camera picture, asks Hermes whether the first layer is stuck to the plate, and puts picture and answer in the chat.
    A PROBLEM also goes to Telegram. It only looks and tells: it never pauses, stops or changes the print.
    HANDY_WAKE_TEST=1: no Telegram; with HANDY_FL_FORCE=1 as well, one check runs at once whatever the printer does."""
    TEST = os.environ.get('HANDY_WAKE_TEST') == '1'
    ASK = ('You are the Printer Spirit of a Bambu Lab P2S. The picture is the printer camera right after the first layer of the '
           'print "%s" (now at layer %s). Judge only how the first layer sticks: is it flat on the plate, with no lifted corner, '
           'no loose or dragged filament, no blob on the nozzle and no missing area? The first word of your answer must be GOOD, '
           'PROBLEM or UNSURE; then one or two short sentences on what you see. Do not act on the printer.')

    def __init__(self):
        self.done, self.forced = None, False
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        while True:
            time.sleep(20)
            try:
                self._tick()
            except Exception as e:
                print(time.strftime('%Y-%m-%d %H:%M:%S'), 'first layer: error', type(e).__name__, flush=True)

    def _tick(self):
        v = PRINTER.view()
        state, job = v.get('state'), str(v.get('job') or '')
        m = re.fullmatch(r'(\\d+)/(\\d+)', str(v.get('layer') or ''))
        if self.TEST and os.environ.get('HANDY_FL_FORCE') == '1' and not self.forced:
            self.forced = True
            return self.check(job or 'test', str(v.get('layer') or '?'))
        if state not in ('RUNNING', 'PAUSE', 'PREPARE'):
            self.done = None                  # the print is over: the next one is looked at again
            return
        if state == 'RUNNING' and m and 2 <= int(m[1]) <= 6 and int(m[2]) >= 2 and self.done != job:
            self.done = job
            self.check(job, m[0])

    def check(self, job, layer):
        name = _plain(job)[:80]
        try:
            frame = CAMERA.get()
        except (Exception, SystemExit):
            frame = None
        if not frame and PHOTO.now and time.time() - PHOTO.now[0] < 120:
            frame = PHOTO.now[1]
        if not frame:
            return self._post('First layer of %s: the camera gave no picture, so it was not checked.' % name, None, True)
        card = {'photo': CHAT.keep_pic(frame, 'image/jpeg'), 'title': 'First layer, %s, %s' % (name, time.strftime('%H:%M'))}
        exe = shutil.which('hermes')
        for _ in range(30):                   # one Hermes run at a time: wait for a question that is being answered
            with CHAT.lock:
                if not CHAT.busy:
                    CHAT.busy, CHAT.note = True, 'Printer Spirit is checking the first layer'
                    break
            time.sleep(10)
        else:
            return self._post('First layer of %s: here is the picture. It was not judged, the chat was busy.' % name, card, False, free=False)
        out = None
        try:
            if exe:
                out = CHAT._hermes(exe, self.ASK % (name, layer), (frame, 'image/jpeg'))
        except Exception as e:
            print(time.strftime('%Y-%m-%d %H:%M:%S'), 'first layer: hermes', type(e).__name__, flush=True)
        if not out:
            return self._post('First layer of %s: here is the picture. Hermes did not judge it.' % name, card, True)
        word = (re.match(r'\\W*(GOOD|PROBLEM|UNSURE)', out, re.I) or [None, 'UNSURE'])[1].upper()
        print(time.strftime('%Y-%m-%d %H:%M:%S'), 'first layer:', name, word, flush=True)
        if word == 'PROBLEM' and not self.TEST:
            threading.Thread(target=ams_dry.send, args=('Printer Spirit, first layer of %s: %s' % (name, out[:600]),), daemon=True).start()
        self._post(out, card, word == 'PROBLEM')

    def _post(self, text, card, bad, free=True):
        with CHAT.lock:
            m = {'who': 'hermes', 'text': text, 'at': int(time.time()), 'bad': bool(bad)}
            if card:
                m['card'] = card
            CHAT.log.append(m)
            CHAT.log = CHAT.log[-60:]
            if free:
                CHAT.busy, CHAT.note, CHAT.live = False, '', ''


'''.replace('\n', NL)
s = once(s, 'class SSO:', WATCH + 'class SSO:')
s = once(s, '    WAKE = Wake()', '    WAKE = Wake()' + NL + '    FIRST = FirstLayer()')
save(srv, s)
print('ok')
