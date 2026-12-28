"""Plays NewtonHotline through Hotline sessions.

    python3 tests/test_hotline.py [picture folder]      test the source
    python3 tests/test_hotline.py -p [picture folder]   test NewtonHotline.pkg
    ... --live HOST:PORT        also log two simulated Newtons in to a real server"""
import random, struct, sys
import newton
from newton import *
ARGS = sys.argv[1:]; LIVE = None
if '-p' in ARGS: ARGS.remove('-p'); newton.PKG = os.path.join(HERE, '..', 'NewtonHotline.pkg')
if '--live' in ARGS: i = ARGS.index('--live'); LIVE = ARGS[i + 1].split(':'); LIVE[1] = int(LIVE[1]); del ARGS[i:i + 2]
PICS = ARGS[0] if ARGS else None

def fld(n, v):
    if isinstance(v, int): v = struct.pack('>H', v)
    if isinstance(v, str): v = v.encode('mac_roman')
    return struct.pack('>HH', n, len(v)) + v
def body(*f): return struct.pack('>H', len(f)) + b''.join(fld(*x) for x in f)
def msg(t, *f, i=0, reply=0, err=0, raw=None):
    b = body(*f) if raw is None else raw
    return struct.pack('>BBHIIII', 0, reply, t, i, err, len(b), len(b)) + b
def user(i, name, flags=0): return (300, struct.pack('>HHHH', i, 128, flags, len(name)) + name.encode('mac_roman'))
def parse(m):
    fl, rep, t, i, err, total, size = struct.unpack('>BBHIIII', m[:20]); assert fl == rep == err == 0 and total == size == len(m) - 20
    n, at, out = struct.unpack('>H', m[20:22])[0], 22, []
    while at < len(m): k, l = struct.unpack('>HH', m[at:at + 4]); out.append((k, m[at + 4:at + 4 + l])); at += 4 + l
    assert at == len(m) and len(out) == n; return t, i, out
def sent(n): n.run(30); r = [parse(x) for x in n.sent]; n.sent.clear(); return r
def ok(n): assert not getattr(n.ip, 'errors', []), n.ip.errors
flip = lambda t: bytes(255 - c for c in t.encode('mac_roman'))

def dial(n, host='hl.example.org', port='', login='', pw='', nick='Marisa'):
    n.click('Connect'); s = n.slips[-1]
    for a, b in (('Server', host), ('Nickname', nick), ('Login', login), ('Password', pw)): n.field(s, a, b)
    if port: n.field(s, 'Port', port)
    n.click('Connect', s); n.run(30)
def login(n, name='Test Server', users=((1, 'bob'), (7, 'Marisa')), **k):
    dial(n, **k); assert n.sent == [b'TRTPHOTL\0\1\0\2'], n.sent; n.sent.clear()
    n.feed(b'TRTP\0\0\0\0'); t, i, f = sent(n)[0]; assert t == 107
    n.feed(msg(107, *([(160, 190), (162, name)] if name else []), i=i, reply=1)); (t, i, g), = sent(n); assert t == 300 and g == []
    n.feed(msg(300, *[user(*u) for u in users], i=i, reply=1)); return f

def test_session():
    n = Newton(); assert 'Tap Connect' in n.status() and 'Users' in n.buttons()
    f = login(n); assert f == [(102, b'Marisa'), (104, b'\x07\xd1')], f       # a guest: no login or password
    assert n.status() == 'Test Server' and 'Users: 2' in n.buttons() and 'Disconnect' in n.buttons()
    n.feed(msg(354, (110, b'\0' * 8))); n.feed(msg(122, (152, b'GIFf')))       # not for us
    # chat, one byte at a time
    for c in msg(106, (101, '\r          bob:  hello there')): n.feed(bytes([c]))
    assert n.text().split('\n')[-2] == 'bob: hello there', n.text()
    n.feed(msg(106, (101, '\r *** bob waves'))); assert '\n*** bob waves\n' in n.text()
    n.feed(msg(106, (114, b'\0\1\0\5'), (101, '\r x:  private room'))); assert 'private room' not in n.text()
    n.feed(msg(106, (114, b'\0\0\0\0'), (101, '\r x:  public'))); assert 'x: public' in n.text()
    # several lines, both text encodings, and what MacRoman lacks
    n.feed(msg(106, (101, '\r bob:  one\r bob:  two\r\n'))); assert 'bob: one\nbob: two\n' in n.text()
    n.feed(msg(106, (101, 'bob:  Caf\u00e9 \u2022'))); assert 'bob: Caf\u00e9 \u2022' in n.text()
    n.feed(msg(106, (101, 'bob:  Caf\u00e9 \u201chi\u201d \U0001F600 \u2764\uFE0F \u2212\u2003\u3042 \u20ac'.encode())))
    assert 'bob: Caf\u00e9 \u201chi\u201d ? ? - ? \u20ac' in n.text(), n.text()
    # sending: Return, the button, /me, /nick, accents
    n.ret('hello caf\u00e9'); assert sent(n) == [(105, 3, [(101, b'hello caf\x8e')])]; assert n.v('sayLine')[sym('entryLine')][sym('text')] == ''
    n.v('sayLine')[sym('entryLine')][sym('text')] = '/me nods'; n.click('Send'); assert sent(n)[0][2] == [(109, b'\0\1'), (101, b'nods')]
    n.click('Send'); assert sent(n) == []
    n.ret('/nick Zed'); assert sent(n)[0][::2] == (304, [(102, b'Zed'), (104, b'\x07\xd1')]); assert 'Zed' not in n.text()
    n.feed(msg(301, (103, 7), (104, 1), (112, 0), (102, 'Zed'))); assert n.text().count('Zed') == 1 and '* You are now Zed' in n.text()
    assert n.prefs[sym('netPrefs')][sym('nick')] == 'Zed'; n.run(9000); assert 'change your name' not in n.text()
    n.ret('/nick No'); sent(n); n.feed(msg(301, (103, 7), (104, 1), (112, 0), (102, 'Zed'))); n.run(9000)     # refused
    assert "* The server didn't change your name to No\n" in n.text() and 'now No' not in n.text() and n.v('gNick') == 'Zed'
    # people
    n.feed(msg(301, (103, 9), (104, 1), (112, 0), (102, 'al'))); assert '* al joined' in n.text() and 'Users: 3' in n.buttons()
    n.feed(msg(301, (103, 9), (104, 1), (112, 1), (102, 'al'))); n.feed(msg(301, (103, 9), (104, 1), (112, 3), (102, 'albert')))
    assert n.text().count('* al ') == 2 and '* al is now albert' in n.text()
    n.click('Users: 3'); assert n.popup[0] == ['bob', 'Zed', 'albert (admin) (away)'], n.popup[0]
    n.feed(msg(302, (103, 1))); assert '* bob left' in n.text() and 'Users: 2' in n.buttons()
    n.pick('albert'); s = n.slips[-1]; assert 'Message to albert' in [k.get(sym('text')) for k in s[sym('kids')]]
    n.field(s, 'Say', 'psst'); n.click('Send', s); assert sent(n)[0][::2] == (108, [(103, b'\0\x09'), (113, b'\0\1'), (101, b'psst')])
    assert '[To albert] psst' in n.text() and not n.slips
    k = n.sounds; n.feed(msg(104, (103, 9), (102, 'albert'), (113, 1), (101, 'yes?\rsecond line')))
    assert '[From albert] yes?\n    second line\n' in n.text() and n.sounds == k + 1
    n.feed(msg(104, (109, 1), (101, 'Going down at 9'))); assert '[Server] Going down at 9' in n.text()
    n.feed(msg(355, (103, 9), (102, 'albert'), (101, 'all hear'))); assert '[albert to everyone] all hear' in n.text()
    n.feed(msg(113, (114, b'\x12\x34\x56\x78'), (102, 'albert'), (103, 9))); assert sent(n)[0][::2] == (114, [(114, b'\x12\x34\x56\x78')])
    n.feed(msg(0, (100, 'Not allowed'), i=99, reply=1, err=1)); assert '[Server] Not allowed' in n.text()
    # keep-alive, whose answer (even an error) is not shown
    n.run(240100); (t, i, f), = sent(n); assert (t, f) == (500, []); n.feed(msg(0, (100, 'What?'), i=i, reply=1, err=1)); assert 'What?' not in n.text()
    if PICS: n.shot(PICS + '/chat.png')
    # looking back
    for i in range(40): n.feed(msg(106, (101, '\r bob:  line %d' % i)))
    n.ip.send(n.base, 'viewScrollUpScript', []); a = n.text(); assert 'line 39' not in a
    n.feed(msg(106, (101, '\r bob:  new'))); assert n.text() == a and n.status() == 'New messages below'
    for _ in 'ab': n.ip.send(n.base, 'viewScrollDownScript', [])
    assert 'bob: new' in n.text() and n.status() == 'Test Server'
    n.click('Disconnect'); assert '* Disconnected' in n.text() and 'Connect' in n.buttons() and 'Tap Connect' in n.status(); assert not n.alerts
    ok(n); n.sent.clear(); n.buf = b''; n.spec = None
    # the server is remembered, the password isn't
    n.click('Connect'); s = n.slips[-1]; n.click('Servers', s); assert n.popup[0] == ['Test Server']; n.pick('Test Server')
    assert [k[sym('entryLine')][sym('text')] for k in s[sym('kids')] if sym('entryLine') in k] == ['hl.example.org', '5500', 'Marisa', '2001', '', '']
    n.click('Forget', s); assert 'Removed Test Server' in n.alerts.pop(); n.click('Servers', s); assert 'listed here' in n.alerts.pop(); ok(n)
    n.close(n.base); ok(n)

def test_account():
    n = Newton(); f = login(n, host='1.2.3.4:6500', login='admin', pw='s\u00e9cret'); assert [list(n.addr[0]), n.addr[1]] == [[1, 2, 3, 4], 6500]
    assert f[2:] == [(105, flip('admin')), (106, flip('s\u00e9cret'))]
    assert 'cret' not in repr(n.prefs) and n.v('gNetPass') is None and list(n.prefs[sym('servers')])[0][sym('title')] == 'Test Server (admin)'
    n.click('Disconnect'); n.sent.clear(); login(n, name=''); assert n.status() == 'hl.example.org' and len(n.v('gServers')) == 2; ok(n)

def test_agreement():
    for how in ('Agree', 'Disconnect'):
        n = Newton(); login(n); n.feed(msg(109, (101, '\r'.join('Rule %d: be nice to everyone who is here, please, at all times' % i for i in range(12))))); n.run(100)
        s = n.slips[-1]; page = lambda: s[sym('kids')][1][sym('text')]; a = page(); assert 'Rule 0' in a and 'Rule 11' not in a
        n.click('Next page', s); assert 'Rule 11' in page(); n.click('Next page', s); assert page() == a
        n.click(how, s); n.run(100); assert (n.v('gNetState') is not None) == (how == 'Agree') and not n.slips; ok(n)
    n = Newton(); login(n); n.feed(msg(109, (154, 1))); n.run(100); assert not n.slips; ok(n)

def test_turn():
    """Turning the screen keeps the chat, the connection, the line being written and any slip."""
    n = Newton(); login(n)
    for i in range(3): n.feed(msg(106, (101, 'bob:  ' + 'a fairly long line of chat number %d ' % i * 4)))
    before = n.text(); n.v('sayLine')[sym('entryLine')][sym('text')] = 'half a li'
    n.feed(msg(109, (101, 'Be nice'))); n.run(100)
    for w, h in ((434, 320), (320, 434), (480, 274)):
        n.turn(w, h); assert n.v('gNetState') == sym('connected') and n.status() == 'Test Server' and 'Users: 2' in n.buttons() and 'Disconnect' in n.buttons()
        assert n.v('sayLine')[sym('entryLine')][sym('text')] == 'half a li' and len(n.slips) == 1
        assert n.gbox(n.v('logView'))[sym('right')] == w - 6 and (n.text() == before) == (w == 320) and n.text().replace('\n ', '').split() == before.replace('\n ', '').split()
    if PICS: n.shot(PICS + '/turned.png')
    n.feed(msg(106, (101, 'bob:  after'))); assert 'bob: after' in n.text(); n.click('Agree', n.slips[-1]); n.click('Send'); assert sent(n)[0][2] == [(101, b'half a li')]
    n.click('Disconnect'); n.turn(320, 434); assert 'bob: after' in n.text() and 'Tap Connect' in n.status(); assert not n.alerts; ok(n)

def test_big():
    """Long messages are read to the end, kept in part, and what follows is understood."""
    for size in (1000, 1024, 1025, 8186, 8192, 8193, 40000, 70000):
        n = Newton(); login(n); b = body((101, 'x:  ' + 'word ' * (min(size, 60000) // 5))); b += b'\0' * (size - len(b))
        d = msg(106, raw=b) + msg(106, (101, 'bob:  after'))
        while d: k = random.randint(1, 3000); n.feed(d[:k]); d = d[k:]
        assert 'word' in n.text() and 'bob: after' in n.text(); assert len(n.v('gLines')) <= 400; ok(n)
    n = Newton(); login(n); b = body((101, 'bob:  in parts ' + 'z ' * 100)); h = lambda p: struct.pack('>BBHIIII', 0, 0, 106, 5, 0, len(b), len(p)) + p
    n.feed(h(b[:90]) + h(b[90:150]) + h(b[150:]) + msg(106, (101, 'bob:  after'))); assert 'in parts' in n.text() and n.text().endswith('bob: after\n'); ok(n)
    n = Newton(); login(n, users=[(i, 'user %d' % i) for i in range(1, 501)]); k = len(n.v('gUsers')); assert 300 < k <= 500, k
    n.click('Users: %d' % k); assert len(n.popup[0]) == 15; n.pick('More'); n.run(200); assert n.popup[0][0] == 'user 15'; ok(n)

def test_failures():
    n = Newton(); n.click('Connect'); n.click('Connect', n.slips[-1]); assert 'fill in' in n.alerts.pop()
    n = Newton(); n.dns = False; dial(n); n.run(100); assert "find the server" in n.alerts[0]
    for reply, why in ((b'HTTP/1.1', "isn't a Hotline"), (b'TRTP\0\0\0\1', 'refused')):
        n = Newton(); dial(n); n.feed(reply); n.run(100); assert why in n.alerts[0] and 'Connect' in n.buttons(); ok(n)
    n = Newton(); dial(n); n.run(31000); assert "didn't answer" in n.alerts[0]
    n = Newton(); dial(n, login='x', pw='y'); n.sent.clear(); n.feed(b'TRTP\0\0\0\0'); i = sent(n)[0][1]
    n.feed(msg(0, (100, 'Incorrect login.'), i=i, reply=1, err=1)); n.run(100); assert n.alerts == ['The server refused the login: Incorrect login.'] and not n.v('gServers'); ok(n)
    n = Newton(); login(n); n.feed(msg(111, (101, 'Bye'))); n.run(100); assert n.alerts == ['The server disconnected you. Bye']; ok(n)
    n = Newton(); login(n); n.drop(); n.run(100); assert 'closed' in n.alerts[0] and '* Disconnected' in n.text(); ok(n)
    n = Newton(); n.ret('hi'); assert n.status() == 'Tap Connect first.'

def test_garbage():
    """Damaged messages must never raise an error the user sees, or stop the reading."""
    r = random.Random(3); n = Newton(); login(n)
    for _ in range(400):
        t = r.choice([104, 106, 109, 113, 301, 302, 355, 300, 0]); b = bytearray(body((101, 'abc'), (103, 3), (102, 'x'), (114, 9)))
        for _ in range(r.randint(0, 6)): b[r.randrange(len(b))] = r.randrange(256)
        n.feed(msg(t, raw=bytes(b[:r.randint(0, len(b))]), reply=r.choice([0, 0, 1]), i=77)); n.run(5)
    n.feed(msg(106, (101, 'bob:  still here'))); assert 'still here' in n.text(); ok(n)

def test_wrap():
    n = Newton(); r = random.Random(5)
    for w, h in ((320, 434), (480, 274), (240, 320)):
        n.w, n.h = w, h; n.ip.send(n.base, 'viewSetupFormScript', []); wide = n.ip.send(n.base, 'LogWidth', [])
        for _ in range(150):
            t = ' '.join('x' * r.randint(1, r.choice([5, 12, 90])) for _ in range(r.randint(1, 30))); out = Arr()
            n.ip.send(n.base, 'Wrap', [t, wide, out]); assert ''.join(out).replace(' ', '') == t.replace(' ', '')
            assert all(n.ip.fn['strfontwidth'](x, None) <= wide for x in out)
    ok(n)

def test_live():
    a, b = Newton(), Newton()
    for n, nick in ((a, 'Marisa'), (b, 'Robo')):
        n.live = tuple(LIVE); dial(n, nick=nick); n.wait(lambda: n.v('gUsers') is not None and n.slips)
        if PICS and n is a: print('agreement:', n.slips[-1][sym('kids')][1][sym('text')].strip())
        n.click('Agree', n.slips[-1])
    a.wait(lambda: '* Robo joined' in a.text() and 'Users: 2' in a.buttons())
    a.ret('hello from the Newton'); a.wait(lambda: 'Marisa: hello from the Newton' in a.text()); b.wait(lambda: 'Marisa: hello from the Newton' in b.text())
    b.ret('/me waves, caf\u00e9'); a.wait(lambda: '*** Robo waves, caf\u00e9' in a.text())
    a.click('Users: 2'); a.pick('Robo'); s = a.slips[-1]; a.field(s, 'Say', 'just for you'); a.click('Send', s)
    a.run(50); b.wait(lambda: '[From Marisa] just for you' in b.text())
    b.ret('/nick Robot'); a.wait(lambda: '* Robo is now Robot' in a.text())
    b.wait(lambda: '* You are now Robot' in b.text()); assert b.text().count('Robot') == 1
    a.run(240100); a.wait(lambda: 'reply 500 , 2 bytes' in a.v('gNetLog') or 'reply' in a.v('gNetLog')[-1])     # keep-alive is answered
    if PICS: a.shot(PICS + '/live.png')
    b.click('Disconnect'); b.sock.close(); b.sock = None; a.wait(lambda: '* Robot left' in a.text()); ok(a); ok(b)
    c = Newton(); c.live = tuple(LIVE); dial(c, login='admin', pw='wrong'); c.wait(lambda: c.alerts); assert 'refused the login' in c.alerts[0]; print('live:', c.alerts[0]); ok(c)
    print('live server test passed:', a.status())

for t in (test_session, test_account, test_agreement, test_turn, test_big, test_failures, test_garbage, test_wrap): t(); print(t.__name__, 'ok')
if LIVE: test_live()
print('all tests passed')
