"""A stand-in Newton: views, drawing, popups, timers and NIE, for tests."""
import os, sys, select, socket, time
sys.path.insert(0, os.path.dirname(__file__))
from nscript import *
from pkgrun import Package, VM
PKG = None          # set to a .pkg file to test that instead of the source
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))

def F(**k):
    f = Frame()
    for a, b in k.items(): f[sym(a)] = b
    return f
def A(*x): return Arr(x)
def b2(x): return True if x else None

class Newton:
    def __init__(s, w=320, h=434, src='NewtonHotline.ns'):
        s.w, s.h = w, h
        s.ip = ip = VM() if PKG else Interp(); s.now = 0; s.timers = []; s.seq = 0
        s.alerts, s.confirms, s.popup, s.sent, s.slips, s.sounds = [], [], None, [], [], 0
        s.spec = None; s.prefs = F(); s.dns = True; s.buf = b''; s.ep = 0; s.live = None; s.sock = None; s.input_form = None
        g = ip.g
        for i, n in enumerate(['vfBlack', 'vfWhite', 'vfGray', 'vfLtGray']): g[n.lower()] = n
        for n in ('vVisible vClickable vApplication vfNone vfFillWhite vfFrameBlack vjCenterH vjCenterV vjLeftH '
                  'vjParentCenterH vjParentCenterV vjParentRightH vjParentBottomV oneLineOnly clView kNotifyAlert '
                  'ROM_fontSystem9 ROM_fontSystem10Bold ROM_DefRotateFunc opSetRequired firstX firstY').split(): g[n.lower()] = 1
        g['unicodelf'], g['unicodecr'] = Char('\n'), Char('\r')
        g['kappsymbol'] = sym('NewtonHotline:fstltna')
        sv = lambda self: None
        s.opening = False; s.dirtied = []
        def quiet(f):
            def g(*a):
                assert not s.opening, 'view changed while the app was opening'
                return f(*a)
            return g
        view = F(viewsetupformscript=sv, viewsetupdonescript=sv, viewquitscript=sv, dirty=quiet(lambda v: s.dirtied.append(v)),
                 show=quiet(lambda v: v.__setitem__(sym('hidden'), None)), hide=quiet(lambda v: v.__setitem__(sym('hidden'), True)),
                 globalbox=s.gbox, localbox=s.lbox, open=s.open, close=s.close, syncview=lambda v: s.ip.send(v, 'viewSetupFormScript', []), redochildren=s.kids, drawshape=s.draw)
        s.view = view
        for n in ('protoStaticText protoTextButton protoCloseBox protoInfoButton protoFloatNGo protoCheckBox '
                  'protoLabelInputLine').split():
            p = F(); p[P] = view; g[n.lower()] = p
        g['protoinfobutton'][sym('viewbounds')] = F(left=0, top=0, right=18, bottom=16)
        g['protobasicendpoint'] = F(instantiate=lambda *a: None, bind=lambda *a: None, connect=s.connect,
            setinputspec=s.setspec, output=s.output, cancel=lambda *a: None, disconnect=lambda *a: None,
            unbind=lambda *a: None, dispose=lambda *a: None)
        fn = ip.fn
        def sub(x, a, n):
            if a < 0 or n < 0 or a + n > len(x): raise NSError('SubStr out of range')
            return x[a:a + n]
        def strpos(x, y, a):
            i = x.lower().find(y.lower(), a); return i if i >= 0 else None
        def rm(a, i, n):
            if a.ro: raise NSError('read-only array')
            del a[i:i + n]
        def setlen(a, n): del a[n:]; a.extend([None] * (n - len(a))); return a
        def clone(x):
            if isinstance(x, Frame): return Frame(x)
            return Arr(x) if isinstance(x, Arr) else x
        def deep(x):
            if isinstance(x, Frame): return Frame((k, deep(v)) for k, v in x.items())
            return Arr(map(deep, x)) if isinstance(x, Arr) else x
        def add(a, v):
            if a.ro: raise NSError('read-only array')
            a.append(v); return v
        def sort(a, t, key):
            a.sort(key=(lambda x: x[key]) if key else None); return a
        def mk(n, v=None): a = Arr([v] * n); return a
        fn.update(array=mk, length=len, strlen=len, substr=sub, strpos=strpos, addarrayslot=add, arrayremovecount=rm,
            setlength=setlen, clone=clone, deepclone=deep, sort=sort, min=min, max=max, ord=ord,
            strequal=lambda a, b: b2(a.lower() == b.lower()), beginswith=lambda a, b: b2(a.lower().startswith(b.lower())),
            isframe=lambda x: b2(isinstance(x, Frame)), currentexception=lambda: None,
            relbounds=lambda l, t, w, h: F(left=l, top=t, right=l + w, bottom=t + h),
            getappparams=lambda: F(appareaLeft=0, appareaTop=0, appareaWidth=s.w, appareaHeight=s.h),
            makebinaryfromhex=lambda h, c: bytes.fromhex(h), playsound=s.sound,
            getappprefs=lambda sy, d: s.prefs, entrychangexmit=lambda *a: None,
            getroot=lambda: F(notify=lambda me, k, t, m: s.alerts.append(m)),
            buildcontext=s.build, setvalue=lambda v, k, x: s.setvalue(v, k, x), visible=lambda v: b2(not v.get(sym('hidden'))),
            dopopup=s.dopopup, adddelayedsend=s.delay, asyncconfirm=lambda t, b, f: s.confirms.append((t, b, f)),
            globalfnexists=lambda n: b2(n in ('inetgrablink',)),
            inetgrablink=lambda l, c, m: s.ip.send(c, m, [7, F(linkstatus=sym('connected')), None]),
            inetreleaselink=lambda *a: None,
            dnsgetaddressfromname=lambda h, c, m: s.ip.send(c, m, [A(F(resultipaddress=A(1, 2, 3, 4))) if s.dns else None, None if s.dns else -1]),
            makerect=lambda *a: ('rect', a), makeoval=lambda *a: ('oval', a), makeline=lambda *a: ('line', a),
            makeroundrect=lambda *a: ('rrect', a), makepolygon=lambda p: ('poly', list(p)))
        s.font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 17)
        s.binaries(fn)
        fn['getpoint'] = lambda w, u: u[w]; fn['vfpen'] = lambda n: n
        fn['mod'] = lambda a, b: a - b * (abs(a) // abs(b) * (1 if (a < 0) == (b < 0) else -1))
        s.base = F()
        if PKG:
            ip.protos = g; s.pkg = Package(PKG, g); part = s.pkg.part
            assert part[sym('app')] == g['kappsymbol'] and s.pkg.name == 'NewtonHotline:fstltna'
            s.base.update(part[sym('theForm')]); g = ip.g = {}         # nothing from build time may be needed
            ip.g.update(firstx=0, firsty=1)
        else:
            ip.run(open(os.path.join(HERE, '..', src)).read())
            for k, v in g['khlbase'].items(): s.base[k] = v          # what the afterScript does
        s.base[P] = view
        s.opening = True; s.open(s.base); s.opening = False
        s.run(60); assert s.base in s.dirtied, 'the app never drew itself in full'
    # --- views
    def make(s, t, parent):
        v = F(); v[P] = t; v[PA] = parent; return v
    def build(s, t): return s.make(t, None)
    def open(s, v):
        ip = s.ip
        ip.send(v, 'viewSetupFormScript', [])
        s.kids(v); v[sym('isopen')] = True
        if v is not s.base: s.slips.append(v)
        ip.send(v, 'viewSetupDoneScript', [])
    def kids(s, v):
        ip = s.ip; kids = []
        for t in ip.get(v, sym('stepChildren')) or []:
            k = s.make(t, v); kids.append(k)
            _, pr = ip.lookup(k, sym('label'), False)
            if pr: k[sym('entryLine')] = F(text=''); k[sym('entryLine')][PA] = k
            ip.send(k, 'viewSetupFormScript', []); ip.send(k, 'viewSetupChildrenScript', [], True); ip.send(k, 'viewSetupDoneScript', [])
        v[sym('kids')] = kids
    def turn(s, w, h):
        """rotate, as the ROM's FixupDisplay does; nothing may close or touch the network"""
        s.w, s.h = w, h; s.turning = True
        for v in [s.base] + s.slips: assert s.ip.lookup(v, sym('ReorientToScreen'), False)[1]; s.ip.send(v, 'ReorientToScreen', [])
        s.turning = False; s.run(700)
    turning = False
    def close(s, v):
        assert not s.turning, 'closed while the screen was turning'
        s.ip.send(v, 'viewQuitScript', [])
        v[sym('isopen')] = None
        if v in s.slips: s.slips.remove(v)
    def bounds(s, v): return s.ip.get(v, sym('viewBounds'))
    def gbox(s, v):
        b = s.bounds(v); f = lambda k: b[sym(k)]
        return F(left=f('left'), top=f('top'), right=f('right'), bottom=f('bottom'))
    def lbox(s, v):
        b = s.gbox(v); return F(left=0, top=0, right=b[sym('right')] - b[sym('left')], bottom=b[sym('bottom')] - b[sym('top')])
    def setvalue(s, v, k, x):
        assert not s.opening, 'view changed while the app was opening'
        s.ip.put(v, sym(k), x)
    def sound(s, x): s.sounds += 1
    def dopopup(s, items, l, t, ctx): s.popup = (list(items), ctx)
    # --- timers and network
    def delay(s, ctx, m, args, ms):
        s.seq += 1; s.timers.append((s.now + ms, s.seq, ctx, m, args))
    def run(s, ms):
        end = s.now + ms
        while s.timers and min(s.timers)[0] <= end:
            t = min(s.timers); s.timers.remove(t); s.now = t[0]; s.ip.send(t[2], t[3], list(t[4]))
        s.now = end
    def connect(s, ep, opts, x):
        s.addr = opts[0][sym('data')][sym('arglist')]
        if s.live: s.sock = socket.create_connection(s.live)
    def setspec(s, ep, spec):
        """Apple's rules: 'binary only, a target of the right size, made beforehand."""
        g = lambda k: spec.get(sym(k)); assert g('form') == 'binary', g('form')
        n = g('termination')[sym('byteCount')]; tg = g('target')
        assert isinstance(tg[sym('data')], bytearray) and tg[sym('offset')] == 0 and len(tg[sym('data')]) == n and 0 < n <= 1024
        s.spec = spec
    def output(s, ep, data, o, cb):
        assert cb[sym('form')] == 'binary' and isinstance(data, bytearray); was = bytes(data)
        def done(me):
            assert data == was, 'changed before it was sent'
            s.sent.append(was)
            if s.sock: s.sock.sendall(was)
            s.ip.send(cb, 'completionScript', [ep, None, None])
        s.delay(F(go=done), sym('go'), [], 5)
    def feed(s, data):
        s.buf += data
        while s.spec and len(s.buf) >= s.spec[sym('termination')][sym('byteCount')]:
            spec, n = s.spec, s.spec[sym('termination')][sym('byteCount')]
            tg = spec[sym('target')][sym('data')]; tg[:] = s.buf[:n]; s.buf = s.buf[n:]; s.spec = None
            s.ip.send(spec, 'inputScript', [None, tg, None, None])
    def wait(s, ok, secs=5):
        """live: run until ok() holds"""
        end = time.time() + secs
        while time.time() < end:
            s.run(20)
            if s.sock and select.select([s.sock], [], [], .01)[0]:
                d = s.sock.recv(65536)
                if d: s.feed(d)
                else: s.sock = None; s.drop()
            if ok(): return
        raise AssertionError('waited in vain; ' + s.status() + '\n' + s.text())
    def drop(s):
        if s.spec: s.ip.send(s.spec, 'completionScript', [None, None, -1])
    def binaries(s, fn):
        mac = lambda c: c.encode('mac_roman', 'replace') if ord(c) > 31 else bytes([ord(c)])
        mac = (lambda m: lambda c: b'\x1a' if m(c) == b'?' and c != '?' else m(c))(mac)
        def inside(b, at, n): 
            if not isinstance(b, bytearray) or at < 0 or n < 0 or at + n > len(b): raise NSError('outside a binary: %r %r of %r' % (at, n, b and len(b)))
        def ext(b, at): inside(b, at, 1); return b[at]
        def stuff(b, at, v):
            inside(b, at, 1)
            if type(v) is not int or not 0 <= v < 256: raise NSError('bad byte %r' % (v,))
            b[at] = v
        def schar(b, at, c): inside(b, at, 1); b[at:at + 1] = mac(c)
        def scstr(b, at, t):
            d = b''.join(map(mac, t)) + b'\0'; inside(b, at, len(d)); b[at:at + len(d)] = d
        def ecstr(b, at): inside(b, at, 1); assert 0 in b[at:]; return bytes(b[at:b.index(0, at)]).decode('mac_roman')
        def munge(a, i, n, b, j, m): inside(a, i, n); inside(b, j, m); assert n == m; a[i:i + n] = b[j:j + m]; return a
        old = fn['setlength']
        def setlen(a, n):
            if isinstance(a, bytearray): del a[n:]; return a
            return old(a, n)
        fn.update(makebinary=lambda n, c: bytearray(b'\xAA' * n), extractbyte=ext, stuffbyte=stuff, stuffchar=schar, stuffcstring=scstr,
                  extractcstring=ecstr, binarymunger=munge, setlength=setlen, chr=lambda n: Char(chr(n)),
                  isstring=lambda x: b2(isinstance(x, str) and not isinstance(x, (Sym, Char))), isinteger=lambda x: b2(type(x) is int),
                  strfontwidth=lambda t, f: int(s.font.getlength(t) / 2))
    # --- the user
    def v(s, n): return s.base.get(sym(n))
    def status(s): return s.v('statusView')[sym('text')]
    def kid(s, view, text):
        for k in view[sym('kids')]:
            if s.ip.get(k, sym('text')) == text and not k.get(sym('hidden')): return k
        raise AssertionError('no button %r; have %r' % (text, s.buttons()))
    def buttons(s): return [s.ip.get(k, sym('text')) for k in s.base[sym('kids')]
        if not k.get(sym('hidden')) and s.ip.lookup(k, sym('buttonClickScript'), False)[1] and s.ip.get(k, sym('text'))]
    def click(s, text, view=None): s.ip.send(s.kid(view or s.base, text), 'buttonClickScript', [])
    def field(s, slip, label, val):
        for k in slip[sym('kids')]:
            if s.ip.get(k, sym('label')) == label: k[sym('entryLine')][sym('text')] = val; return
        raise AssertionError(label)
    def pick(s, text):
        items, ctx = s.popup; s.popup = None
        s.ip.send(ctx, 'pickActionScript', [next(i for i, x in enumerate(items) if x.startswith(text))])
    def answer(s, val):
        t, b, f = s.confirms.pop(0); s.ip.call(f, [sym(val)]); return t
    def text(s): return s.v('logView')[sym('text')].replace('\r', '\n')
    def ret(s, t):
        """type a line and press Return"""
        e = s.v('sayLine')[sym('entryLine')]; e[sym('text')] = t
        assert s.ip.send(e, 'viewKeyDownScript', [Char('x'), 0]) is None
        assert s.ip.send(e, 'viewKeyDownScript', [Char('\r'), 0]) is True; s.run(30)
    # --- pictures
    def draw(s, v, shape, style):
        d, (ox, oy) = s.cv; st = lambda k: style.get(sym(k))
        col = {'vfBlack': 0, 'vfWhite': 255, 'vfGray': 150, 'vfLtGray': 205, None: None}
        col.update({5: 0, 1: 255, 3: 150, 2: 205})
        pen, fill, wd = col[st('penPattern')], col[st('fillPattern')], st('penSize')
        for k, a in (shape if isinstance(shape, Arr) else [shape]):
            if any(type(x) is not int for x in a): raise NSError('bad shape %r' % (a,))
            q = [(x + (ox if i % 2 == 0 else oy)) * 2 for i, x in enumerate(a)]
            if k == 'line': d.line(q, fill=pen, width=2 * wd)
            elif k == 'poly': d.polygon(q, fill=fill, outline=pen, width=2)
            else:
                q = q[:2] + [q[2] - 1, q[3] - 1]
                if q[2] < q[0] or q[3] < q[1]: raise NSError('inside-out box %r' % (a,))
                if k == 'oval': d.ellipse(q, fill=fill, outline=pen, width=2 * wd)
                elif k == 'rect': d.rectangle(q, fill=fill, outline=pen, width=2 * wd)
                else: d.rounded_rectangle(q, 8, fill=fill, outline=pen, width=2 * wd)
    def shot(s, path):
        im = Image.new('L', (s.w * 2, s.h * 2), 255); d = ImageDraw.Draw(im)
        fnt = lambda n, b='': ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf' % b, n)
        d.rectangle((0, 0, s.w * 2 - 1, s.h * 2 - 1), outline=0, width=4)
        s.cv = d, (0, 0); s.ip.send(s.base, 'viewDrawScript', [])
        for k in s.base[sym('kids')]:
            if k.get(sym('hidden')): continue
            b = s.bounds(k); L, T, R, B = (b[sym(x)] for x in ('left', 'top', 'right', 'bottom'))
            lb = s.ip.lookup(k, sym('label'), False)[1]
            if lb: d.text((L * 2, T * 2 + 8), '\u25c7 ' + lb[sym('label')] + ' ' + k[sym('entryLine')][sym('text')], font=fnt(17), fill=0); d.line((L * 2 + 60, B * 2 - 4, R * 2, B * 2 - 4), fill=120); continue
            if L < 0: L, R, T, B = L + s.w, R + s.w, T + s.h, B + s.h; t = 'X'
            else: t = s.ip.get(k, sym('text'))
            btn = s.ip.lookup(k, sym('buttonClickScript'), False)[1]
            if t is None: t = 'i'; btn = True
            t = t.replace('\r', '\n')
            if btn:
                d.rounded_rectangle((L * 2, T * 2, R * 2, B * 2), 8, outline=0, width=3)
                d.text((L + R, T + B), t, font=fnt(18, '-Bold'), fill=0, anchor='mm')
            else:
                bold = k is s.v('statusView'); left = k is s.v('logView'); f = fnt(20 if bold else 17, '-Bold' if bold else '')
                if left: [d.text((L * 2, T * 2 + 26 * i), q, font=f, fill=0) for i, q in enumerate(t.split('\n'))]
                else: d.multiline_text((L + R, T * 2), t, font=f, fill=0, anchor='ma', align='center')
        im.save(path)
