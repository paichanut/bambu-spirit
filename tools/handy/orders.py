"""Orders for the Orders tab of Pai Handy.

An order names products by SKU (YMK-<CAT>-<number>). Each SKU has a folder <project>\\SKU\\<SKU>_<slug>\\ with product.json
(names, colours, "ams_plan": which spool goes in which AMS slot), image.png and model\\ (the files to print).
The orders themselves are kept on this PC, next to the page's other data, not in the project folder: they hold customer names.

Nothing here talks to a shop platform or to the printer. Orders come in through POST /api/v1/orders (server.py).
"""
import hashlib, json, os, re, threading, time

SKU_RE = re.compile(r'YMK-[A-Z]{2,5}-\d{1,9}')
STATES = ('new', 'printing', 'done', 'cancelled')
MODELS = ('.3mf', '.stl', '.obj', '.step', '.stp')
SLOT = re.compile(r'[A-D][1-4]')
SAMPLES = (('Shopee', 'ANI', 'Sample customer A', 2), ('Lazada', 'FOOD', 'Sample customer B', 1), ('TikTok Shop', 'NAME', 'Sample customer C', 1))


def _text(v, n):
    return re.sub(r'[\x00-\x1f\x7f]', ' ', str(v if v is not None else '')).strip()[:n]


class Orders:
    def __init__(self, root, store):
        self.dir = os.path.join(root, 'SKU')
        self.store = store
        self.lock = threading.RLock()
        self._cat = (None, {})
        self._prod = {}
        self.d = self._load()

    # ---- the catalog: read-only, read again only when a file changed
    def catalog(self):
        """{sku: {'name_th', 'name_en', 'material', 'price_thb', 'folder'}} from SKU\\index.json; {} when unreadable."""
        f = os.path.join(self.dir, 'index.json')
        try:
            key = os.stat(f).st_mtime
            if self._cat[0] == key:
                return self._cat[1]
            with open(f, encoding='utf-8') as h:
                rows = json.load(h)
            out = {}
            for r in rows if isinstance(rows, list) else []:
                sku = str(r.get('sku') or '')
                folder = os.path.basename(str(r.get('folder') or '').replace('\\', '/'))
                if SKU_RE.fullmatch(sku) and folder.startswith(sku) and os.path.isdir(os.path.join(self.dir, folder)):
                    out[sku] = {'name_th': r.get('name_th') or '', 'name_en': r.get('name_en') or '', 'material': r.get('material') or '',
                                'price_thb': r.get('price_thb'), 'folder': os.path.join(self.dir, folder)}
            self._cat = (key, out)
            return out
        except (OSError, ValueError):
            return {}

    def product(self, sku):
        """product.json of a SKU plus its model files; None when the SKU is not in the catalog."""
        c = self.catalog().get(sku)
        if not c:
            return None
        f = os.path.join(c['folder'], 'product.json')
        try:
            key = os.stat(f).st_mtime
            hit = self._prod.get(sku)
            if not hit or hit[0] != key:
                with open(f, encoding='utf-8') as h:
                    hit = (key, json.load(h))
                self._prod[sku] = hit
            p = hit[1] if isinstance(hit[1], dict) else {}
        except (OSError, ValueError):
            p = {}
        return dict(c, **{k: p.get(k) for k in ('colours', 'ams_plan', 'grams', 'print_min', 'needs', 'model_url') if p.get(k) is not None},
                    models=self.models(sku))

    def models(self, sku):
        c = self.catalog().get(sku)
        out = []
        try:
            d = os.path.join(c['folder'], 'model')
            for n in sorted(os.listdir(d)):
                p = os.path.join(d, n)
                if n.lower().endswith(MODELS) and os.path.isfile(p):
                    out.append({'name': n, 'size': os.path.getsize(p), 'path': p})
        except (OSError, TypeError):
            pass
        return out

    def picture(self, sku):
        """(token, path) of the product photo, or None. The token changes with the file."""
        c = self.catalog().get(sku)
        try:
            p = os.path.join(c['folder'], 'image.png')
            st = os.stat(p)
            return hashlib.sha1(('%s|%s|%s' % (p, st.st_mtime, st.st_size)).encode()).hexdigest()[:16], p
        except (OSError, TypeError):
            return None

    # ---- the orders
    def _load(self):
        try:
            with open(self.store, encoding='utf-8') as f:
                d = json.load(f)
            assert isinstance(d.get('orders'), list)
            return d
        except FileNotFoundError:
            d = {'orders': []}
            cat = self.catalog()
            for i, (platform, part, who, qty) in enumerate(SAMPLES):       # first start: sample orders, marked as samples
                sku = next((s for s in sorted(cat) if s.split('-')[1] == part), None)
                if sku:
                    d['orders'].append({'id': hashlib.sha1(('sample%d' % i).encode()).hexdigest()[:12], 'at': int(time.time()) - i * 3600,
                                        'platform': platform, 'order_no': 'SAMPLE-%03d' % (i + 1), 'customer': who, 'note': '',
                                        'status': 'new', 'sample': True, 'by': 'sample', 'items': [{'sku': sku, 'qty': qty, 'note': ''}]})
            self.d = d
            if d['orders']:
                self._save()
            return d
        except Exception:
            return {'orders': []}

    def _save(self):
        os.makedirs(os.path.dirname(self.store), exist_ok=True)
        with open(self.store + '.tmp', 'w', encoding='utf-8') as f:
            json.dump(self.d, f, ensure_ascii=False, indent=1)
        os.replace(self.store + '.tmp', self.store)

    def add(self, d, who):
        """A new order -> (order or None, message, created). The same platform + order number again gives the order kept before."""
        platform, no = _text(d.get('platform'), 30), _text(d.get('order_no') or d.get('order_id'), 60)
        items = d.get('items')
        if isinstance(d.get('sku'), str):                # the short form: one product
            items = [{'sku': d['sku'], 'qty': d.get('qty', 1), 'note': d.get('item_note')}]
        if not platform:
            return None, '"platform" is needed, like "Shopee"', False
        if not isinstance(items, list) or not 0 < len(items) <= 20:
            return None, '"items" is needed: 1 to 20 of {"sku": "YMK-ANI-1673394", "qty": 1}', False
        rows = []
        for it in items:
            sku = _text(it.get('sku') if isinstance(it, dict) else '', 40).upper()
            try:
                qty = int(it.get('qty', 1))
            except (TypeError, ValueError, AttributeError):
                qty = 0
            if not SKU_RE.fullmatch(sku) or not 1 <= qty <= 999:
                return None, 'each item needs "sku" like YMK-ANI-1673394 and "qty" 1 to 999', False
            rows.append({'sku': sku, 'qty': qty, 'note': _text(it.get('note'), 200)})
        with self.lock:
            if no:
                for o in self.d['orders']:
                    if o['platform'].lower() == platform.lower() and o['order_no'] == no:
                        return o, 'This order is here already', False
            if len(self.d['orders']) >= 2000:
                return None, 'Too many orders are kept; remove finished ones first', False
            o = {'id': os.urandom(6).hex(), 'at': int(time.time()), 'platform': platform, 'order_no': no,
                 'customer': _text(d.get('customer'), 80), 'note': _text(d.get('note'), 300), 'status': 'new',
                 'sample': bool(d.get('sample')), 'test': bool(d.get('test')), 'by': _text(who, 40), 'items': rows}
            self.d['orders'].append(o)
            self._save()
            return o, 'Order kept', True

    def change(self, oid, d):
        with self.lock:
            o = next((x for x in self.d['orders'] if x['id'] == oid), None)
            if not o:
                return False, 'No such order'
            if d.get('delete') is True:
                self.d['orders'].remove(o)
                self._save()
                return True, 'Removed'
            if d.get('status') in STATES:
                o['status'] = d['status']
                self._save()
                return True, 'Marked ' + d['status']
            return False, 'status must be one of: ' + ', '.join(STATES)

    def claim_alert(self, oid):
        """The order when its alert has not gone out yet, and never for a sample; marks it, so an order alerts once only.
        The mark is kept before the sending: a failed send is not tried again, a second alert can never happen."""
        with self.lock:
            o = next((x for x in self.d['orders'] if x['id'] == oid), None)
            if not o or o.get('sample') or o.get('alerted'):
                return None
            o['alerted'] = int(time.time())
            self._save()
            return json.loads(json.dumps(o))

    def alert_text(self, o):
        """The LINE / Telegram text for a new order: what has to be printed. No customer name: it goes to a group."""
        out = ['%s🛒 Yamok Shop: มีของต้องพิมพ์ (%s)' % ('TEST (ทดสอบระบบ ไม่ใช่ออเดอร์จริง)\n' if o.get('test') else '', o['platform']),
               'ออเดอร์ %s' % ' · '.join(x for x in (o.get('order_no'), 'id ' + o['id']) if x)]
        for n, it in enumerate(o['items'], 1):
            p = self.product(it['sku'])
            if not p:
                out.append('%d) %s × %d (SKU นี้ไม่อยู่ในแคตตาล็อก)' % (n, it['sku'], it['qty']))
                continue
            out.append('%d) %s %s (%s) × %d' % (n, it['sku'], p['name_th'], p['name_en'], it['qty']))
            cols = [str(c.get('colour') or c.get('code') or '') for c in p.get('colours') or [] if isinstance(c, dict)]
            if cols:
                out.append('   สี: ' + ', '.join(c for c in cols if c))
            plan = [' '.join(str(a.get(k) or '') for k in ('slot', 'code', 'colour')).strip() for a in p.get('ams_plan') or [] if isinstance(a, dict)]
            if plan:
                out.append('   AMS: ' + ' | '.join(plan))
            if it.get('note'):
                out.append('   โน้ต: ' + it['note'])
        if o.get('note'):
            out.append('หมายเหตุ: ' + o['note'])
        out.append('ดูใน Pai Handy แท็บ Orders')
        return '\n'.join(out)[:3500]

    def count_new(self):
        return sum(o.get('status') == 'new' for o in self.d['orders'])

    # ---- what the page shows
    @staticmethod
    def plan(plan, spools, ams):
        """What to put in the AMS for one product. plan: product.json "ams_plan"; spools: the inventory rows;
        ams: the printer's AMS slots now ([] when the printer is off). A spool that is in the AMS already stays where it is;
        the others get the plan's slot when it is free for them, else another slot that holds nothing this product needs."""
        by_code = {s.get('code'): s for s in spools if s.get('code')}
        at = {s['where']: s for s in spools if SLOT.fullmatch(str(s.get('where') or '')) and s.get('status') != 'empty'}
        slots = [a['slot'] for a in ams if SLOT.fullmatch(str(a.get('slot') or ''))] or ['A1', 'A2', 'A3', 'A4']
        rows, taken = [], set()
        for p in plan or []:
            code = str(p.get('code') or '')
            sp = by_code.get(code)
            r = {'plan_slot': str(p.get('slot') or ''), 'code': code, 'colour': p.get('colour') or (sp or {}).get('colour') or '',
                 'hex': str(p.get('hex') or (sp or {}).get('hex') or '')[:7], 'material': (sp or {}).get('material') or code[:3],
                 'left_g': sp.get('left_g') if sp else None, 'where': (sp or {}).get('where') or '', 'known': bool(sp),
                 'gone': bool(sp) and (sp.get('status') == 'empty' or sp.get('left_g') == 0)}
            if code.startswith('TPU') or 'TPU' in str(r['material']).upper():
                r.update(act='external', slot='EXT')
            elif sp and at.get(sp.get('where')) is sp and sp['where'] in slots:
                r.update(act='keep', slot=sp['where'])
                taken.add(sp['where'])
            rows.append(r)
        for r in rows:
            if 'act' in r:
                continue
            free = [s for s in slots if s not in taken]
            slot = r['plan_slot'] if r['plan_slot'] in free else next((s for s in free if s not in at), free[0] if free else None)
            if not slot:
                r.update(act='noslot', slot='')
                continue
            taken.add(slot)
            out = at.get(slot)
            r.update(act='swap' if out else 'load', slot=slot)
            if out:
                r['out'] = {'code': out.get('code'), 'colour': out.get('colour'), 'hex': str(out.get('hex') or '')[:7], 'material': out.get('material')}
        return rows

    def view(self, inv, status):
        spools = (inv or {}).get('spools') or []
        ams = (status or {}).get('ams') or []
        cat = {}
        out = []
        with self.lock:
            orders = json.loads(json.dumps(self.d['orders']))
        for o in sorted(orders, key=lambda o: (STATES.index(o['status']) if o.get('status') in STATES else 9, -o.get('at', 0))):
            for it in o['items']:
                sku = it['sku']
                if sku not in cat:
                    p = self.product(sku)
                    cat[sku] = p and {'name_th': p['name_th'], 'name_en': p['name_en'], 'material': p['material'], 'price_thb': p['price_thb'],
                                      'colours': p.get('colours') or [], 'grams': p.get('grams'), 'print_min': p.get('print_min'),
                                      'needs': p.get('needs') or '',
                                      'model_url': p['model_url'] if str(p.get('model_url') or '').startswith('https://makerworld.com/') else '',
                                      'models': [{'name': m['name'], 'size': m['size']} for m in p['models']],
                                      'pic': bool(self.picture(sku)), 'ams': self.plan(p.get('ams_plan'), spools, ams)}
                it['product'] = cat[sku]
            out.append(o)
        return {'orders': out, 'new': self.count_new(), 'printer_online': bool((status or {}).get('online')), 'inventory': bool(inv),
                'states': list(STATES)}
