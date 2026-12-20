"""Real-phone scenarios: two tabs (phones.py), each checked on what its screen shows (window.__screen in the test build).
  python3 design/build_app.py && python3 design/tests/make_sim.py
  python3 -m http.server 8771 --directory design   (in another terminal)
  python3 design/tests/scenarios.py [name ...]     (no names: all of them)
Screenshots of failures go to design/tests/shots/."""
import json, os, pathlib, sys, time, traceback
sys.path.insert(0, os.path.dirname(__file__))
from phones import Chrome

APP = os.environ.get('APP', 'tests/sim_app.html')
GID = 'scn_pair'
SEATS = {'A': {'name': 'Quad', 'ini': 'qu'}, 'B': {'name': 'Nolf', 'ini': 'no'}}
SHOTS = os.path.join(os.path.dirname(__file__), 'shots')
os.makedirs(SHOTS, exist_ok=True)
results = []


def board(pts_a=None):
    """seat A's numbers, + = A's checkers"""
    pts = [0] * 25
    for a, n in (pts_a or {24: 2, 13: 5, 8: 3, 6: 5, 1: -2, 12: -5, 17: -3, 19: -5}).items(): pts[a] = n
    return {'pts': pts, 'bar': {'A': 0, 'B': 0}, 'off': {'A': 0, 'B': 0}}


def gdoc(**kw):
    d = {'v': 10, 'by': 'B', 'game': 1, 'round': 0, 'phase': 'roll', 'turn': 'A', 'open': {'A': None, 'B': None}, 'board': board(),
         'dice': None, 'cube': {'v': 1, 'owner': None}, 'offerBy': None, 'score': {'A': 0, 'B': 0}, 'result': None, 'to': 5,
         'log': [], 'race': None, 'ro': None, 't0': int(time.time() * 1000) - 3600e3, 'pips': True, 'prev': None}
    d.update(kw)
    return d


class Run:
    def __init__(self, chrome, name):
        self.c, self.name, self.fails, self.n = chrome, name, [], 0

    def phone(self, seat, upright=False):
        p = self.c.tab('about:blank')
        p.size(upright)
        p.go(APP + '?mock&t=%d' % (time.time() * 1000))
        p.seat = seat
        return p

    def seed(self, p, d):
        p.js("Object.keys(localStorage).forEach(function(k){ if (/^mock:|^bgSeen:|^bgEnd:|^bgRo:/.test(k)) localStorage.removeItem(k); });"
             "localStorage.setItem('mock:games/%s', %s)" % (GID, json.dumps(json.dumps(d))))

    def open(self, p, **extra):
        o = {'id': 'no' if p.seat == 'A' else 'qu', 'gid': GID, 'seat': p.seat, 'seats': SEATS, 'name': SEATS['B' if p.seat == 'A' else 'A']['name'], 'ini': 'x', 'to': 5, 'pips': True}
        o.update(extra)
        p.js('BG.open(%s)' % json.dumps(o))

    def doc(self, p):
        return json.loads(p.js("localStorage.getItem('mock:games/%s')" % GID) or 'null')

    def check(self, ok, what, p=None):
        self.n += 1
        if not ok:
            self.fails.append(what)
            shot = ''
            if p is not None:
                shot = p.shot(os.path.join(SHOTS, '%s_%d.png' % (self.name, len(self.fails))))
            print('  ✗', what, ('[' + os.path.basename(shot) + ']') if shot else '', flush=True)
        else:
            print('  ✓', what, flush=True)

    def screen(self, p, what, settled=True):
        p.js('window.__screen(true)'); time.sleep(1.5)   # a first look, so a checker still on its way is not counted
        probs = p.js('window.__screen(%s)' % ('true' if settled else 'false')) or []
        errs = p.js('window.__errors.splice(0)') or []
        self.check(not probs and not errs, '%s: %s screen%s' % (p.seat, what, (' — ' + '; '.join((probs + errs)[:4])) if probs or errs else ' is right'), p)

    def until(self, p, expr, secs=10):
        t = time.time()
        while time.time() - t < secs:
            try:
                if p.js(expr): return True
            except Exception: pass
            time.sleep(0.15)
        return False

    def status(self, p):
        return p.js("document.getElementById('status').textContent")


# ---------------------------------------------------------------------------------------------------------------------
def offer_upright(r):
    """Nolf doubles while Quad opens the game holding the phone upright (home is upright), then turns it sideways."""
    a = r.phone('A', upright=True)
    r.seed(a, gdoc(phase='offered', turn='B', offerBy='B', by='B'))
    r.open(a)
    r.until(a, "__T.G && __T.G.phase === 'offered'", 8)
    time.sleep(2.2)
    a.size(False)
    time.sleep(1.5)
    r.screen(a, 'double arrived upright, phone turned sideways')


def offer_rotate_twice(r):
    """Quad's board is open sideways when Nolf doubles; Quad turns the phone upright and back."""
    a = r.phone('A')
    r.seed(a, gdoc(phase='roll', turn='B', by='A'))
    r.open(a)
    time.sleep(2.5)
    d = r.doc(a); d.update(v=d['v'] + 5, by='B', phase='offered', turn='B', offerBy='B')
    a.js("localStorage.setItem('mock:games/%s', %s); window.dispatchEvent(new StorageEvent('storage', {key: 'mock:games/%s'}))" % (GID, json.dumps(json.dumps(d)), GID))
    r.until(a, "__T.G.phase === 'offered'", 5); time.sleep(2)
    r.screen(a, 'double arrived sideways')
    a.size(True); time.sleep(0.8); a.size(False); time.sleep(1.5)
    r.screen(a, 'double, after turning upright and back')


MID = {24: 1, 20: 1, 13: 4, 8: 3, 6: 4, 5: 2, 1: -2, 12: -4, 17: -2, 19: -4, 21: -2, 3: -1}  # 15 / 15


def move_doc(seat='B', vals=(5, 1)):
    return gdoc(phase='move', turn=seat, by=seat, board=board(MID),
                dice={'by': seat, 'n': 'n1', 't': None, 'list': [{'v': v, 'used': False} for v in vals]})


def open_variants(r):
    """Nolf opens a game where it's his move, in every way a phone can: upright then turned, turned during the
    opening animation, sent to the background during it, opened twice quickly."""
    cases = [('sideways', False, None), ('upright, then turned', True, 'turn'), ('turned during the case animation', True, 'turn-early'),
             ('background during the case animation', False, 'bg'), ('upright + background, then turned', True, 'bg-turn')]
    for label, up, what in cases:
        b = r.phone('B', upright=up)
        r.seed(b, move_doc())
        r.open(b)
        if what == 'turn-early': time.sleep(0.3); b.size(False)
        if what in ('bg', 'bg-turn'): time.sleep(0.4); b.background(); time.sleep(2); b.foreground()
        if what in ('turn', 'bg-turn'): time.sleep(1.5); b.size(False)
        time.sleep(4)
        r.screen(b, 'opened ' + label)
        b.ws.call('Page.close')


def reopen_variants(r):
    """Nolf's board was open; he goes home and back, or the app goes to the background, while Quad plays."""
    a, b = r.phone('A'), r.phone('B')
    r.seed(a, move_doc('A', (6, 5)))
    r.open(a); r.open(b); time.sleep(4)
    r.screen(b, 'watching')
    # Quad plays 6-5 (24/13) and hands over; Nolf's board is closed meanwhile
    b.js('BG.close()')
    a.js("__T.stepMove(24, 18, 6); __T.stepMove(18, 13, 5); __T.afterMyMove(); __T.handOver(null)")
    time.sleep(2.5)
    b.size(True); r.open(b); time.sleep(1); b.size(False); time.sleep(8)
    r.screen(b, 'back to the board (upright, then turned) after Quad played')
    b.background(); time.sleep(1)
    a.js("BG.close()")
    time.sleep(1); b.foreground(); time.sleep(3)
    r.screen(b, 'after the app came back from the background')


RACE = {6: 3, 5: 3, 4: 3, 3: 2, 2: 2, 1: 2, 19: -3, 20: -3, 21: -3, 22: -2, 23: -2, 24: -2}
OVER = "__T.G && __T.G.phase === 'over' && !document.getElementById('over').hidden"


def rollout_variants(r):
    """A race is rolled out (Quad answers yes, Nolf had already). While it replays, each phone does something a
    phone does; both must reach the end card with the board at the final position."""
    for what in ['nothing', 'B background', 'B closes and reopens', 'B turns upright and back', 'B taps to skip',
                 'A background', 'A closes and reopens', 'A starts the next game at once', 'B reloads']:
        a, b = r.phone('A'), r.phone('B')
        r.seed(a, gdoc(phase='roll', turn='A', by='B', board=board(RACE), race={'A': None, 'B': True}, score={'A': 1, 'B': 1}))
        r.open(b); r.open(a)
        if not r.until(a, "__T.G.asking && !!document.querySelector('#note button[data-a=\"1\"]')", 8):
            r.check(False, what + ': Quad is asked to roll out', a); continue
        a.js("document.querySelector('#note button[data-a=\"1\"]').click()")
        time.sleep(3)
        if what == 'B background': b.background(); time.sleep(6); b.foreground()
        if what == 'A background': a.background(); time.sleep(6); a.foreground()
        if what == 'B closes and reopens': b.js('BG.close()'); time.sleep(3); r.open(b)
        if what == 'A closes and reopens': a.js('BG.close()'); time.sleep(3); r.open(a)
        if what == 'B turns upright and back': b.size(True); time.sleep(2); b.size(False)
        if what == 'B taps to skip': b.tap(300, 200)
        if what == 'B reloads': b.go(APP + '?mock&t=%d' % (time.time() * 1000)); r.open(b)
        if what == 'A starts the next game at once':
            r.until(a, OVER, 90); time.sleep(0.5); a.js("var g=document.getElementById('again'); g && g.click()")
        for p in (a, b):
            if what == 'A starts the next game at once' and p is a: continue
            ok = r.until(p, OVER, 100)
            r.check(ok, '%s: %s — %s reaches the end card (%s, “%s”)' % (what, p.seat, 'Quad' if p is a else 'Nolf', p.js('__T.G.phase'), r.status(p)), p)
            if ok: time.sleep(0.5); r.screen(p, what + ', end of the roll-out')
        if what == 'A starts the next game at once':
            r.until(b, "__T.G && document.getElementById('again') && !document.getElementById('over').hidden", 5)
        for p in (a, b): p.ws.call('Page.close')


def wiped_pictures(r):
    """The phone wipes the board's kept pictures while the app is in the background (Nolf's empty board)."""
    b = r.phone('B')
    r.seed(b, move_doc()); r.open(b); time.sleep(4)
    r.check(b.js('__T.cachesOk()'), 'B: the kept pictures are seen as fine when they are', b)
    b.background(); time.sleep(1); b.foreground(); b.js('__T.wipe()')
    r.check(not b.js('__T.cachesOk()'), 'B: a wiped picture is noticed')
    time.sleep(3)
    r.check(b.js('__T.cachesOk()'), 'B: and made again within 3 s', b)
    b.shot(os.path.join(SHOTS, 'wiped_after.png'))


def tap_point(p, a):
    """A tap (pointer events) on one of seat A's points (his own numbering: 1 = his last home point, bottom right), worked
    out from the board's layout (game.html layout())."""
    xy = p.js("(function(a){var cv=document.getElementById('board'),r=cv.getBoundingClientRect(),W=r.width,H=r.height,f=11,bw=Math.round(W*0.05),tw=Math.round(W*0.056);"
              "var pw=(W-2*f-bw-5-tw)/12,rr=Math.min(pw*0.45,(H-2*f)/13.5),top=a>=13,c=a>=19?6+a-19:a>=13?a-13:12-a;"
              "var x=r.left+(c<6?f+c*pw:f+6*pw+bw+(c-6)*pw)+pw/2,y=r.top+(top?f+rr:H-f-rr);"
              "['pointerdown','pointerup'].forEach(function(t){cv.dispatchEvent(new PointerEvent(t,{clientX:x,clientY:y,pointerId:7,isPrimary:true,bubbles:true,pointerType:'mouse'}));});"
              "return [x,y];})(%d)" % a)


def elo_after_match(r):
    """With accounts (the deployed page on a fake Firebase): Quad wins a 1-point match against Nolf. The match is
    saved once, both phones' Elo moves by the same amount, and Nolf's phone only shows it once it has shown the end."""
    ck = {'m': 'bone', 't': 2, 'f': 'rosette', 'i': 'brass', 'a': 0.2, 's': 4242}
    pts = [0] * 25; pts[1] = 1; pts[19] = -5; pts[20] = -5
    near = gdoc(v=10, by='B', phase='move', turn='A', board={'pts': pts, 'bar': {'A': 0, 'B': 0}, 'off': {'A': 14, 'B': 5}},
                dice={'by': 'A', 'n': 'e1', 't': None, 'list': [{'v': 6, 'used': False}, {'v': 5, 'used': False}]}, to=1)
    seed = {'players/ua': {'name': 'Quad', 'ck': ck, 'elo': 1500, 't': 1}, 'players/ub': {'name': 'Nolf', 'ck': ck, 'elo': 1500, 't': 2},
            'games/ua_ub': {'j': json.dumps(near), 't': 1}}
    def phone(uid):
        p = r.c.tab('about:blank'); p.size(True)
        p.ws.call('Page.navigate', url=os.environ.get('BASE', 'http://localhost:8771/') + 'tests/' + os.environ.get('CLOUD_APP', 'sim_cloud.html') + '?as=%s&t=%d' % (uid, time.time() * 1000))
        r.until(p, "document.readyState === 'complete' && !!window.BG", 10)
        return p
    a = phone('ua')
    a.js("Object.keys(localStorage).forEach(function(k){ if (/^fb:|^bgEnd:|^bgSeen:/.test(k)) localStorage.removeItem(k); });" +
         ''.join("localStorage.setItem('fb:%s', %s);" % (k, json.dumps(json.dumps(v))) for k, v in seed.items()) + "location.reload()")
    time.sleep(1); r.until(a, "!!window.BG && document.querySelectorAll('.star').length >= 2", 10)
    b = phone('ub'); r.until(b, "document.querySelectorAll('.star').length >= 2", 10)
    elo = "(function(){var o={}; document.querySelectorAll('.star').forEach(function(s){var m=(s.getAttribute('aria-label')||'').match(/^(.*), Elo (\\d+)/); if(m && m[1] !== 'Computer') o[m[1]]=+m[2];}); return o;})()"
    r.check(a.js(elo) == {'Quad': 1500, 'Nolf': 1500}, 'before: everyone at 1500 (%s)' % a.js(elo), a)
    a.size(False)
    a.js("BG.open({id: 'ub', gid: 'ua_ub', seat: 'A', seats: {A: {name: 'Quad', ini: 'ua'}, B: {name: 'Nolf', ini: 'ub'}}, name: 'Nolf', ini: 'ub', to: 1, pips: true, newMatch: false})")
    r.until(a, "document.getElementById('status').textContent === 'Your move.'", 10)
    tap_point(a, 1)  # nothing plays by itself: he bears it off with a tap
    r.check(r.until(a, OVER, 20), 'Quad bears off his last checker and sees the end card', a)
    r.check(r.until(a, "!!localStorage.getItem('fb:matches/ua_ub_1')", 5), 'the match is saved once, as matches/ua_ub_1')
    m = json.loads(a.js("localStorage.getItem('fb:matches/ua_ub_1')") or 'null') or {}
    r.check(m.get('winner') == 'ua' and m.get('loser') == 'ub' and m.get('to') == 1, 'with Quad as the winner, match to 1 (%s)' % m)
    a.js('BG.close()'); a.size(True); time.sleep(1.5)
    ea = a.js(elo)
    r.check(ea.get('Quad', 0) > 1500 and ea.get('Nolf', 9999) < 1500 and ea['Quad'] - 1500 == 1500 - ea['Nolf'], 'Quad’s phone: Quad up, Nolf down by the same (%s)' % ea, a)
    eb = b.js(elo)
    r.check(eb == {'Quad': 1500, 'Nolf': 1500}, 'Nolf’s phone, end not seen yet: no change, so no spoiler (%s)' % eb, b)
    b.size(False)
    b.js("BG.open({id: 'ua', gid: 'ua_ub', seat: 'B', seats: {A: {name: 'Quad', ini: 'ua'}, B: {name: 'Nolf', ini: 'ub'}}, name: 'Quad', ini: 'ua', to: 1, pips: true, newMatch: false})")
    r.check(r.until(b, OVER, 20), 'Nolf opens the game and sees the end card', b)
    b.js('BG.close()'); b.size(True); time.sleep(1.5)
    eb = b.js(elo)
    r.check(eb == ea, 'Nolf’s phone now shows the same Elo as Quad’s (%s)' % eb, b)
    n = b.js("Object.keys(localStorage).filter(function(k){return /^fb:matches\\//.test(k)}).length")
    r.check(n == 1, 'still one match saved, not two (%s)' % n)
    for p in (a, b): p.ws.call('Page.close')


def cloud_phone(r, uid):
    p = r.c.tab('about:blank'); p.size(True)
    url = os.environ.get('BASE', 'http://localhost:8771/') + 'tests/' + os.environ.get('CLOUD_APP', 'sim_cloud.html') + '?as=%s&t=%d' % (uid, time.time() * 1000)
    for _ in range(3):
        p.ws.call('Page.navigate', url=url)
        if r.until(p, "location.protocol === 'http:' && document.readyState === 'complete' && !!window.BG", 15): break
    return p


def opening_from_hand(r, a):
    """The opening die, one alone: a finger held on the board picks it up and it goes round the finger; let go on the
    board, it is thrown from there."""
    b = a.js("(function(){var q=document.getElementById('board').getBoundingClientRect();return [q.left,q.top,q.width,q.height]})()")
    T = lambda t, *p: a.ws.call('Input.dispatchTouchEvent', type=t, touchPoints=list(p))
    look = "(function(){var h=__T.HAND;return h&&{th:h.th,n:h.ds.length}})()"
    T('touchStart', {'x': b[0] + b[2] * .6, 'y': b[1] + b[3] * .55, 'id': 0}); time.sleep(1.0); h1 = a.js(look); time.sleep(0.6); h2 = a.js(look)
    r.check(bool(h1) and h1['n'] == 1, 'the opening die is picked up by the held finger (%s)' % h1, a)
    r.check(bool(h1 and h2) and h2['th'] - h1['th'] > 0.5, 'and goes round it', a)
    T('touchEnd'); time.sleep(0.4)
    r.check(a.js("!__T.HAND && __T.D.some(function(d){return d.live && d.side === __T.ME})"), 'let go: it is thrown (%s)' % a.js('__T.G.phase'), a)


def invite_new_match(r):
    """With accounts: Quad and Nolf have never played. Quad opens Nolf's card and taps Play: nothing is thrown for him, he
    throws his opening die himself, holding it round his finger first. Nolf's phone must show the challenge (his turn),
    open it, see Quad's opening die, and throw his own. Also times how long each step takes to reach the other phone."""
    ck = {'m': 'bone', 't': 2, 'f': 'rosette', 'i': 'brass', 'a': 0.2, 's': 4242}
    seed = {'players/ua': {'name': 'Quad', 'ck': ck, 'elo': 1500, 't': 1}, 'players/ub': {'name': 'Nolf', 'ck': ck, 'elo': 1500, 't': 2}}
    a = cloud_phone(r, 'ua')
    a.js("Object.keys(localStorage).forEach(function(k){ if (/^fb:|^bgEnd:|^bgSeen:|^newMatch/.test(k)) localStorage.removeItem(k); });" +
         ''.join("localStorage.setItem('fb:%s', %s);" % (k, json.dumps(json.dumps(v))) for k, v in seed.items()) + "location.reload()")
    time.sleep(1); r.until(a, "!!window.BG && document.querySelectorAll('.star').length >= 2", 10)
    b = cloud_phone(r, 'ub'); r.until(b, "document.querySelectorAll('.star').length >= 2", 10)
    tap_star = "(function(n){var s=[].filter.call(document.querySelectorAll('.star'),function(x){return (x.getAttribute('aria-label')||'').indexOf(n+',')===0})[0]; if(!s) return false; var o={bubbles:true,pointerId:1,clientX:0,clientY:0}; s.dispatchEvent(new PointerEvent('pointerdown',o)); s.dispatchEvent(new PointerEvent('pointerup',o)); return true;})"
    r.check(a.js(tap_star + "('Nolf')"), 'Quad taps Nolf on home', a)
    # just after loading, headless Chrome can freeze over 0.4 s between finger down and up: that is a hold, not a tap
    if not r.until(a, "!!document.querySelector('#card.open [data-act=board]')", 2): a.js(tap_star + "('Nolf')")
    r.check(r.until(a, "!!document.querySelector('#card.open [data-act=board]')", 5), 'Nolf’s card shows a Play button', a)
    r.check(r.until(a, "document.querySelectorAll('#card.open .cpick canvas').length === 2", 5), 'the card offers the white and black checkers', a)
    a.js("(function(){var b=document.querySelector('#card.open .cpick[data-c=\"1\"]'); b.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,pointerId:3,clientX:5})); b.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,pointerId:3,clientX:5}));})()")
    r.check('black' in (a.js("document.getElementById('colHint').textContent") or '').split(',')[0], 'Quad taps black: %s' % a.js("document.getElementById('colHint').textContent"), a)
    a.size(False)
    a.js("document.querySelector('#card.open .big[data-act=board]').click()")
    t0 = time.time()
    r.check(r.until(a, "!!localStorage.getItem('fb:games/ua_ub')", 10), 'the new match is saved (games/ua_ub)', a)
    d = json.loads(json.loads(a.js("localStorage.getItem('fb:games/ua_ub')") or 'null')['j']) if a.js("localStorage.getItem('fb:games/ua_ub')") else {}
    r.check(d.get('phase') == 'opening' and d.get('open') == {'A': None, 'B': None}, 'it is the opening, and no die has been thrown for Quad (%s)' % [d.get('phase'), d.get('open')])
    r.check(d.get('col') == {'A': 1, 'B': 0}, 'Quad is black, Nolf white, in the shared game (%s)' % d.get('col'))
    r.check(r.until(a, "__T.TONE && __T.TONE.me === 1 && __T.TONE.them === 0", 5), 'Quad’s board draws him black (%s)' % a.js("JSON.stringify(__T.TONE)"), a)
    r.check(r.until(a, "__T.G && __T.G.phase === 'opening' && __T.canThrow()", 8), 'Quad’s board: his opening throw is next (%s)' % a.js("__T.G && __T.G.phase"), a)
    time.sleep(2.5)   # the case opens and the checkers are put in place
    opening_from_hand(r, a)
    r.check(r.until(a, "(function(){var d=JSON.parse(JSON.parse(localStorage.getItem('fb:games/ua_ub')).j); return !!(d.open && d.open.A && d.open.A.t);})()", 6),
            'his die, thrown by him, is in the shared game', a)
    yours = "(function(){var s=[].filter.call(document.querySelectorAll('.star'),function(x){return (x.getAttribute('aria-label')||'').indexOf('Quad,')===0})[0]; return !!s && /yours/.test(s.querySelector('.orb').className);})()"
    ok = r.until(b, yours, 10)
    r.check(ok, 'Nolf’s home shows Quad waiting for him after %.1f s (%s)' % (time.time() - t0, b.js("[].map.call(document.querySelectorAll('.star'),function(x){return x.getAttribute('aria-label')+' '+x.className}).join(' | ')")), b)
    b.size(False)
    b.js("BG.open({id: 'ua', gid: 'ua_ub', seat: 'B', seats: {A: {name: 'Quad', ini: 'ua'}, B: {name: 'Nolf', ini: 'ub'}}, name: 'Quad', ini: 'ua', to: 5, pips: true, newMatch: false})")
    r.check(r.until(b, "__T.G && __T.G.phase === 'invite' && !!document.querySelector('#over .card3.inv')", 10), 'Nolf sees the invitation card (%s)' % b.js("__T.G && __T.G.phase"), b)
    time.sleep(1.5); b.shot(os.path.join(SHOTS, 'invite_card.png'))
    r.check(not b.js("__T.canThrow()"), 'he can’t throw before accepting')
    r.check(b.js("document.querySelector('#over .pc.on').dataset.t") == '0', 'the card offers him white (Quad picked black)')
    b.js("(function(){var c=document.querySelector('#over .pc[data-t=\"1\"] canvas'); c.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,pointerId:4,clientX:5})); c.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,pointerId:4,clientX:5}));})()")
    r.check(b.js("document.querySelector('#over .pc.on').dataset.t") == '1', 'he taps black: it is his now', b)
    b.js("document.getElementById('again').click()")
    r.check(r.until(b, "document.getElementById('over').hidden && __T.G.phase === 'opening'", 5), 'he accepts: the card goes, his throw is next', b)
    r.check(r.until(a, "__T.TONE && __T.TONE.me === 0", 8), 'Quad’s board turns him white (%s)' % a.js("JSON.stringify(__T.TONE)"), a)
    d = json.loads(json.loads(a.js("localStorage.getItem('fb:games/ua_ub')"))['j'])
    r.check(d.get('col') == {'A': 0, 'B': 1} and not d.get('inv'), 'the shared game: Quad white, Nolf black, accepted (%s, inv %s)' % (d.get('col'), d.get('inv')))
    r.check(b.js("__T.TONE.me === 1 && __T.TONE.them === 0"), 'Nolf’s board draws him black (%s)' % b.js("JSON.stringify(__T.TONE)"), b)
    r.check(r.until(b, "__T.canThrow()", 5), 'Nolf can throw his opening die', b)
    b.js("__T.myThrow()")
    t1 = time.time()
    started = "__T.G && ['move','remote','roll'].indexOf(__T.G.phase) >= 0"
    while time.time() - t1 < 25 and not a.js(started):
        for p in (a, b):   # a tie: both throw again
            if p.js("__T.G.phase === 'opening' && __T.canThrow()"): p.js('__T.myThrow()')
        time.sleep(0.5)
    r.check(a.js(started), 'Quad’s phone learns who starts after %.1f s (%s)' % (time.time() - t1, a.js("__T.G && __T.G.phase")), a)
    for p in (a, b): p.ws.call('Page.close')


def invite_elsewhere(r):
    """An invitation open on this phone is accepted on the player's other device: the card goes here too, whether the
    game is still at the opening or already under way, and the board can be played."""
    for what, then in (('accepted', {}), ('accepted and under way', {'phase': 'move', 'turn': 'B', 'by': 'B', 'dice': {'by': 'B', 'n': 'n1', 't': None, 'list': [{'v': 6, 'used': False}, {'v': 2, 'used': False}]}})):
        b = r.phone('B'); d = gdoc(phase='opening', turn=None, by='A', inv='A', open={'A': {'v': 2, 'n': 'o1', 't': None}, 'B': None}, col={'A': 0, 'B': 1})
        r.seed(b, d); r.open(b)
        r.check(r.until(b, "__T.G && __T.G.phase === 'invite' && !!document.querySelector('#over .card3.inv')", 8), 'the invitation is up (%s)' % what, b)
        time.sleep(1.2); r.check(b.js("!document.getElementById('over').hidden"), 'and it stays while nobody answers', b)
        d = dict(d, v=11, inv=None, by='B', **{k: v for k, v in then.items() if k != 'by'})
        b.js("(function(){var k='mock:games/%s', n=%s; localStorage.setItem(k,n); window.dispatchEvent(new StorageEvent('storage',{key:k,newValue:n}));})();0" % (GID, json.dumps(json.dumps(d))))
        r.check(r.until(b, "document.getElementById('over').hidden", 5), what + ' on the other device: the card goes here too', b)
        r.check(r.until(b, "__T.canThrow()" if not then else "__T.G.phase === 'move' && __T.G.turn === __T.ME", 5), 'and the board is his to play (%s)' % b.js('__T.G.phase'), b)
        time.sleep(1.5); r.screen(b, what + ' elsewhere'); close(b)


def invite_old_friend(r):
    """With accounts: Quad and Nolf finished a match long ago. A phone that has shown its end goes straight to what is
    new (Quad's Play, Nolf's invitation); a phone that never showed it shows the end first."""
    ck = {'m': 'bone', 't': 2, 'f': 'rosette', 'i': 'brass', 'a': 0.2, 's': 4242}
    pts = [0] * 25; pts[19] = -5; pts[20] = -5
    lg = [{'s': 'A', 'd': [6, 5], 'h': 0, 'z': False, 'm': '1.0.6', 'pre': {'pts': [0] + [1] + [0] * 17 + [-5, -5] + [0] * 4, 'bar': {'A': 0, 'B': 0}, 'off': {'A': 14, 'B': 5}}}]
    old = gdoc(v=40, by='A', game=3, phase='over', turn=None, board={'pts': pts, 'bar': {'A': 0, 'B': 0}, 'off': {'A': 15, 'B': 5}},
               score={'A': 3, 'B': 1}, to=3, result={'winner': 'A', 'pts': 1}, log=lg)
    for seen in (True, False):
        seed = {'players/ua': {'name': 'Quad', 'ck': ck, 'elo': 1500, 't': 1}, 'players/ub': {'name': 'Nolf', 'ck': ck, 'elo': 1500, 't': 2},
                'games/ua_ub': {'j': json.dumps(old), 't': 1},
                'matches/ua_ub_3': {'players': ['ua', 'ub'], 'winner': 'ua', 'loser': 'ub', 'to': 3, 'score': [3, 1], 't': 1}}
        a = cloud_phone(r, 'ua')
        marks = "localStorage.setItem('bgEnd:ua_ub_3:A','1');localStorage.setItem('bgEnd:ua_ub_3:B','1');" if seen else ''
        a.js("Object.keys(localStorage).forEach(function(k){ if (/^fb:|^bgEnd:|^bgSeen:|^newMatch/.test(k)) localStorage.removeItem(k); });" + marks +
             ''.join("localStorage.setItem('fb:%s', %s);" % (k, json.dumps(json.dumps(v))) for k, v in seed.items()) + "location.reload()")
        time.sleep(1); r.until(a, "!!window.BG && document.querySelectorAll('.star').length >= 2", 10)
        tag = '(old end seen)' if seen else '(old end never shown)'
        a.size(False)
        a.js("BG.open({id: 'ub', gid: 'ua_ub', seat: 'A', seats: {A: {name: 'Quad', ini: 'ua'}, B: {name: 'Nolf', ini: 'ub'}}, name: 'Nolf', ini: 'ub', to: 5, pips: true, col: 0, newMatch: true})")
        if not seen:
            r.check(r.until(a, ENDCARD, 8), tag + ' Quad is shown how it ended before anything new', a)
            click(a, '#again'); r.check(r.until(a, SETUP, 4), tag + ' then the set-up card', a); click(a, '#send')
        ok = r.until(a, "(function(){var d=JSON.parse(JSON.parse(localStorage.getItem('fb:games/ua_ub')).j); return d.game === 4 && d.phase === 'opening';})()", 6)
        r.check(ok, tag + ' Quad’s new match is saved', a)
        time.sleep(0.5)
        bad = a.js("!document.getElementById('over').hidden || (__T.G && (__T.G.phase === 'over' || __T.G.phase === 'replay'))")
        r.check(not bad and r.until(a, "__T.G.phase === 'opening' && __T.canThrow() && /Throw your die/.test(document.getElementById('status').textContent)", 6),
                tag + ' Quad sees his new opening, not the old end (%s, “%s”)' % (a.js("__T.G && __T.G.phase"), a.js("document.getElementById('status').textContent")), a)
        b = cloud_phone(r, 'ub'); r.until(b, "document.querySelectorAll('.star').length >= 2", 10)
        b.size(False)
        b.js("BG.open({id: 'ua', gid: 'ua_ub', seat: 'B', seats: {A: {name: 'Quad', ini: 'ua'}, B: {name: 'Nolf', ini: 'ub'}}, name: 'Quad', ini: 'ua', to: 5, pips: true, newMatch: false})")
        if not seen:
            r.check(r.until(b, ENDCARD, 8), tag + ' Nolf is shown how it ended first', b); click(b, '#again')
        r.check(r.until(b, "!!document.querySelector('#over .card3.inv')", 8), tag + ' Nolf gets the invitation (%s)' % b.js("__T.G && __T.G.phase"), b)
        if not seen:
            # Nolf turns it down; Quad is home by then
            a.js('BG.close()'); a.size(True); time.sleep(0.5)
            b.js("document.getElementById('invNo').click()")
            r.check(r.until(b, "document.getElementById('gv').hidden", 5), 'Nolf taps Not now: his board closes', b)
            r.check(r.until(a, "/passed on your invitation/.test(document.getElementById('toastIn').textContent) && document.getElementById('toast').classList.contains('show')", 6),
                    'Quad’s home says so, briefly: “%s”' % a.js("document.getElementById('toastIn').textContent"), a)
            a.js("location.reload()"); time.sleep(1); r.until(a, "!!window.BG && document.querySelectorAll('.star').length >= 2", 10); time.sleep(1.5)
            r.check(not a.js("document.getElementById('toast').classList.contains('show')"), 'only once: not again when he reopens the app', a)
            a.size(False)
            a.js("BG.open({id: 'ub', gid: 'ua_ub', seat: 'A', seats: {A: {name: 'Quad', ini: 'ua'}, B: {name: 'Nolf', ini: 'ub'}}, name: 'Nolf', ini: 'ub', to: 3, pips: true, col: 1, newMatch: false})")
            ok = r.until(a, "(function(){var d=JSON.parse(JSON.parse(localStorage.getItem('fb:games/ua_ub')).j); return d.game === 5 && d.phase === 'opening' && d.inv === 'A';})()", 6)
            r.check(ok, 'Quad asks again: a new invitation, game 5 (%s)' % a.js("(function(){var d=JSON.parse(JSON.parse(localStorage.getItem('fb:games/ua_ub')).j); return [d.game, d.phase, d.inv];})()"), a)
            r.check(r.until(b, "!!document.querySelector('#over .card3.inv')", 8) or (b.js("BG.open({id: 'ua', gid: 'ua_ub', seat: 'B', seats: {A: {name: 'Quad', ini: 'ua'}, B: {name: 'Nolf', ini: 'ub'}}, name: 'Quad', ini: 'ua', to: 3, pips: true, newMatch: false})") or r.until(b, "!!document.querySelector('#over .card3.inv')", 8)),
                    'Nolf gets the new invitation', b)
        for p in (a, b): p.ws.call('Page.close')


def note_corner(r):
    """The note's folded corner takes you home. Quad's end card: a short pull on the corner falls back, a tap puts the
    board away, and opening it again shows the end again. Nolf's invitation: pulled far, it is put away the same way,
    the invitation still waiting, and it is there again when he opens the board."""
    ck = {'m': 'bone', 't': 2, 'f': 'rosette', 'i': 'brass', 'a': 0.2, 's': 4242}
    pts = [0] * 25; pts[19] = -5; pts[20] = -5
    old = gdoc(v=40, by='A', game=3, phase='over', turn=None, board={'pts': pts, 'bar': {'A': 0, 'B': 0}, 'off': {'A': 15, 'B': 5}},
               score={'A': 3, 'B': 1}, to=3, result={'winner': 'A', 'pts': 1})
    seed = {'players/ua': {'name': 'Quad', 'ck': ck, 'elo': 1500, 't': 1}, 'players/ub': {'name': 'Nolf', 'ck': ck, 'elo': 1500, 't': 2},
            'games/ua_ub': {'j': json.dumps(old), 't': 1}}
    open_a = "BG.open({id: 'ub', gid: 'ua_ub', seat: 'A', seats: {A: {name: 'Quad', ini: 'ua'}, B: {name: 'Nolf', ini: 'ub'}}, name: 'Nolf', ini: 'ub', to: 5, pips: true, col: 0, newMatch: false})"
    open_b = "BG.open({id: 'ua', gid: 'ua_ub', seat: 'B', seats: {A: {name: 'Quad', ini: 'ua'}, B: {name: 'Nolf', ini: 'ub'}}, name: 'Quad', ini: 'ua', to: 5, pips: true, newMatch: false})"
    doc = "(function(){var d=JSON.parse(JSON.parse(localStorage.getItem('fb:games/ua_ub')).j); return [d.game, d.phase, d.inv || null];})()"
    flat = "(function(){var s=document.querySelector('#over .sheet3'); return !!s && Math.abs(parseFloat(s.style.getPropertyValue('--s') || '26') - 26) < 1.5 && !s.style.transform && !s.classList.contains('going');})()"
    a = cloud_phone(r, 'ua')
    a.js("Object.keys(localStorage).forEach(function(k){ if (/^fb:|^bgEnd:|^bgSeen:|^newMatch/.test(k)) localStorage.removeItem(k); });" +
         ''.join("localStorage.setItem('fb:%s', %s);" % (k, json.dumps(json.dumps(v))) for k, v in seed.items()) + "location.reload()")
    time.sleep(1); r.until(a, "!!window.BG && document.querySelectorAll('.star').length >= 2", 10)
    a.size(False); a.js(open_a)
    r.check(r.until(a, ENDCARD, 15), 'Quad sees the end card', a)
    a.ws.call('Page.bringToFront'); time.sleep(0.8)
    c = centre(a, '#over .ear3')
    drag(a, c, (c[0] - 20, c[1] + 20), steps=6)
    r.check(r.until(a, flat, 3) and a.js(ENDCARD) and not a.js("document.getElementById('gv').hidden"), 'a short pull on the corner: it falls back', a)
    under = a.js("(function(){var e=document.elementFromPoint(%f,%f);return e?(e.className||e.tagName):null;})()" % (c[0], c[1]))
    a.tap(*c)
    r.check(r.until(a, "!!document.querySelector('#over .sheet3.going') || document.getElementById('gv').hidden", 1.5), 'a tap on the corner: the note goes (under the finger: %s)' % under, a)
    r.check(r.until(a, "document.getElementById('gv').hidden", 3), 'then the board is put away', a)
    r.check(a.js(doc) == [3, 'over', None], 'nothing changed in the shared game (%s)' % a.js(doc))
    a.js(open_a)
    r.check(r.until(a, ENDCARD, 8) and a.js(flat), 'opening the board again shows the end card again, laid flat', a)
    click(a, '#again'); r.until(a, SETUP, 4); click(a, '#send')
    r.check(r.until(a, "(function(){var d=JSON.parse(JSON.parse(localStorage.getItem('fb:games/ua_ub')).j); return d.game === 4 && d.inv === 'A';})()", 6), 'Quad challenges Nolf', a)
    b = cloud_phone(r, 'ub'); r.until(b, "document.querySelectorAll('.star').length >= 2", 10)
    b.size(False); b.js(open_b)
    if r.until(b, ENDCARD, 8): click(b, '#again')
    r.check(r.until(b, INVITE, 8), 'Nolf gets the invitation', b)
    b.ws.call('Page.bringToFront'); time.sleep(0.8)
    c = centre(b, '#over .ear3')
    drag(b, c, (c[0] - 160, c[1] + 160), steps=10)
    r.check(r.until(b, "!!document.querySelector('#over .sheet3.going') || document.getElementById('gv').hidden", 1), 'pulled far, the note goes (fold %s)' % b.js("(document.querySelector('#over .sheet3')||{style:{getPropertyValue:function(){}}}).style.getPropertyValue('--s')"), b)
    r.check(r.until(b, "document.getElementById('gv').hidden", 3), 'pulled far, the invitation is put away with the board', b)
    r.check(b.js(doc) == [4, 'opening', 'A'], 'the invitation is still waiting (%s)' % b.js(doc))
    b.js(open_b)
    r.check(r.until(b, INVITE, 8) and b.js(flat), 'opening the board again: the invitation is there again', b)
    for p in (a, b): p.ws.call('Page.close')


# ---------- the doubling die: put in at any time, taken back until it is answered ----------
def centre(p, sel):
    return p.js("(function(){var r=document.querySelector(%s).getBoundingClientRect();return [r.left+r.width/2,r.top+Math.min(r.height,56)/2];})()" % json.dumps(sel))


def half(p, mine=True):
    """a spot well inside one half of the playing area (yours is the right one)"""
    return p.js("(function(){var r=document.getElementById('board').getBoundingClientRect();return [r.left+r.width*%s,r.top+r.height*0.4];})()" % ('0.72' if mine else '0.28'))


def drag(p, a, b, steps=10):
    p.ws.call('Input.dispatchTouchEvent', type='touchStart', touchPoints=[{'x': a[0], 'y': a[1]}])
    for i in range(1, steps + 1):
        p.ws.call('Input.dispatchTouchEvent', type='touchMove', touchPoints=[{'x': a[0] + (b[0] - a[0]) * i / steps, 'y': a[1] + (b[1] - a[1]) * i / steps}])
        time.sleep(0.03)
    p.ws.call('Input.dispatchTouchEvent', type='touchEnd', touchPoints=[])


def drop_die(p): drag(p, centre(p, '#cube'), half(p))
def drag_back(p): drag(p, centre(p, '#cubeFloat'), centre(p, '#cube'))
def double_tap_die(p):
    c = centre(p, '#cubeFloat'); p.tap(*c); time.sleep(0.12); p.tap(*c)


def fields(r, p):
    d = r.doc(p); return (d['phase'], d['turn'], d.get('offerBy'), d['cube']['v'], d['cube']['owner'])


def both(r, **kw):
    a, b = r.phone('A'), r.phone('B')
    r.seed(a, gdoc(**kw)); r.open(a); r.open(b); time.sleep(4)
    return a, b


def close(*ps):
    for p in ps: p.ws.call('Page.close')


def double_take_back(r):
    """Quad doubles and takes it back, by dragging the die off the board and by tapping it twice; Nolf sees it go."""
    for how, undo in (('dragged back', drag_back), ('tapped twice', double_tap_die)):
        a, b = both(r, phase='roll', turn='A', by='B')
        drop_die(a)
        r.check(r.until(b, "__T.G.phase === 'offered'", 8), how + ': Nolf is doubled (%s)' % [fields(r, a)], b)
        time.sleep(2)
        r.screen(a, how + ', double waiting for an answer')
        undo(a)
        r.check(r.until(a, "__T.G.phase === 'roll' && __T.canThrow()", 5), how + ': Quad has it back and can throw (%s, “%s”)' % (a.js('__T.G.phase'), r.status(a)), a)
        r.check(r.until(b, "__T.G.phase === 'remote'", 5) and 'took the double back' in r.status(b), how + ': Nolf is told (%s, “%s”)' % (b.js('__T.G.phase'), r.status(b)), b)
        r.check(fields(r, a) == ('roll', 'A', None, 1, None), how + ': the shared game is Quad to throw, cube at 1 (%s)' % [fields(r, a)])
        time.sleep(1.5); r.screen(a, how + ', after'); r.screen(b, how + ', after')
        drop_die(a)
        r.check(r.until(b, "__T.G.phase === 'offered'", 8), how + ': he can double again', b)
        time.sleep(2); b.js('__T.takeDouble()')
        r.check(r.until(a, "__T.G.phase === 'roll' && __T.G.cube.v === 2", 8), how + ': Nolf takes it, for 2 (%s)' % [fields(r, a)], a)
        time.sleep(1.5); r.screen(a, how + ', taken'); r.screen(b, how + ', taken')
        close(a, b)


def double_too_late(r):
    """The two answers cross: whoever reaches the shared game first counts."""
    a, b = both(r, phase='roll', turn='A', by='B')
    drop_die(a); r.until(b, "__T.G.phase === 'offered'", 8); time.sleep(2)
    a.background(); b.js('__T.takeDouble()'); time.sleep(1.5); a.foreground()
    a.js('__T.takeBack()'); time.sleep(2.5)
    r.check(fields(r, a) == ('roll', 'A', None, 2, 'B'), 'taken first: taking it back changes nothing (%s)' % [fields(r, a)], a)
    r.check(a.js('__T.G.cube.v') == 2 and b.js('__T.G.cube.v') == 2, 'both phones play for 2', a)
    r.screen(a, 'after being too late'); close(a, b)
    a, b = both(r, phase='roll', turn='A', by='B')
    drop_die(a); r.until(b, "__T.G.phase === 'offered'", 8); time.sleep(2)
    b.background(); drag_back(a); time.sleep(1.5); b.foreground(); b.js('__T.takeDouble()'); time.sleep(3)
    r.check(fields(r, a) == ('roll', 'A', None, 1, None), 'taken back first: Nolf’s Take changes nothing (%s)' % [fields(r, a)], b)
    r.check(b.js("__T.G.phase === 'remote' && __T.G.cube.v === 1"), 'Nolf’s board is back to waiting, cube at 1 (%s, “%s”)' % (b.js('__T.G.phase'), r.status(b)), b)
    r.screen(b, 'after a Take that came too late'); close(a, b)


def double_reload(r):
    """A phone reloaded while its double waits shows the die on the board, and can still take it back."""
    a = r.phone('A'); r.seed(a, gdoc(phase='offered', turn='A', offerBy='A', offerN='x1', by='A')); r.open(a)
    r.check(r.until(a, "__T.G.phase === 'wait' && __T.CUBE.at === 'wait'", 8), 'the die is on the board', a)
    time.sleep(2); r.screen(a, 'opened while the double waits')
    a.size(True); time.sleep(0.8); a.size(False); time.sleep(1.5); r.screen(a, 'turned upright and back')
    drag_back(a)
    r.check(r.until(a, "__T.G.phase === 'roll'", 5), 'and it can be taken back', a)
    close(a)


def double_ahead(r):
    """Quad puts his double in during Nolf's turn: it waits on his side, and goes in when Nolf passes."""
    for what in ('watching', 'board closed', 'app gone'):
        a, b = both(r, phase='move', turn='B', by='B', board=board(MID), dice={'by': 'B', 'n': 'n1', 't': None, 'list': [{'v': 5, 'used': False}, {'v': 1, 'used': False}]})
        drop_die(a)
        r.check(r.until(a, "__T.CUBE.at === 'queued'", 5), what + ': the die waits on Quad’s side (%s, “%s”)' % (a.js('__T.G.phase'), r.status(a)), a)
        time.sleep(1.5); r.screen(a, what + ', die waiting for the turn')
        r.check(fields(r, a)[0] == 'move' and b.js("__T.G.phase === 'move' && !__T.CUBE.at"), what + ': Nolf plays on, none the wiser')
        if what == 'board closed': a.js('BG.close()')
        if what == 'app gone': a.go('about:blank') if False else a.ws.call('Page.navigate', url='about:blank')
        b.js("var S=__T.state(), p=__T.plays(S, __T.ME, [5,1], 1)[0].path; p.forEach(function(m){__T.stepMove(m.from,m.to,m.d)}); __T.afterMyMove(); __T.handOver(null)")
        r.check(r.until(b, "__T.G.phase === 'offered'", 10), what + ': as Nolf passes, he is doubled (%s)' % [fields(r, b)], b)
        r.check(fields(r, b) == ('offered', 'A', 'A', 1, None), what + ': the shared game says so (%s)' % [fields(r, b)])
        if what == 'board closed': r.open(a)
        if what == 'app gone': a.go(APP + '?mock&t=%d' % (time.time() * 1000)); r.open(a)
        r.check(r.until(a, "__T.G && __T.G.phase === 'wait' && __T.CUBE.at === 'wait'", 25), what + ': Quad sees his double with Nolf (%s, “%s”)' % (a.js('__T.G && __T.G.phase'), r.status(a)), a)
        time.sleep(2.5); r.screen(a, what + ', double gone in'); r.screen(b, what + ', doubled')
        drag_back(a)
        r.check(r.until(a, "__T.G.phase === 'roll' && __T.canThrow()", 5), what + ': he can still take it back', a)
        time.sleep(2)
        r.check(fields(r, a) == ('roll', 'A', None, 1, None), what + ': and it does not go in again (%s)' % [fields(r, a)], a)
        r.screen(b, what + ', taken back')
        close(a, b)


def double_ahead_taken_back(r):
    """A die put in ahead and taken back before the turn does not go in."""
    a, b = both(r, phase='move', turn='B', by='B', board=board(MID), dice={'by': 'B', 'n': 'n1', 't': None, 'list': [{'v': 5, 'used': False}, {'v': 1, 'used': False}]})
    drop_die(a); r.until(a, "__T.CUBE.at === 'queued'", 5); time.sleep(1); drag_back(a)
    r.check(r.until(a, "!__T.CUBE.at && __T.canQueue()", 5), 'back on the rail', a)
    time.sleep(1.5); r.screen(a, 'taken back before the turn')
    b.js("var S=__T.state(), p=__T.plays(S, __T.ME, [5,1], 1)[0].path; p.forEach(function(m){__T.stepMove(m.from,m.to,m.d)}); __T.afterMyMove(); __T.handOver(null)")
    time.sleep(4)
    r.check(fields(r, a) == ('roll', 'A', None, 1, None) and a.js('__T.canThrow()'), 'Quad simply throws (%s)' % [fields(r, a)], a)
    close(a, b)


def double_after_own_throw(r):
    """Put in after your own throw: it waits for the turn after theirs; the dead-throw pass sends it too."""
    a, b = both(r, phase='move', turn='A', by='A', board=board(MID), dice={'by': 'A', 'n': 'n1', 't': None, 'list': [{'v': 6, 'used': False}, {'v': 5, 'used': False}]})
    drop_die(a)
    r.check(r.until(a, "__T.CUBE.at === 'queued' && __T.G.phase === 'move'", 5), 'it waits while Quad moves (%s)' % a.js('__T.G.phase'), a)
    time.sleep(1); r.screen(a, 'die waiting during his own move')
    a.js("var S=__T.state(), p=__T.plays(S, __T.ME, [6,5], 1)[0].path; p.forEach(function(m){__T.stepMove(m.from,m.to,m.d)}); __T.afterMyMove(); __T.handOver(null)")
    time.sleep(2.5)
    r.check(fields(r, a)[:2] == ('roll', 'B'), 'it stays through his own pass: Nolf to throw (%s)' % [fields(r, a)], a)
    b.js('__T.myThrow(null)')
    r.until(b, "__T.G.phase === 'move' && !__T.G.rolling || __T.G.phase === 'remote'", 12)
    b.js("if (__T.G.phase === 'move' && !__T.G.auto) { var S=__T.state(), v=__T.remaining().map(function(d){return d.v}), p=__T.plays(S, __T.ME, v, 1)[0].path; p.forEach(function(m){__T.stepMove(m.from,m.to,m.d)}); __T.afterMyMove(); __T.handOver(null) }")
    r.check(r.until(b, "__T.G.phase === 'offered'", 15), 'after Nolf’s turn it goes in (%s)' % [fields(r, b)], b)
    time.sleep(2); b.js('__T.dropDouble()')
    r.check(r.until(a, OVER, 10), 'Nolf passes: Quad wins a point (%s)' % [fields(r, a)], a)
    time.sleep(1); r.screen(a, 'end after a pass'); r.screen(b, 'end after a pass')
    close(a, b)


def double_own_phone(r):
    """A die still waiting when its owner opens the game on their turn (the other phone never sent it) goes in then."""
    a = r.phone('A'); r.seed(a, gdoc(phase='roll', turn='A', by='B'))
    a.js("localStorage.setItem('mock:games/%s_dblA', JSON.stringify({game: 1, v: 1, on: true, n: 'q1', t: 1}))" % GID)
    r.open(a)
    r.check(r.until(a, "__T.G.phase === 'wait' && __T.CUBE.at === 'wait'", 12), 'it goes in (%s, “%s”)' % (a.js('__T.G.phase'), r.status(a)), a)
    r.check(fields(r, a) == ('offered', 'A', 'A', 1, None), 'the shared game says so (%s)' % [fields(r, a)])
    time.sleep(2.5); r.screen(a, 'sent in on opening')
    close(a)


def double_computer(r):
    """Against the Computer: a die put in during its turn goes to it when yours comes."""
    a = r.phone('A')
    a.js("BG.open({id: 'bot', name: 'Computer', ini: 'bot', to: 5, level: 'beginner'})"); time.sleep(4)
    # the opening roll (again after a tie), until someone is playing
    for _ in range(40):
        if a.js("__T.G.phase === 'move' || __T.G.phase === 'ai'"): break
        a.js("if (__T.canThrow()) __T.myThrow(null)"); time.sleep(1)
    if a.js("__T.G.phase === 'move'"):
        r.until(a, "!__T.G.rolling && __T.remaining().length > 0", 5)
        a.js("var S=__T.state(), v=__T.remaining().map(function(d){return d.v}), p=__T.plays(S, __T.ME, v, 1)[0].path; p.forEach(function(m){__T.stepMove(m.from,m.to,m.d)}); __T.afterMyMove(); __T.handOver(null)")
    r.check(r.until(a, "__T.G.phase === 'ai' && __T.canQueue()", 12), 'the Computer is playing (%s)' % a.js('__T.G.phase'), a)
    drop_die(a)
    r.check(r.until(a, "__T.CUBE.at === 'queued' || __T.G.phase === 'wait'", 3), 'the die waits', a)
    ok = r.until(a, "__T.G.phase === 'wait' || __T.G.phase === 'offered' || __T.G.cube.v === 2 || __T.G.phase === 'over'", 40)
    r.check(ok, 'it goes in when the turn comes (%s, “%s”)' % (a.js('__T.G.phase'), r.status(a)), a)
    r.check(r.until(a, "__T.G.cube.v === 2 || __T.G.phase === 'over'", 30), 'and the Computer answers (%s)' % r.status(a), a)
    time.sleep(1.5); r.screen(a, 'after the Computer’s answer')
    close(a)


def double_accounts(r):
    """With accounts (the deployed page on a fake Firebase): the die put in ahead, sent in, taken back and taken, through
    the real adapter's one-step writes."""
    ck = {'m': 'bone', 't': 2, 'f': 'rosette', 'i': 'brass', 'a': 0.2, 's': 4242}
    start = gdoc(phase='move', turn='B', by='B', board=board(MID), dice={'by': 'B', 'n': 'n1', 't': None, 'list': [{'v': 5, 'used': False}, {'v': 1, 'used': False}]})
    seed = {'players/ua': {'name': 'Quad', 'ck': ck, 'elo': 1500, 't': 1}, 'players/ub': {'name': 'Nolf', 'ck': ck, 'elo': 1500, 't': 2},
            'games/ua_ub': {'j': json.dumps(start), 't': 1}}
    a = cloud_phone(r, 'ua')
    a.js("Object.keys(localStorage).forEach(function(k){ if (/^fb:|^bgEnd:|^bgSeen:|^newMatch/.test(k)) localStorage.removeItem(k); });" +
         ''.join("localStorage.setItem('fb:%s', %s);" % (k, json.dumps(json.dumps(v))) for k, v in seed.items()) + "location.reload()")
    time.sleep(1); r.until(a, "!!window.BG && document.querySelectorAll('.star').length >= 2", 10)
    b = cloud_phone(r, 'ub'); r.until(b, "document.querySelectorAll('.star').length >= 2", 10)
    op = "BG.open({id: '%s', gid: 'ua_ub', seat: '%s', seats: {A: {name: 'Quad', ini: 'ua'}, B: {name: 'Nolf', ini: 'ub'}}, name: '%s', ini: '%s', to: 5, pips: true, newMatch: false})"
    a.seat, b.seat = 'A', 'B'
    a.size(False); b.size(False); a.js(op % ('ub', 'A', 'Nolf', 'ub')); b.js(op % ('ua', 'B', 'Quad', 'ua')); time.sleep(4.5)
    game = lambda: json.loads(json.loads(a.js("localStorage.getItem('fb:games/ua_ub')"))['j'])
    state = lambda: (lambda d: (d['phase'], d['turn'], d.get('offerBy'), d['cube']['v'], d['cube']['owner']))(game())
    drop_die(a)
    r.check(r.until(a, "!!localStorage.getItem('fb:games/ua_ub_dblA')", 5), 'the waiting die is kept beside the game (games/ua_ub_dblA)', a)
    b.js("var S=__T.state(), p=__T.plays(S, __T.ME, [5,1], 1)[0].path; p.forEach(function(m){__T.stepMove(m.from,m.to,m.d)}); __T.afterMyMove(); __T.handOver(null)")
    r.check(r.until(b, "__T.G.phase === 'offered'", 10), 'as Nolf passes, he is doubled (%s)' % [state()], b)
    r.check(r.until(a, "__T.G.phase === 'wait'", 8), 'Quad sees it with Nolf (%s)' % a.js('__T.G.phase'), a)
    time.sleep(2); r.screen(a, 'double gone in'); r.screen(b, 'doubled')
    drag_back(a)
    r.check(r.until(a, "__T.G.phase === 'roll'", 5) and r.until(b, "__T.G.phase === 'remote'", 5), 'taken back (%s)' % [state()], a)
    time.sleep(2)
    r.check(state() == ('roll', 'A', None, 1, None), 'and it stays back (%s)' % [state()])
    drop_die(a); r.check(r.until(b, "__T.G.phase === 'offered'", 8), 'offered again', b)
    time.sleep(2); b.js('__T.takeDouble()')
    r.check(r.until(a, "__T.G.phase === 'roll' && __T.G.cube.v === 2", 8), 'Nolf takes it (%s)' % [state()], a)
    time.sleep(1.5); r.screen(a, 'taken'); r.screen(b, 'taken')
    for p in (a, b): p.ws.call('Page.close')


def rollout_pace(r):
    """A rolled-out race moves at the pace of watching their move again: about half a second between checkers, and a
    second between the dice and the first of them."""
    a, b = r.phone('A'), r.phone('B')
    r.seed(a, gdoc(phase='roll', turn='A', by='B', board=board(RACE), race={'A': None, 'B': True}, score={'A': 1, 'B': 1}))
    r.open(a); r.until(a, "__T.G.asking && !!document.querySelector('#note button[data-a=\"1\"]')", 8)
    a.js("var last=null,t0=performance.now();window.__trace=[];setInterval(function(){if(__T.G.phase!=='rollout')return;var s=%s;if(s!==last){last=s;__trace.push(performance.now()-t0)}},10);document.querySelector('#note button[data-a=\"1\"]').click()" % COUNTS)
    time.sleep(9)
    t = a.js('__trace'); gaps = [t[i + 1] - t[i] for i in range(len(t) - 1)]
    r.check(len(gaps) >= 4 and min(gaps) > 420, 'no two moves closer than half a second (%s)' % [round(g) for g in gaps[:10]], a)
    r.check(any(2200 < g < 2800 for g in gaps), 'the next side’s first move comes after the rest and its dice')
    a.tap(300, 200); time.sleep(1.5)
    r.check(a.js('__T.G.phase') == 'rollout', 'a tap leaves it running', a)
    close(a, b)


# ---------- watching their move again ----------
def their_turn_doc(double=False, **kw):
    """Quad to throw; Nolf's last turn is in the log. 6-5 with a hit on Quad's blot, or double 2s."""
    pre = board({24: 2, 13: 5, 8: 2, 7: 1, 6: 5, 1: -2, 12: -5, 17: -3, 19: -5})
    if double:
        post = board({24: 2, 13: 5, 8: 2, 7: 1, 6: 5, 1: -2, 12: -3, 14: -2, 17: -3, 19: -3, 21: -2})
        e = {'s': 'B', 'd': [2, 2], 'h': 0, 'z': False, 'm': '13.11.2 13.11.2 6.4.2 6.4.2', 'pre': pre}
    else:
        post = board({24: 2, 13: 5, 8: 2, 6: 5, 1: -1, 12: -6, 17: -3, 19: -5}); post['bar']['A'] = 1
        e = {'s': 'B', 'd': [6, 5], 'h': 1, 'z': False, 'm': '24.18.6 18.13.5', 'pre': pre}
    d = gdoc(phase='roll', turn='A', by='B', board=post, log=[e])
    d.update(kw)
    return d


COUNTS = "JSON.stringify(Object.keys(__T.stacks).sort().map(function(k){var s=__T.stacks[k];return k+':'+s.length+(s.length?__T.ck[s[0]].side[0]:'')}))"
SHOWN = "document.getElementById('rewind').classList.contains('on')"


def watch_again(p):
    """taps the words and notes when the checkers change places (ms from the tap)"""
    p.js("(function(){var last=%s,t0=performance.now();window.__trace=[];document.getElementById('rewind').click();"
         "window.__tr=setInterval(function(){var s=%s;if(s!==last){last=s;__trace.push([Math.round(performance.now()-t0),s,!!__T.RW])}},10)})()" % (COUNTS, COUNTS))


def rewind_move(r):
    """Quad watches Nolf's last turn again from the words on the rail: checkers go back, move one at a time, and the game is as it was."""
    for double, want in ((False, [1900, 2400]), (True, [1900, 2400, 2900, 3400])):
        tag = 'double 2s: ' if double else '6-5 with a hit: '
        a = r.phone('A'); r.seed(a, their_turn_doc(double)); r.open(a)
        r.check(r.until(a, "__T.G && __T.G.phase === 'roll'", 20), tag + 'the board is ready for Quad’s throw', a)
        time.sleep(1.2)
        r.check(a.js(SHOWN) and a.js("document.getElementById('rewindText').textContent") == 'See Nolf’s move again', tag + 'the words are on the rail', a)
        a.shot(os.path.join(SHOTS, 'rewind_words.png'))
        before, doc0, said = a.js("JSON.stringify(__T.stacks)"), r.doc(a), r.status(a)
        counts0 = a.js(COUNTS)
        watch_again(a); time.sleep(1.25)
        r.check(a.js("__T.G.phase === 'rewind' && !__T.canThrow() && !__T.canForfeit()") and a.js(COUNTS) != counts0, tag + 'the checkers are back where they stood; no throw meanwhile', a)
        r.screen(a, tag + 'rewound', settled=False)
        a.shot(os.path.join(SHOTS, 'rewind_back.png'))
        r.check(r.until(a, "!__T.RW", 8), tag + 'it ends by itself', a)
        tr = a.js('__trace'); a.js('clearInterval(__tr)')
        moves = [x[0] for x in tr[1:] if x[2]]
        r.check(len(moves) == len(want) and all(abs(m - w) < 160 for m, w in zip(moves, want)), tag + 'a move at %s ms (wanted about %s)' % (moves, want))
        r.check(len(tr) >= 2 and tr[-1 if not tr[-1][2] else -2][1] == counts0 or a.js(COUNTS) == counts0, tag + 'the last move leaves the board as Nolf left it')
        time.sleep(1)
        r.check(a.js("JSON.stringify(__T.stacks)") == before and a.js("__T.G.phase") == 'roll' and a.js("__T.canThrow()") and r.status(a) == said, tag + 'the same checkers in the same places, Quad to throw (%s)' % r.status(a), a)
        r.check(r.doc(a) == doc0, tag + 'nothing was written to the shared game')
        r.check(a.js(SHOWN), tag + 'the words are there to tap again')
        r.screen(a, tag + 'after')
        a.ws.call('Page.close')


def rewind_mid_turn(r):
    """Quad has moved one checker, watches Nolf's turn again, and goes on: his move, his dice and undo are as before. A tap skips."""
    a = r.phone('A'); d = their_turn_doc(phase='move', dice={'by': 'A', 'n': 'n2', 't': None, 'list': [{'v': 4, 'used': False}, {'v': 3, 'used': False}]}, by='A')
    r.seed(a, d); r.open(a)
    r.check(r.until(a, "__T.G && __T.G.phase === 'move'", 20), 'Quad has his dice', a); time.sleep(1)
    a.js("__T.stepMove(25, 21, 4); __T.afterMyMove()"); time.sleep(0.8)
    state = "JSON.stringify([__T.stacks, __T.D.map(function(d){return [d.v,d.used,d.side]}), __T.G.hist.length, __T.G.phase])"
    before, doc0 = a.js(state), r.doc(a)
    watch_again(a); time.sleep(2.1)
    a.shot(os.path.join(SHOTS, 'rewind_mid.png'))
    r.check(r.until(a, "!__T.RW", 8), 'mid-turn: it ends by itself', a); a.js('clearInterval(__tr)'); time.sleep(1.2)
    r.check(a.js(state) == before and r.doc(a) == doc0, 'mid-turn: his move and dice are as he left them, nothing written', a)
    r.screen(a, 'mid-turn, after')
    watch_again(a); time.sleep(0.5)
    a.tap(300, 200); time.sleep(1)
    r.check(a.js("!__T.RW") and a.js(state) == before, 'a tap on the board ends it at once, nothing moved', a)
    a.js('clearInterval(__tr)'); time.sleep(3)
    r.check(a.js(state) == before, 'and nothing moves later')
    watch_again(a); time.sleep(2.0); a.size(True); time.sleep(0.6); a.size(False); r.until(a, "!__T.RW", 8); time.sleep(1.2)
    r.check(a.js(state) == before, 'turning the phone half-way through: still the same game', a)
    r.screen(a, 'after turning the phone')
    a.js("__T.undoFrom(__T.G.hist[0].id, 0)"); time.sleep(0.8)
    r.check(a.js("__T.G.hist.length === 0 && __T.stacks['bar-me'].length === 1"), 'undo still takes the checker back to the bar', a)
    watch_again(a); time.sleep(0.6); a.js('BG.close()'); time.sleep(0.5); r.open(a); time.sleep(3)
    r.check(a.js("!__T.RW && __T.G.phase !== 'rewind' && __T.stacks['bar-me'].length === 1"), 'leaving the board half-way: back to the game as it is', a)
    r.screen(a, 'reopened')
    a.js("__T.stepMove(25, 21, 4); __T.afterMyMove(); __T.stepMove(21, 18, 3); __T.afterMyMove()"); time.sleep(0.5)
    watch_again(a); time.sleep(0.5)
    r.check(a.js("!__T.canPass()"), 'the dice cannot be passed while watching')
    r.until(a, "!__T.RW", 8); a.js('clearInterval(__tr)')
    a.js("__T.handOver(null)"); time.sleep(1.5)
    r.check(not a.js(SHOWN) and r.doc(a)['turn'] == 'B' and r.doc(a)['board']['bar']['A'] == 0, 'his turn passed as played; no words on Nolf’s turn', a)


def rewind_computer(r):
    """The same against the Computer."""
    a = r.phone('A')
    a.js("BG.open({id: 'ai', name: 'Computer', ini: 'PC', to: 3, pips: true, level: 'beginner'})")
    ok = False
    for i in range(60):
        time.sleep(0.7)
        st = a.js("__T.G ? [__T.G.phase, __T.G.turn === __T.ME, !!__T.G.theirs && __T.G.theirs.m.length] : null")
        if st and st[1] and st[0] in ('roll', 'move') and st[2]: ok = True; break
        if a.js("__T.canThrow()"): a.js("__T.myThrow(null)")
        elif a.js("__T.G && __T.G.phase === 'move' && __T.G.turn === __T.ME"):
            a.js("(function(){for(var n=0;n<4;n++){var p=__T.plays(__T.state(),__T.ME,__T.remaining().map(function(d){return d.v}),1);if(!p||!p[0].path.length)break;var m=p[0].path[0];__T.stepMove(m.from,m.to,m.d);__T.afterMyMove()}if(__T.canPass())__T.handOver(null)})()")
    r.check(ok, 'the Computer has had a turn and it is Quad’s', a)
    if not ok: return
    time.sleep(1)
    r.check(a.js(SHOWN), 'the words are on the rail', a)
    before = a.js("JSON.stringify(__T.stacks)"); c0 = a.js(COUNTS)
    watch_again(a); time.sleep(1.2)
    r.check(a.js(COUNTS) != c0, 'the checkers are back where they stood', a)
    r.check(r.until(a, "!__T.RW", 8), 'it ends by itself'); time.sleep(1.2)
    r.check(a.js("JSON.stringify(__T.stacks)") == before, 'the game is as it was', a)
    r.screen(a, 'after')


def pinch_variants(r):
    """Closing the board to give up, the ways real hands do it; and ordinary touches that must not close it."""
    def P(a, fx, i, fy=0.5):
        l, t, w, h = a.box
        return {'x': l + w * fx, 'y': t + h * fy, 'id': i}

    def send(a, kind, pts): a.ws.call('Input.dispatchTouchEvent', type=kind, touchPoints=pts); time.sleep(0.025)

    def go(label, gesture, wanted):
        a = r.phone('A'); r.seed(a, move_doc('A', (6, 5))); r.open(a)
        r.until(a, "__T.G && __T.G.phase === 'move'", 15); time.sleep(3)
        a.box = a.js("(function(){var r=document.getElementById('board').getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()")
        gesture(a); time.sleep(0.2); send(a, 'touchEnd', []); time.sleep(1.4)
        asked = a.js("!!document.querySelector('.case.fold .note.on')")
        r.check(asked == wanted, '%s: %s' % (label, 'asks “Give up the match?”' if wanted else 'asks nothing'), a)
        if wanted and asked:
            b = a.js("(function(){var r=document.querySelector('.case.fold button[data-g=\"0\"]').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()")
            time.sleep(0.4); a.tap(*b); time.sleep(1.2)
        r.screen(a, label + ', after')
        a.ws.call('Page.close')

    def two(f1, f2, y1=0.5, y2=0.5):
        def g(a):
            send(a, 'touchStart', [P(a, f1[0], 1, y1)]); send(a, 'touchStart', [P(a, f1[0], 1, y1), P(a, f2[0], 2, y2)])
            for i in range(1, 17):
                k = i / 16; send(a, 'touchMove', [P(a, f1[0] + (f1[1] - f1[0]) * k, 1, y1), P(a, f2[0] + (f2[1] - f2[0]) * k, 2, y2)])
        return g

    def late(a):
        send(a, 'touchStart', [P(a, .06, 1)])
        for i in range(1, 9): send(a, 'touchMove', [P(a, .06 + .3 * i / 8, 1)])
        send(a, 'touchStart', [P(a, .36, 1), P(a, .92, 2)])
        for i in range(1, 17): send(a, 'touchMove', [P(a, .36 + .09 * i / 16, 1), P(a, .92 - .34 * i / 16, 2)])

    def thumb(a):
        t = P(a, .02, 9, .95)
        send(a, 'touchStart', [t]); send(a, 'touchStart', [t, P(a, .1, 1)]); send(a, 'touchStart', [t, P(a, .1, 1), P(a, .9, 2)])
        for i in range(1, 17): send(a, 'touchMove', [t, P(a, .1 + .35 * i / 16, 1), P(a, .9 - .35 * i / 16, 2)])

    def rail(a):
        l, t, w, h = a.box
        x = a.js('innerWidth') - 40; y = t + h / 2
        send(a, 'touchStart', [P(a, .06, 1)]); send(a, 'touchStart', [P(a, .06, 1), {'x': x, 'y': y, 'id': 2}])
        for i in range(1, 17):
            k = i / 16; send(a, 'touchMove', [P(a, .06 + .4 * k, 1), {'x': x - (x - (l + w * .55)) * k, 'y': y, 'id': 2}])

    def drag_with_thumb(a):
        t = P(a, .03, 9, .95)
        send(a, 'touchStart', [t]); send(a, 'touchStart', [t, P(a, .9, 1)])
        for i in range(1, 17): send(a, 'touchMove', [t, P(a, .9 - .7 * i / 16, 1)])

    go('from the two ends', two((.08, .47), (.92, .53)), True)
    go('starting a third of the way in', two((.32, .47), (.68, .53)), True)
    go('second finger late', late, True)
    go('a thumb resting on the board', thumb, True)
    go('one finger on the rail', rail, True)
    go('let go half-way', two((.08, .25), (.92, .75)), False)
    go('two fingers moving apart', two((.3, .05), (.7, .95)), False)
    go('two fingers moving the same way', two((.2, .45), (.7, .95)), False)
    go('both fingers on one half', two((.55, .72), (.95, .78)), False)
    go('a drag with a thumb resting', drag_with_thumb, False)


# ---------- the feature review of 30 November 2026 ----------
def tap_checker(p, key):
    """A tap on the top checker of a stack (key: your own point number, as the board counts it)."""
    p.js("(function(k){var st=__T.stacks[k],c=__T.ck[st[st.length-1]],xy=__T.cvClient(c.x,c.y),cv=document.getElementById('board');"
         "['pointerdown','pointerup'].forEach(function(t){cv.dispatchEvent(new PointerEvent(t,{clientX:xy[0],clientY:xy[1],pointerId:7,isPrimary:true,bubbles:true,pointerType:'mouse'}));});})(%s)" % json.dumps(key))


def double_tap_checker(p, key):
    tap_checker(p, key); time.sleep(0.1); tap_checker(p, key)


def count(p, key): return p.js("__T.stacks[%s].length" % json.dumps(key))
def used(p): return p.js("__T.D.filter(function(d){return d.live}).map(function(d){return d.v+(d.used?'u':'')}).sort().join(' ')")


def undo_one_die(r):
    """One checker uses both dice; a double tap takes back only the last die, a second double tap the other."""
    a = r.phone('A'); r.seed(a, move_doc('A', (3, 2))); r.open(a); time.sleep(4)
    at = lambda: [count(a, k) for k in (13, 10, 8)]
    before = at()
    a.js('__T.stepMove(13,10,3); __T.stepMove(10,8,2); __T.afterMyMove()'); time.sleep(1.5)
    moved = at()
    r.check(moved == [before[0] - 1, 0, before[2] + 1] and used(a) == '2u 3u', 'one checker uses both dice (%s)' % moved, a)
    double_tap_checker(a, 8); time.sleep(1.5)
    r.check(at() == [before[0] - 1, 1, before[2]], 'first double tap: back to the stop in between (%s, was %s)' % (at(), before), a)
    r.check(used(a) == '2 3u', 'only the second die is free again (%s)' % used(a), a)
    double_tap_checker(a, 10); time.sleep(1.5)
    r.check(at() == before and used(a) == '2 3', 'second double tap: back where it started (%s, %s)' % (at(), used(a)), a)
    r.screen(a, 'after undoing both')
    close(a)


# Quad (A) on the bar, all six of Nolf's home points held; Nolf (B) to play one checker far from there
SHUT = {13: 5, 8: 3, 6: 5, 5: 1, 19: -2, 20: -2, 21: -2, 22: -2, 23: -2, 24: -2, 1: -3}


def shut_doc(**kw):
    b = board(SHUT); b['bar']['A'] = 1
    d = dict(phase='move', turn='B', by='B', board=b, dice={'by': 'B', 'n': 'n1', 't': None, 'list': [{'v': 3, 'used': False}, {'v': 1, 'used': False}]})
    d.update(kw); return gdoc(**d)


NOLF_PLAYS = '__T.stepMove(24,21,3); __T.stepMove(21,20,1); __T.afterMyMove(); __T.handOver(null)'
SAYS_SHUT = "/closed out/i.test(document.getElementById('note').textContent + ' ' + document.getElementById('status').textContent)"


def closed_out_skip(r):
    """Quad is closed out: after Nolf's turn there is no throw for Quad, the turn comes straight back to Nolf."""
    a, b = r.phone('A'), r.phone('B'); r.seed(a, shut_doc()); r.open(a); r.open(b); time.sleep(4)
    b.js(NOLF_PLAYS)
    ok = r.until(b, "__T.G.phase === 'roll' && __T.G.turn === __T.ME && __T.canThrow()", 10)
    r.check(ok, 'Nolf is to throw again (%s, “%s”)' % (b.js('__T.G.phase'), r.status(b)), b)
    d = r.doc(b); last = (d.get('log') or [{}])[-1]
    r.check(d['turn'] == 'B' and d['phase'] == 'roll' and not d.get('dice'), 'the shared game: Nolf to throw, nothing thrown for Quad (%s)' % [d['phase'], d['turn'], d.get('dice')])
    r.check(last.get('s') == 'A' and last.get('shut'), 'the log says Quad was closed out (%s)' % last)
    r.check(b.js(SAYS_SHUT), 'Nolf is told: “%s”' % r.status(b), b)
    r.check(not a.js('__T.canThrow()') and a.js('__T.G.turn === __T.TH'), 'Quad has no throw', a)
    r.screen(a, 'closed out'); r.screen(b, 'closed out, other side')
    a.js('BG.close()'); time.sleep(0.5); r.open(a); time.sleep(9)
    r.check(a.js('__T.G.phase') == 'remote', 'Quad reopens: still Nolf’s turn (%s)' % a.js('__T.G.phase'), a)
    close(a, b)
    a, b = r.phone('A'), r.phone('B'); r.seed(b, shut_doc()); r.open(b); time.sleep(4)
    b.js(NOLF_PLAYS); r.until(b, "__T.canThrow()", 10)
    r.open(a)
    r.check(r.until(a, SAYS_SHUT, 12), 'Quad, opening later, reads that he was closed out', a)
    r.until(a, "__T.G.phase === 'remote'", 20); time.sleep(1); r.screen(a, 'after the catch-up')
    close(a, b)


def closed_out_double(r):
    """A die Quad had already put in still goes to Nolf when Quad's closed-out turn comes; after Nolf takes it, the turn
    returns to Nolf."""
    a, b = r.phone('A'), r.phone('B'); r.seed(a, shut_doc()); r.open(a); r.open(b); time.sleep(4)
    drop_die(a); r.check(r.until(a, '__T.myQueued()', 5), 'Quad’s die waits', a)
    time.sleep(1); b.js(NOLF_PLAYS)
    ok = r.until(b, "__T.G.phase === 'offered'", 12)
    r.check(ok, 'Nolf gets Quad’s double (%s)' % b.js('__T.G.phase'), b)
    time.sleep(1); b.js('__T.takeDouble()')
    ok = r.until(b, "__T.G.turn === __T.ME && __T.G.phase === 'roll' && __T.canThrow()", 12)
    d = r.doc(b)
    r.check(ok and d['turn'] == 'B' and d['cube'] == {'v': 2, 'owner': 'B'}, 'taken: Quad can’t come in, so Nolf throws (%s)' % [d['phase'], d['turn'], d['cube']], b)
    time.sleep(1.5); r.screen(a, 'after the take'); r.screen(b, 'after the take')
    close(a, b)


def closed_out_computer(r):
    """Against the Computer: closed out, you get no throw and it plays on."""
    a = r.phone('A'); a.js("BG.open({id: 'bot', name: 'Computer', ini: 'bot', to: 3, pips: true})"); time.sleep(3)
    a.js("(function(){var g=__T.G; g.turn=__T.ME; g.phase='sync';"
         "__bg.setup({me:[[13,5],[8,3],[6,7]], them:[[19,2],[20,2],[21,2],[22,2],[23,2],[24,2],[1,3]]});"
         "var id=__T.stacks[6].pop(); __T.stacks['bar-me'].push(id); __T.ck[id].loc='bar-me';"
         "g.cube={v:1,owner:null}; g.phase='roll'; __T.takeBack();})()")
    r.check(r.until(a, SAYS_SHUT, 6), 'you are told you’re closed out (“%s”)' % r.status(a), a)
    r.check(r.until(a, "__T.G.turn === __T.TH", 8), 'the turn goes to the Computer (%s)' % a.js('__T.G.phase'), a)
    r.check(not a.js("__T.D.some(function(d){return d.live && d.side===__T.ME})"), 'no dice were thrown for you', a)
    close(a)


BOT = "BG.open({id: 'bot', bot: true, name: 'Computer', ini: 'bot', to: 5, pips: true, level: 'beginner'})"
KEPT = "JSON.parse(localStorage.getItem('bgBot:' + (window.MYID || 'local')) || 'null')"


def computer_kept(r):
    """A game against the Computer is never lost: reloaded with your dice out, reloaded while it plays, left for another
    game and opened again, it goes on where it was, with the same dice; a finished match goes to its card at home."""
    a = r.phone('A')
    a.js("Object.keys(localStorage).forEach(function(k){ if (/^bgBot/.test(k)) localStorage.removeItem(k); })")
    a.js(BOT); time.sleep(4)
    for _ in range(40):   # the opening roll (again after a tie), then play until your dice are out
        if a.js("__T.G.phase === 'move' && !__T.G.rolling && __T.remaining().length > 0"): break
        if a.js("__T.canThrow()"): a.js("__T.myThrow(null)")
        time.sleep(1)
    r.check(a.js("__T.G.phase === 'move'"), 'your dice are out (%s)' % a.js('__T.G.phase'), a)
    k = a.js(KEPT)
    r.check(bool(k) and k['at'] == 'move' and k['dice'], 'the game is kept: your throw (%s)' % (k and [k['at'], k['dice']]), a)
    dice, counts = a.js("__T.remaining().map(function(d){return d.v}).sort().join()"), a.js(COUNTS)
    # one checker moved, then the app is closed: the turn comes back as it began, with the same dice
    a.js("var p=__T.plays(__T.state(),__T.ME,__T.remaining().map(function(d){return d.v}),1)[0].path; if (p.length) { __T.stepMove(p[0].from,p[0].to,p[0].d); __T.afterMyMove(); }")
    a.go(APP + '?mock&t=%d' % (time.time() * 1000)); time.sleep(1.5)
    r.check(a.js("(document.querySelector('.star[aria-label^=Computer] .st')||{}).textContent === 'your move'"), 'home: the Computer’s orb says your move', a)
    a.js(BOT); time.sleep(3)
    r.check(a.js("__T.G.phase === 'move'") and a.js("__T.remaining().map(function(d){return d.v}).sort().join()") == dice,
            'reopened: your same dice (%s, %s)' % (a.js("__T.remaining().map(function(d){return d.v}).join()"), dice), a)
    r.check(a.js(COUNTS) == counts, 'the board as the turn began', a)
    r.screen(a, 'reopened with your dice out')
    # play it and hand over; close the app while the Computer plays
    a.js("(function(){for(var n=0;n<4;n++){var p=__T.plays(__T.state(),__T.ME,__T.remaining().map(function(d){return d.v}),1);if(!p||!p[0].path.length)break;var m=p[0].path[0];__T.stepMove(m.from,m.to,m.d);__T.afterMyMove()}if(__T.canPass())__T.handOver(null)})()")
    r.check(r.until(a, "__T.G.phase === 'ai'", 6), 'the Computer is playing', a)
    r.check(a.js(KEPT)['at'] == 'ai', 'kept: its turn')
    a.go(APP + '?mock&t=%d' % (time.time() * 1000)); time.sleep(1.5)
    r.check(a.js("(document.querySelector('.star[aria-label^=Computer] .st')||{}).textContent === 'their move'"), 'home: the Computer’s move', a)
    a.js(BOT)
    r.check(r.until(a, "__T.G.phase === 'roll' && __T.G.turn === __T.ME", 25), 'reopened: it plays its turn and yours comes (%s)' % a.js('__T.G.phase'), a)
    r.check(a.js(KEPT)['at'] == 'roll', 'kept: your throw')
    time.sleep(1.5); r.screen(a, 'its turn played after reopening')
    # another game on the board, then the Computer again: the same position
    counts = a.js(COUNTS)
    a.js("BG.open({id: 'ai', name: 'Luca', ini: 'LU', to: 3})"); time.sleep(2)
    a.js(BOT); time.sleep(3)
    r.check(a.js("__T.G.phase === 'roll'") and a.js(COUNTS) == counts, 'back from another game: as it was (%s)' % a.js('__T.G.phase'), a)
    # the last checker off wins the match: its end card, then it is kept on the Computer's card at home
    a.js("(function(){var k=%s; k.at='move'; k.dice=[2,1]; k.score={me:4,them:2}; k.to=5; k.pts=[0,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,-3,-3,-3,-2,-2,-1]; k.bar={me:0,them:0}; k.off={me:14,them:1};"
         "localStorage.setItem('bgBot:' + (window.MYID || 'local'), JSON.stringify(k));})()" % KEPT)
    a.go(APP + '?mock&t=%d' % (time.time() * 1000)); time.sleep(1); a.js(BOT); time.sleep(3)
    r.check(a.js("__T.G.phase === 'move' && __T.stacks['off-me'].length === 14"), 'a kept position near the end opens', a)
    a.js(WIN)
    r.check(r.until(a, ENDCARD, 6), 'the match ends on its card', a)
    k = a.js(KEPT); ms = a.js("JSON.parse(localStorage.getItem('bgBotM:' + (window.MYID || 'local')) || '[]')")
    r.check(k['at'] == 'over' and k['seen'] and len(ms) == 1 and ms[0]['won'] and ms[0]['score'] == [5, 2], 'kept: the end, seen, and the match (%s)' % ms, a)
    a.go(APP + '?mock&t=%d' % (time.time() * 1000)); time.sleep(1.5)
    r.check(a.js("BG.botGame() === null"), 'no game left on the table: the next is a new match', a)
    a.js(BOT); time.sleep(3)
    r.check(a.js("__T.G.score.me === 0 && __T.G.score.them === 0 && __T.G.phase === 'opening'"), 'opening the Computer starts a new match (%s)' % a.js('[__T.G.phase, __T.G.score]'), a)
    close(a)


def final_doc(**kw):
    last = board({1: 1, 19: -3, 20: -3, 21: -3, 22: -2, 23: -2, 24: -2}); last['off']['A'] = 14
    return gdoc(phase='move', turn='A', by='A', board=last,
                dice={'by': 'A', 'n': 'n9', 't': None, 'list': [{'v': 2, 'used': False}, {'v': 1, 'used': False}]},
                score={'A': 2, 'B': 1}, to=3, **kw)


WIN = '__T.stepMove(1,0,2); __T.afterMyMove(); __T.handOver(null)'
ENDCARD = "!document.getElementById('over').hidden && !!document.querySelector('#over .card3:not(.inv):not(.setup3) #again')"
INVITE = "!document.getElementById('over').hidden && !!document.querySelector('#over .card3.inv')"
SETUP = "!document.getElementById('over').hidden && !!document.querySelector('#over .card3.setup3')"


def click(p, sel): p.js("(document.querySelector(%s)||{click:function(){}}).click()" % json.dumps(sel))


def tap_pc(p, t):
    p.js("(function(){var c=document.querySelector('#over .pc[data-t=\"%d\"] canvas'); if(!c) return; ['pointerdown','pointerup'].forEach(function(e){c.dispatchEvent(new PointerEvent(e,{bubbles:true,pointerId:4,clientX:5}))});})()" % t)


def end_card_challenge(r):
    """A match ends with both boards open. Quad sets the next one up on the end card (points, pips, colour) and sends
    it. Nolf keeps the end card until he moves on, then gets the same invitation as always."""
    a, b = r.phone('A'), r.phone('B'); r.seed(a, final_doc()); r.open(a); r.open(b); time.sleep(4)
    a.js(WIN)
    r.check(r.until(a, ENDCARD, 15) and r.until(b, ENDCARD, 15), 'both see the end card', b)
    click(a, '#again')
    r.check(r.until(a, SETUP, 4), 'Quad: “one more” opens the set-up card', a)
    time.sleep(1.2); r.screen(a, 'set-up card'); a.shot(os.path.join(SHOTS, 'setup_card.png'))
    r.check(r.doc(a)['game'] == 1, 'nothing is started yet')
    click(a, '#over [data-len="7"]'); tap_pc(a, 1); click(a, '#pipSw'); click(a, '#send')
    ok = r.until(a, "(function(){var d=JSON.parse(localStorage.getItem('mock:games/%s'));return d.game===2&&d.phase==='opening'})()" % GID, 6)
    d = r.doc(a)
    r.check(ok and d.get('inv') == 'A' and d.get('to') == 7 and d.get('pips') is False and d.get('col') == {'A': 1, 'B': 0}, 'the challenge: to 7, no pips, Quad black (%s)' % [d.get('inv'), d.get('to'), d.get('pips'), d.get('col')], a)
    time.sleep(2)
    r.check(b.js(ENDCARD), 'Nolf’s end card is still in front of him', b)
    click(b, '#again')
    r.check(r.until(b, INVITE, 5), 'he moves on: the invitation', b)
    r.check(not b.js('__T.canThrow()'), 'nothing starts before he accepts', b)
    time.sleep(1.5); r.screen(b, 'invitation from the end card'); b.shot(os.path.join(SHOTS, 'setup_invite.png'))
    click(b, '#again')
    r.check(r.until(b, "document.getElementById('over').hidden && __T.canThrow()", 6), 'he accepts and can throw', b)
    close(a, b)
    a, b = r.phone('A'), r.phone('B'); r.seed(a, final_doc()); r.open(a); r.open(b); time.sleep(4)
    a.js(WIN); r.until(a, ENDCARD, 15); r.until(b, ENDCARD, 15)
    click(a, '#again'); click(b, '#again'); r.until(a, SETUP, 4); r.until(b, SETUP, 4)
    click(a, '#send'); time.sleep(1.5); click(b, '#send')
    r.check(r.until(b, INVITE, 6), 'Nolf’s later “send” doesn’t overwrite: he sees Quad’s invitation', b)
    r.check(r.doc(a).get('inv') == 'A' and r.doc(a)['game'] == 2, 'the shared game keeps Quad’s challenge (%s)' % [r.doc(a).get('inv'), r.doc(a)['game']])
    close(a, b)


def end_always_seen(r):
    """Nolf wasn't there when the match ended and Quad has already challenged him again: he sees the end first, then
    the invitation."""
    a, b = r.phone('A'), r.phone('B'); r.seed(a, final_doc()); r.open(a); time.sleep(4)
    a.js(WIN); r.until(a, ENDCARD, 15)
    click(a, '#again'); r.until(a, SETUP, 4); click(a, '#send'); time.sleep(2)
    r.open(b)
    ok = r.until(b, ENDCARD, 20)
    r.check(ok and not b.js(INVITE), 'Nolf first sees how the match ended (%s)' % b.js('__T.G.phase'), b)
    click(b, '#again')
    r.check(r.until(b, INVITE, 6), 'then the invitation', b)
    time.sleep(1); r.screen(b, 'invitation after the end')
    close(a, b)


def race_doc(**kw):
    d = dict(phase='roll', turn='A', by='B', board=board(RACE), race={'A': None, 'B': True}, score={'A': 1, 'B': 1})
    d.update(kw); return gdoc(**d)


def say_yes(r, a):
    r.until(a, "__T.G.asking && !!document.querySelector('#note button[data-a=\"1\"]')", 8)
    click(a, '#note button[data-a="1"]')


def off(p): return p.js("__T.stacks['off-me'].length + __T.stacks['off-them'].length")


def hold(p, secs, x=300, y=150):
    p.ws.call('Input.dispatchTouchEvent', type='touchStart', touchPoints=[{'x': x, 'y': y}])
    time.sleep(secs)
    p.ws.call('Input.dispatchTouchEvent', type='touchEnd', touchPoints=[])


TRACE = ("(function(){var last=null;window.__trace=[];clearInterval(window.__ti);window.__ti=setInterval(function(){if(__T.G.phase!=='rollout'){return}"
         "var s=JSON.stringify(__T.stacks);if(s!==last){last=s;__trace.push(performance.now())}},10);})()")


def gaps(p):
    t = p.js('__trace.slice()'); p.js('__trace.length=0'); return [t[i + 1] - t[i] for i in range(len(t) - 1)]


def rollout_hold(r):
    """A tap leaves the roll-out running; a held finger plays it at double speed."""
    a = r.phone('A'); r.seed(a, race_doc()); r.open(a); r.until(a, "!!__T.G", 5); a.js(TRACE); say_yes(r, a)
    time.sleep(2); a.tap(300, 150); time.sleep(1.5)
    r.check(a.js("__T.G.phase") == 'rollout', 'a tap doesn’t skip it (%s)' % a.js('__T.G.phase'), a)
    gaps(a); time.sleep(6); slow = gaps(a)
    hold(a, 6); fast = gaps(a)[1:]
    r.check(len(fast) >= 5 and bool(slow) and min(slow) > 420 and min(fast) < 0.65 * min(slow), 'held: about twice as fast (normal %s, held %s)' % ([round(x) for x in slow[:6]], [round(x) for x in fast[:8]]), a)
    time.sleep(0.5); gaps(a); time.sleep(5); again = gaps(a)[1:]
    r.check(bool(again) and min(again) > 420, 'let go: normal pace again (%s)' % [round(x) for x in again[:6]], a)
    close(a)


def replay_hold(r):
    """Missed turns: a tap still skips, a held finger plays them at double speed."""
    def start():
        a = r.phone('A'); r.seed(a, their_turn_doc(double=True)); r.open(a)
        r.until(a, "__T.G && __T.G.phase === 'replay'", 6)
        r.until(a, "document.elementFromPoint(300,150).id === 'board'", 6)   # the case opens over the board first
        return a
    a = start()
    r.check(a.js("__T.G.phase") == 'replay', 'the missed turn replays', a)
    t0 = time.time(); r.until(a, "__T.G.phase !== 'replay'", 20); normal = time.time() - t0
    close(a)
    a = start(); t0 = time.time()
    a.ws.call('Input.dispatchTouchEvent', type='touchStart', touchPoints=[{'x': 300, 'y': 150}])
    r.until(a, "__T.G.phase !== 'replay'", 20); fast = time.time() - t0
    a.ws.call('Input.dispatchTouchEvent', type='touchEnd', touchPoints=[])
    r.check(1.0 < fast < 0.7 * normal, 'held: %.1f s instead of %.1f s' % (fast, normal), a)
    time.sleep(1.5); r.screen(a, 'after the held replay')
    close(a)
    a = start(); a.tap(300, 150)
    r.check(r.until(a, "__T.G.phase !== 'replay'", 2), 'a quick tap still skips', a)
    close(a)


def rollout_unspoiled(r):
    """Nolf misses a roll-out and Quad has already started the next game: Nolf still sees the whole roll-out first.
    Leaving it half-way and coming back starts it again from the beginning."""
    a, b = r.phone('A'), r.phone('B'); r.seed(a, race_doc()); r.open(a); say_yes(r, a)
    time.sleep(1); hold(a, 40)
    r.check(r.until(a, ENDCARD, 60), 'Quad’s roll-out ends', a)
    click(a, '#again'); time.sleep(2)
    r.check(r.doc(a)['game'] == 2, 'Quad starts the next game')
    r.open(b)
    ok = r.until(b, "__T.G && __T.G.phase === 'rollout'", 6)
    time.sleep(0.5)
    r.check(ok and off(b) < 6 and b.js("document.getElementById('over').hidden"), 'Nolf watches the roll-out from the start (%s, %s off)' % (b.js('__T.G.phase'), off(b)), b)
    time.sleep(12); had = off(b)
    b.js('BG.close()'); time.sleep(1); r.open(b); time.sleep(1.5)
    r.check(b.js('__T.G.phase') == 'rollout' and off(b) < had, 'left half-way: it starts over (%s off, was %s)' % (off(b), had), b)
    hold(b, 40)
    r.check(r.until(b, ENDCARD, 60), 'then the end card', b)
    click(b, '#again')
    r.check(r.until(b, "['over','replay','rollout','sync'].indexOf(__T.G.phase) < 0 && document.getElementById('over').hidden", 8), 'and on to the new game (%s)' % b.js('__T.G.phase'), b)
    time.sleep(2); r.screen(b, 'the next game')
    close(a, b)


def rollout_double(r):
    """Quad puts the die in while watching the roll-out: it is offered when his turn comes, the roll-out waits, Nolf
    sees it up to there, takes, and it goes on for twice the points."""
    a, b = r.phone('A'), r.phone('B'); r.seed(a, race_doc()); r.open(a); say_yes(r, a)
    r.check(r.until(a, "__T.G.phase === 'rollout'", 5), 'rolling out', a)
    time.sleep(3)
    r.check(a.js("document.getElementById('cube').classList.contains('live')"), 'the die can be put in', a)
    drop_die(a)
    ok = r.until(a, "__T.G.phase === 'wait'", 15)
    r.check(ok, 'at his turn it goes over (%s, “%s”)' % (a.js('__T.G.phase'), r.status(a)), a)
    d = r.doc(a)
    r.check(d['phase'] == 'offered' and d.get('offerBy') == 'A' and d['turn'] == 'A', 'the shared game waits for Nolf (%s)' % [d['phase'], d.get('offerBy'), d['turn']])
    at = off(a); time.sleep(7)
    r.check(off(a) == at and r.doc(a)['phase'] == 'offered', 'nothing moves while it waits', a)
    r.screen(a, 'waiting in the roll-out')
    r.open(b)
    r.check(r.until(b, "__T.G && __T.G.phase === 'rollout'", 6), 'Nolf first watches the roll-out so far (%s)' % b.js('__T.G.phase'), b)
    r.check(not b.js("document.getElementById('cube').classList.contains('live')"), 'in a replay the die stays put', b)
    ok = r.until(b, "__T.G.phase === 'offered'", 60)
    r.check(ok and off(b) == at, 'then the double, at that position (%s off, %s)' % (off(b), at), b)
    time.sleep(1.5); r.screen(b, 'the offer in a roll-out'); b.js('__T.takeDouble()')
    ok = r.until(b, "__T.G.phase === 'rollout'", 6)
    r.check(ok, 'taken: the roll-out goes on (%s)' % b.js('__T.G.phase'), b)
    time.sleep(0.5); d = r.doc(b)
    r.check(d['cube'] == {'v': 2, 'owner': 'B'}, 'Nolf holds the die at 2 (%s)' % d['cube'])
    r.check(r.until(a, "__T.G.phase === 'rollout'", 8), 'Quad’s open board follows (%s)' % a.js('__T.G.phase'), a)
    r.check(r.until(b, ENDCARD, 90) and r.until(a, ENDCARD, 90), 'both reach the end card', a)
    d = r.doc(a); res = d.get('result') or {}
    r.check(d['phase'] == 'over' and res.get('pts', 0) >= 2 and d['score'][res.get('winner', 'A')] == 1 + res.get('pts', 0), 'for twice the points (%s, %s)' % (res, d.get('score')))
    time.sleep(1); r.screen(a, 'end'); r.screen(b, 'end')
    close(a, b)


def rollout_double_follow(r):
    """Nolf, watching Quad's roll-out live, puts the die in; Quad gives up: the game ends there."""
    a, b = r.phone('A'), r.phone('B'); r.seed(a, race_doc()); r.open(b); r.open(a); say_yes(r, a)
    r.check(r.until(b, "__T.G.phase === 'rollout'", 8), 'Nolf’s open board follows it', b)
    time.sleep(2); drop_die(b)
    ok = r.until(a, "__T.G.phase === 'offered'", 20)
    r.check(ok, 'at Nolf’s turn Quad gets the double (%s / %s)' % (a.js('__T.G.phase'), b.js('__T.G.phase')), a)
    time.sleep(1); a.js('__T.dropDouble()')
    r.check(r.until(a, ENDCARD, 15) and r.until(b, ENDCARD, 40), 'both get the end card', b)
    d = r.doc(a); res = d.get('result') or {}
    r.check(res.get('winner') == 'B' and res.get('pts') == 1 and res.get('dropped'), 'Nolf wins one point (%s)' % res)
    time.sleep(1); r.screen(a, 'dropped'); r.screen(b, 'dropped')
    close(a, b)


def rollout_left(r):
    """The player running a roll-out locks the phone: whoever opens the game gets the whole of it, nobody is stuck."""
    a, b = r.phone('A'), r.phone('B'); r.seed(a, race_doc()); r.open(a); say_yes(r, a); time.sleep(4)
    a.background(); time.sleep(20)
    r.open(b)
    ok = r.until(b, "__T.G && __T.G.phase === 'rollout'", 8); time.sleep(0.3)
    r.check(ok and off(b) < 8, 'Nolf sees it from the start (%s, %s off)' % (b.js('__T.G.phase'), off(b)), b)
    r.check(not b.js("document.getElementById('cube').classList.contains('live')"), 'as a replay: no doubling', b)
    hold(b, 40)
    r.check(r.until(b, ENDCARD, 60), 'to the end card (%s)' % b.js('__T.G.phase'), b)
    r.check(r.doc(b)['phase'] == 'over', 'the game is finished for both')
    a.foreground()
    r.check(r.until(a, ENDCARD, 90), 'Quad, back, reaches the end too (%s)' % a.js('__T.G.phase'), a)
    close(a, b)


def rewind_offered(r):
    """Nolf doubles Quad: once the die has landed, Nolf's last turn can be watched again (it plays, then the board
    glides on to Quad's own move); the double still waits, a touch on the die ends the watching, and it can be taken."""
    pre = board({24: 2, 13: 5, 8: 2, 7: 1, 6: 5, 1: -2, 12: -5, 17: -3, 19: -5})
    mid = board({24: 2, 13: 5, 8: 2, 7: 1, 6: 5, 1: -2, 12: -3, 14: -2, 17: -3, 19: -3, 21: -2})
    now = board({24: 2, 13: 5, 8: 1, 7: 1, 6: 4, 5: 2, 1: -2, 12: -3, 14: -2, 17: -3, 19: -3, 21: -2})
    eB = {'s': 'B', 'd': [2, 2], 'h': 0, 'z': False, 'm': '13.11.2 13.11.2 6.4.2 6.4.2', 'pre': pre}
    eA = {'s': 'A', 'd': [3, 1], 'h': 0, 'z': False, 'm': '8.5.3 6.5.1', 'pre': mid}
    a = r.phone('A')
    r.seed(a, gdoc(phase='offered', turn='B', offerBy='B', offerN='o1', by='B', board=now, log=[eB, eA]))
    r.open(a)
    r.check(r.until(a, "__T.G && __T.G.phase === 'offered'", 8), 'the double is there', a)
    r.check(not a.js(SHOWN), 'no words while the die is still coming', a)
    r.check(r.until(a, "__T.G.offerReady === true", 8), 'it lands', a)
    r.check(r.until(a, SHOWN, 3), 'the words are on the rail (%s)' % a.js("document.getElementById('rewindText').textContent"), a)
    a.shot(os.path.join(SHOTS, 'rewind_offered_words.png'))
    before, doc0, said, counts0 = a.js("JSON.stringify(__T.stacks)"), r.doc(a), r.status(a), a.js(COUNTS)
    watch_again(a); time.sleep(1.25)
    r.check(a.js("__T.G.phase === 'rewind'") and a.js(COUNTS) != counts0 and not a.js("document.getElementById('cubeFloat').hidden"),
            'the checkers go back to before Nolf’s turn; the die stays on the bar', a)
    a.shot(os.path.join(SHOTS, 'rewind_offered_back.png'))
    r.check(r.until(a, "!__T.RW", 10), 'it ends by itself', a)
    tr = a.js('__trace'); a.js('clearInterval(__tr)')
    r.check(len([x for x in tr[1:] if x[2]]) == 4, 'Nolf’s four moves, one at a time (%s)' % [x[0] for x in tr])
    time.sleep(1)
    r.check(a.js("JSON.stringify(__T.stacks)") == before and a.js("__T.G.phase") == 'offered' and a.js("__T.G.offerReady") and r.status(a) == said,
            'back as it stands, the double waiting (%s)' % r.status(a), a)
    r.check(r.doc(a) == doc0, 'nothing was written to the shared game')
    r.check(a.js(SHOWN), 'the words are there to tap again')
    r.screen(a, 'after watching')
    watch_again(a); time.sleep(0.7)
    c = centre(a, '#cubeFloat'); a.tap(*c); time.sleep(0.6); a.js('clearInterval(__tr)')
    r.check(a.js("!__T.RW && __T.G.phase === 'offered'") and a.js("JSON.stringify(__T.stacks)") == before, 'a touch on the die ends it at once', a)
    time.sleep(0.8)
    carry(a, pw(a) * 3.0, 0.5)
    r.check(r.until(a, "__T.G.cube.v === 2 && __T.G.cube.owner === __T.ME", 6), 'and the double can still be taken', a)
    close(a)


# ---------- their double: carried right to take, left to pass ----------
def carry(p, dx, hold_s=0.0, steps=12, lift=True, dy=0):
    """touch the die on the bar, carry it dx pixels sideways, wait hold_s there, let go (lift=False: keep holding)"""
    a = centre(p, '#cubeFloat')
    p.ws.call('Input.dispatchTouchEvent', type='touchStart', touchPoints=[{'x': a[0], 'y': a[1]}])
    for i in range(1, steps + 1):
        p.ws.call('Input.dispatchTouchEvent', type='touchMove', touchPoints=[{'x': a[0] + dx * i / steps, 'y': a[1] + dy * i / steps}])
        time.sleep(0.02)
    time.sleep(hold_s)
    if lift: p.ws.call('Input.dispatchTouchEvent', type='touchEnd', touchPoints=[])


def pw(p): return p.js("(function(){var r=document.getElementById('board').getBoundingClientRect();return __T.L.pw*r.width/__T.W;})()")


def offer_carry(r):
    """Nolf doubles Quad: nothing answers it while it arrives; a tap, a short carry or a flick don't; carrying it right
    and holding takes it, carrying it left and holding passes."""
    for how in ('take', 'pass'):
        a = r.phone('A')
        r.seed(a, gdoc(phase='offered', turn='B', offerBy='B', offerN='o1', by='B'))
        r.open(a)
        r.check(r.until(a, "__T.G && __T.G.phase === 'offered'", 8), how + ': the double is there', a)
        # a stray touch on the bar while the die is still coming: nothing
        bar = a.js("(function(){var r=document.getElementById('board').getBoundingClientRect();return [r.left+r.width*(__T.L.barX+__T.L.bw/2)/__T.W, r.top+r.height/2];})()")
        a.tap(*bar); drag(a, bar, [bar[0] + 200, bar[1]])
        time.sleep(0.4)
        r.check(a.js("__T.G.phase") == 'offered' and not a.js("__T.G.offerReady"), how + ': not answerable while it arrives', a)
        r.check(r.until(a, "__T.G.offerReady === true", 8), how + ': it lands and can be picked up', a)
        # where it lies: on the bar
        c = centre(a, '#cubeFloat')
        r.check(abs(c[0] - bar[0]) < 6 and abs(c[1] - bar[1]) < 6, how + ': the die lies on the bar (%s vs %s)' % (c, bar), a)
        P = pw(a); side = 1 if how == 'take' else -1
        a.tap(*c); time.sleep(0.5)
        r.check(a.js("__T.G.phase") == 'offered', how + ': a tap on the die answers nothing', a)
        carry(a, side * P * 1.2, 0.5); time.sleep(0.6)
        r.check(a.js("__T.G.phase") == 'offered', how + ': a short carry answers nothing', a)
        c2 = centre(a, '#cubeFloat')
        r.check(abs(c2[0] - bar[0]) < 6, how + ': and the die is back on the bar (%s)' % (c2,), a)
        carry(a, side * P * 3.2, 0.0, steps=3); time.sleep(0.6)
        r.check(a.js("__T.G.phase") == 'offered', how + ': a flick answers nothing', a)
        carry(a, side * P * 3.0, 0.5, lift=False)
        r.check(a.js("document.getElementById('%s').classList.contains('armed')" % ('pickR' if side > 0 else 'pickL')), how + ': the word lights up', a)
        r.screen(a, 'holding the die toward ' + how)
        a.ws.call('Input.dispatchTouchEvent', type='touchEnd', touchPoints=[])
        if how == 'take':
            r.check(r.until(a, "__T.G.cube.v === 2 && __T.G.cube.owner === __T.ME", 6), 'take: taken, the die is Quad’s at 2', a)
            d = r.doc(a); r.check(d['cube'] == {'v': 2, 'owner': 'A'} and d['phase'] == 'roll' and d['turn'] == 'B', 'take: the shared game says so (%s)' % [d['phase'], d['cube']])
        else:
            r.check(r.until(a, "__T.G.phase === 'over'", 6), 'pass: the game is over', a)
            d = r.doc(a); r.check(d['phase'] == 'over' and d['result']['dropped'] and d['score']['B'] == 1, 'pass: Nolf wins one point (%s)' % [d['phase'], d['score']])
        time.sleep(1.2)
        r.check(a.js("document.getElementById('pickL').hidden && document.getElementById('pickR').hidden"), how + ': the words are gone', a)
        close(a)


# ---------- sounds ----------
# heard: the board's sounds only (each starts at its cut in sounds.wav; the home music starts at its beginning)
HEAR = """window.__heard = []; (function () { var P = AudioBufferSourceNode.prototype, st = P.start; P.start = function (w, o, l) {
  if (o != null && !this.__music) window.__heard.push([performance.now() + (w ? (w - this.context.currentTime) * 1000 : 0), o, l || 0, window.__probe ? window.__probe() : null]); return st.apply(this, arguments); }; })(); 0"""
SOUNDS = json.loads((pathlib.Path(__file__).resolve().parent.parent / 'sounds' / 'sounds.json').read_text())


def which(h):
    """the group and the cut a heard sound came from"""
    return [(g, c) for g in SOUNDS for c in SOUNDS[g] if c[0] - 0.002 <= h[1] < c[0] + c[1]][0]


def heard(p, *groups): return [which(h)[0] for h in p.js('__heard') if not groups or which(h)[0] in groups]


def board_sounds(r):
    """Every other recorded sound, and when it is heard against what the screen shows at that moment: checkers on the
    wood, on the bar and off, dice gathered up and slid across, one die thrown alone, the doubling die, the board shut."""
    first = lambda p, g: [h for h in p.js('__heard') if which(h)[0] == g][0]
    gap = """(function(id){var c=__T.ck[id],st=__T.stacks[c.loc],q=__T.posOf(c.loc,st.indexOf(id),st.length);return Math.hypot(c.x-q[0],c.y-q[1])/__T.L.r;})"""
    # a checker tapped to a point where Nolf has one alone: it lands, his goes to the bar
    a, b = r.phone('A'), r.phone('B')
    r.seed(a, move_doc('A', (5, 1))); r.open(a); r.open(b)
    for p in (a, b): p.js(HEAR); p.tap(5, 5)
    r.until(a, "__T.G.phase === 'move'", 10); time.sleep(4); a.js('__heard = []'); b.js('__heard = []')
    ids = a.js("[__T.stacks[8].slice(-1)[0], __T.stacks[3][0]]")
    a.js('window.__probe = function () { return [%s(%d), %s(%d)]; }; 0' % (gap, ids[0], gap, ids[1]))
    a.js("__T.stepMove(8, 3, 5); __T.afterMyMove()"); time.sleep(1.2)
    r.check(sorted(heard(a)) == ['bar', 'wood'], 'a hit: one checker on the wood, one on the bar (%s)' % heard(a), a)
    d = [first(a, 'wood')[3][0], first(a, 'bar')[3][1]]
    r.check(max(d) < 0.55, 'each heard as it covers its place (%.2f and %.2f of a checker away)' % tuple(d), a)
    r.until(b, '__heard.length >= 2', 4); time.sleep(0.5)
    r.check(sorted(heard(b)) == ['bar', 'wood'], 'Nolf hears the same (%s)' % heard(b), b)
    # picked up and put back: heard once; held: silent
    a.js('window.__probe = null; __heard = []')
    xy = a.js("(function(){var c=__T.ck[__T.stacks[6].slice(-1)[0]];return __T.cvClient(c.x,c.y);})()")
    a.ws.call('Input.dispatchTouchEvent', type='touchStart', touchPoints=[{'x': xy[0], 'y': xy[1]}])
    for i in range(1, 9): a.ws.call('Input.dispatchTouchEvent', type='touchMove', touchPoints=[{'x': xy[0] - 3 * i, 'y': xy[1] - 8 * i}]); time.sleep(0.03)
    r.check(heard(a) == [], 'a checker in the hand is silent (%s)' % heard(a), a)
    a.ws.call('Input.dispatchTouchEvent', type='touchEnd', touchPoints=[]); time.sleep(0.9)
    r.check(heard(a) == ['wood'], 'put back on its point: heard once (%s)' % heard(a), a)
    # the dice gathered up and carried over, slid to the other side
    a.js("var S=__T.state(), p=__T.plays(S, __T.ME, [1], 1)[0].path; p.forEach(function(m){__T.stepMove(m.from,m.to,m.d)}); __T.afterMyMove(); 0"); time.sleep(1.5)
    a.js('__heard = []'); b.js('__heard = []')
    f = a.js("(function(){var d=__T.D.filter(function(d){return d.live})[0];return __T.cvClient(d.x,d.y);})()")
    w = a.js("document.getElementById('board').getBoundingClientRect().width")
    drag(a, f, [f[0] - w * 0.35, f[1]], 8); time.sleep(1.2)
    r.check(a.js("__T.G.turn === __T.TH") and [g for g in heard(a) if g != 'knock'] == ['pick'], 'the dice are gathered up, then go over without a hush (%s)' % heard(a), a)
    r.check(r.until(b, "__T.G.phase === 'roll'", 5), 'Nolf’s turn'); time.sleep(1.2)
    r.check(heard(b) == [], 'they reach Nolf in silence (%s)' % heard(b), b)
    r.screen(a, 'after handing over'); r.screen(b, 'with the dice')
    close(a, b)
    # bearing off
    a = r.phone('A'); home = board({6: 2, 5: 3, 4: 3, 3: 3, 2: 2, 1: 2, 24: -2, 23: -3, 22: -3, 21: -3, 20: -2, 19: -2})
    r.seed(a, gdoc(phase='move', turn='A', by='A', board=home, dice={'by': 'A', 'n': 'n1', 't': None, 'list': [{'v': 6, 'used': False}, {'v': 1, 'used': False}]}))
    r.open(a); a.js(HEAR); a.tap(5, 5); time.sleep(4); a.js('__heard = []')
    a.js("__T.stepMove(6, 0, 6); __T.afterMyMove()"); time.sleep(1.2)
    r.check(heard(a) == ['off'], 'borne off: the tray (%s)' % heard(a), a)
    # the board folded shut by two hands: the halves meet when the sound says so
    bx = a.js("(function(){var r=document.getElementById('board').getBoundingClientRect();return [r.left,r.top,r.width,r.height]})()")
    P = lambda u, i: {'x': bx[0] + bx[2] * u, 'y': bx[1] + bx[3] * 0.5, 'id': i}
    a.js('__heard = []')
    a.ws.call('Input.dispatchTouchEvent', type='touchStart', touchPoints=[P(.08, 1)]); a.ws.call('Input.dispatchTouchEvent', type='touchStart', touchPoints=[P(.08, 1), P(.92, 2)])
    for i in range(1, 17): a.ws.call('Input.dispatchTouchEvent', type='touchMove', touchPoints=[P(.08 + .39 * i / 16, 1), P(.92 - .39 * i / 16, 2)]); time.sleep(0.02)
    # when the closing ends by the game's own clock: headless Chrome freezes now and then while it draws the fold
    a.js("window.__shut = 0; (function w() { var F = __T.FOLD; if (F && !F.live && F.tw) __shut = F.tw.t0 + F.tw.dur; else requestAnimationFrame(w); })(); 0")
    a.ws.call('Input.dispatchTouchEvent', type='touchEnd', touchPoints=[]); time.sleep(1.3)
    r.check(heard(a) == ['close'], 'folding the board shut: heard (%s)' % heard(a), a)
    h = first(a, 'close'); c = which(h)[1]; off = h[0] + (c[0] + c[2] - h[1]) * 1000 - a.js('__shut')
    r.check(abs(off) < 70, "the halves meet together with their sound (%d ms apart; %s, shut %s)" % (off, h, a.js("__shut")), a)
    close(a)
    # the opening die, thrown alone; then a new game: the old board is folded away
    a = r.phone('A'); a.js("BG.open({id:'bot',bot:true,name:'Computer',ini:'co',to:5,pips:true,col:0,level:'beginner'})")
    a.js(HEAR); a.tap(5, 5); time.sleep(4.5)
    r.check(a.js("__T.G.phase === 'opening'"), 'the opening (%s)' % a.js('__T.G.phase'), a)
    n = len(heard(a, 'wood')); r.check(n >= 8 and set(heard(a)) == {'wood'}, 'the checkers are put out one by one (%d heard)' % n, a)
    a.js('__heard = []; __T.myThrow(null)'); time.sleep(0.5)
    r.check(heard(a, 'one', 'throw') == ['one'], 'one die: a single die is heard (%s)' % heard(a), a)
    time.sleep(2)
    a.js("""__heard = []; window.__shut = 0; __bg.setup(); (function w() { var l = document.querySelector('.case .leaf'); var m = l && /rotateY\\(([-0-9.]+)/.exec(l.style.transform);
      if (m && +m[1] < -178 && !__shut) __shut = performance.now(); if (!__shut) requestAnimationFrame(w); })(); 0""".replace('\\\\', '\\'))
    time.sleep(1.5); h = first(a, 'close'); c = which(h)[1]; off = h[0] + (c[0] + c[2] - h[1]) * 1000 - a.js('__shut')
    r.check(abs(off) < 70, 'a new game: the board shuts together with its sound (%d ms apart)' % off, a)
    close(a)
    # their double comes down on the bar; picked up and let go, it goes back there
    size = "(function(){return +(/matrix\\(([0-9.]+)/.exec(getComputedStyle(document.getElementById('cfIn')).transform)||[0,9])[1];})"
    a = r.phone('A'); r.seed(a, gdoc(phase='roll', turn='B')); r.open(a); a.js(HEAR); a.tap(5, 5); time.sleep(3); a.js('__heard = []')
    r.seed(a, gdoc(phase='offered', turn='B', offerBy='B', offerN='o1', by='B')); close(a)
    a = r.phone('A'); r.seed(a, gdoc(phase='offered', turn='B', offerBy='B', offerN='o1', by='B')); a.js(HEAR); a.js('window.__probe = %s; 0' % size); a.tap(5, 5); time.sleep(0.5); r.open(a)
    r.check(r.until(a, '__T.G && __T.G.offerReady === true', 10), 'their double lands', a)
    h = [x for x in a.js('__heard') if which(x)[0] == 'double']
    r.check(len(h) == 1 and abs(h[0][3] - 1.4) < 0.12, 'heard once, as it touches the wood (size %s, resting 1.4)' % [x[3] for x in h], a)
    a.js('__heard = []'); carry(a, pw(a) * 1.0, 0.3); time.sleep(0.6)
    r.check(heard(a) == ['double'], 'let go early: back on the bar (%s)' % heard(a), a)
    close(a)
    # your own double, dropped on the board
    a = r.phone('A'); r.seed(a, gdoc(phase='roll', turn='A')); r.open(a); a.js(HEAR); a.tap(5, 5); time.sleep(4); a.js('__heard = []')
    drop_die(a); time.sleep(1.5)
    r.check(heard(a) == ['double'] and a.js("__T.G.phase === 'wait'"), 'your die dropped on the board: heard once (%s)' % heard(a), a)
    errs = a.js('window.__errors'); r.check(not errs, 'no script errors (%s)' % errs)
    close(a)


def dice_sounds(r):
    """The recorded dice: one throw sound per throw, on both phones; a straight flick doesn't rattle, dice shaken in the
    hand do; nothing is heard on a phone nobody has touched yet, nor late; a page without the sounds still plays."""
    a, b = r.phone('A'), r.phone('B')
    r.seed(a, gdoc(phase='roll', turn='A'))
    r.open(a); r.open(b)
    for p in (a, b): p.js(HEAR); r.until(p, "__T.G && (__T.G.phase === 'roll' || __T.G.phase === 'remote' || __T.G.phase === 'wait')", 8)
    a.tap(5, 5); time.sleep(1.5)   # the first touch wakes the sound (Nolf's phone is not touched)
    r.check(heard(a, 'throw', 'one', 'knock', 'shake') == [], 'a touch alone makes no dice sound (%s)' % heard(a))   # (the checkers being put out are heard)
    box = a.js("(function(){var r=document.getElementById('board').getBoundingClientRect();return [r.left,r.top,r.width,r.height];})()")
    at = lambda u, w: {'x': box[0] + box[2] * u, 'y': box[1] + box[3] * w}
    def finger(pts):
        a.ws.call('Input.dispatchTouchEvent', type='touchStart', touchPoints=[at(*pts[0])])
        for q in pts[1:]: a.ws.call('Input.dispatchTouchEvent', type='touchMove', touchPoints=[at(*q)]); time.sleep(0.03)
        a.ws.call('Input.dispatchTouchEvent', type='touchEnd', touchPoints=[])
    shake = [(0.8 + (0.05 if (i // 3) % 2 else -0.05) * ((i % 3) / 2), 0.5) for i in range(24)]
    finger(shake + [(0.8 - 0.05 * i, 0.5) for i in range(5)])
    r.check(r.until(a, "__T.G.phase !== 'roll' && __T.G.phase !== 'rolling'", 6), 'shaken and thrown', a)
    h = heard(a)
    r.check(h.count('shake') >= 3 and h.count('throw') == 1 and 'shake' not in h[h.index('throw'):], 'the dice rattle in the hand, then one throw (%s)' % h, a)
    r.check(r.until(b, "__T.SFX.n.throw === 1", 6), 'Nolf’s phone asks for the throw too')
    r.check(heard(b) == [], 'but makes no sound: nobody has touched it')
    b.tap(5, 5); time.sleep(1.2)
    r.check(heard(b, 'throw', 'one', 'knock') == [], 'and touching it later doesn’t play the old throw (%s)' % heard(b))
    close(a, b)
    a, b = r.phone('A'), r.phone('B')
    r.seed(a, gdoc(phase='roll', turn='A')); r.open(a); r.open(b)
    for p in (a, b): p.js(HEAR); p.tap(5, 5)
    time.sleep(2)
    finger([(0.85 - 0.04 * i, 0.5 + 0.01 * i) for i in range(7)])
    r.until(a, "__T.G.phase !== 'roll' && __T.G.phase !== 'rolling'", 6); time.sleep(0.5)
    r.check(heard(a).count('throw') == 1 and 'shake' not in heard(a), 'a straight flick: the throw, no rattle (%s)' % heard(a), a)
    r.until(b, '__T.SFX.n.throw === 1', 5); time.sleep(0.3)   # his phone gets the throw a moment later
    r.check(heard(b).count('throw') == 1, 'Nolf hears it as well (%s)' % heard(b), b)
    r.screen(a, 'after the throw')
    close(a, b)
    a = r.phone('A')
    r.seed(a, gdoc(phase='roll', turn='A', game=11, t0=11)); r.open(a)
    a.js("window.fetch = function () { return Promise.reject(new Error('offline')); }")
    a.tap(5, 5); time.sleep(0.4); a.js('__T.myThrow(null)')
    r.check(r.until(a, "__T.G.phase === 'move'", 6) or a.js("__T.G.phase !== 'rolling'"), 'no sounds to be had: the throw goes on', a)
    r.check(not a.js('window.__errors.length'), 'and no errors (%s)' % a.js('window.__errors'))
    close(a)


def home_music(r):
    """Nolf's guitar: home as the app opens (rising from nothing), one of two softer pieces over a board, and the switch is remembered."""
    tap = lambda p, x, y: [p.ws.call('Input.dispatchTouchEvent', type=t, touchPoints=q) for t, q in (('touchStart', [{'x': x, 'y': y}]), ('touchEnd', []))]
    a = r.phone('A', True); a.js("localStorage.removeItem('bgMusic')"); a.go(APP + '?mock&t=%d' % (time.time() * 1000))
    # this Chrome lets pages sound without a touch (as some phones do): there it starts as the app opens, from nothing
    a.js("window.__rise = {}; (function w() { var l = MUSIC.level, t = performance.now(); if (l > 0.01 && !__rise.a) __rise.a = [t, l];"
         " if (l > 0.48) { __rise.b = t; return; } setTimeout(w, 20); })(); 0")
    r.check(r.until(a, "__rise.b", 10) and a.js('MUSIC.state') == 'running', 'the app opens: it starts with no touch', a)
    rise = a.js('[__rise.a[1], (__rise.b - __rise.a[0]) / 1000]')
    r.check(rise[0] < 0.1 and 1.1 < rise[1] < 2.0, 'rising from nothing (%.2f) to all there in %.1f s' % tuple(rise), a)
    xy = a.js("(function(){var q=document.getElementById('mus').getBoundingClientRect();return [q.left+q.width/2,q.top+q.height/2]})()")
    r.check(a.js("!!document.elementFromPoint(%f,%f).closest('#mus')" % tuple(xy)), 'the note is free to be tapped', a)
    a.size(False); r.seed(a, gdoc(phase='roll', turn='A', by='B'))
    for n, rnd in (('game2', 0.9), ('game1', 0.1)):
        a.js('Math.random = function () { return %s; }; 0' % rnd); r.open(a)
        r.check(r.until(a, "MUSIC.track === '%s' && MUSIC.level > 0.25" % n, 12) and a.js('MUSIC.level') < 0.32,
                'a board opens: the home piece gives way to %s, softer (%.2f)' % (n, a.js('MUSIC.level')), a)
        a.js('BG.close()'); a.size(True)
        r.check(r.until(a, "MUSIC.track === 'home' && MUSIC.state === 'running' && MUSIC.level > 0.4", 8), 'back home the home piece goes on', a)
        a.size(False)
    a.size(True)
    xy = a.js("(function(){var q=document.getElementById('mus').getBoundingClientRect();return [q.left+q.width/2,q.top+q.height/2]})()")
    tap(a, *xy)
    r.check(r.until(a, "MUSIC.state === 'suspended'", 6) and a.js("document.getElementById('mus').getAttribute('aria-checked')") == 'false', 'the note turns it off', a)
    tap(a, 8, 835); time.sleep(0.6)
    r.check(a.js('MUSIC.state') == 'suspended', 'and it stays off', a)
    a.go(APP + '?mock&t=%d' % (time.time() * 1000)); time.sleep(0.5); tap(a, 8, 835); time.sleep(1)
    r.check(a.js('MUSIC.state') in ('none', 'suspended') and a.js('MUSIC.level') == 0, 'also the next time the app is opened', a)
    tap(a, *xy)
    r.check(r.until(a, "MUSIC.state === 'running' && MUSIC.level > 0.4", 10), 'the note turns it on again', a)


def dice_in_hand(r):
    """Your throw, finger held on the board: the waiting dice gather round it and circle it; let go off the board they go
    back, on the board they are thrown from where they are; a quick tap just throws; a second finger closing the board lets go."""
    a = r.phone('A'); r.seed(a, gdoc(phase='roll', turn='A')); r.open(a); time.sleep(5); a.js(HEAR); a.tap(5, 5); time.sleep(0.5)
    b = a.js("(function(){var q=document.getElementById('board').getBoundingClientRect();return [q.left,q.top,q.width,q.height]})()")
    P = lambda u, w, i=0: {'x': b[0] + b[2] * u, 'y': b[1] + b[3] * w, 'id': i}
    T = lambda t, *p: a.ws.call('Input.dispatchTouchEvent', type=t, touchPoints=list(p))
    look = "(function(){var h=__T.HAND;return h&&{th:h.th,ds:h.ds.map(function(d){return [(d.x-__T.W*.6)/__T.L.ds,(d.y-__T.H*.55)/__T.L.ds]})}})()"
    T('touchStart', P(.6, .55)); time.sleep(1.2); h1 = a.js(look); time.sleep(0.6); h2 = a.js(look)
    far = [(x * x + y * y) ** .5 for x, y in (h1 or {'ds': []})['ds']]
    r.check(len(far) == 2 and all(1.1 < f < 2.6 for f in far), 'held still: both dice round the finger (%s dice away)' % far, a)
    r.check(bool(h1 and h2) and 0.8 < h2['th'] - h1['th'] < 3, 'and going round it, slowly', a)
    r.check('shake' not in heard(a), 'without a rattle while the finger rests (%s)' % heard(a), a)
    for i in range(1, 7): T('touchMove', {'x': b[0] + b[2] * .6, 'y': b[1] + b[3] * .55 + (b[1] + b[3] * .45 + 6) * i / 6}); time.sleep(0.03)
    T('touchMove', {'x': b[0] + b[2] * .6, 'y': b[1] + b[3] + 8}); time.sleep(0.05); T('touchEnd'); time.sleep(1.5)
    r.check(a.js("__T.G.phase === 'roll' && !__T.HAND && !__T.D.length"), 'let go off the board: nothing thrown, the dice are back', a)
    # two fingers closing the board while the dice are in the hand
    T('touchStart', P(.1, .5, 1)); time.sleep(0.5); T('touchStart', P(.1, .5, 1), P(.9, .5, 2))
    for i in range(1, 13): T('touchMove', P(.1 + .3 * i / 12, .5, 1), P(.9 - .3 * i / 12, .5, 2)); time.sleep(0.03)
    r.check(a.js('!!__T.FOLD && !__T.HAND'), 'a pinch closes the board instead', a)
    for i in range(12, 0, -1): T('touchMove', P(.1 + .3 * i / 12, .5, 1), P(.9 - .3 * i / 12, .5, 2))
    time.sleep(0.3); T('touchEnd'); time.sleep(1.2)
    r.check(a.js("!__T.FOLD && __T.G.phase === 'roll' && __T.canThrow()"), 'and open again it is still your throw', a)
    # thrown from the hand
    a.js("""window.__from = null; (function w() { var h = __T.HAND, d = __T.D.filter(function (d) { return d.live; });
      if (d.length) { __from = [window.__h, d.map(function (q) { return [q.x, q.y]; })]; return; } window.__h = h && h.ds.map(function (q) { return [q.x, q.y]; }); requestAnimationFrame(w); })(); 0""")
    T('touchStart', P(.6, .55)); time.sleep(0.8); T('touchEnd'); time.sleep(0.4)
    f = a.js('__from'); gap = max(abs(f[0][i][k] - f[1][i][k]) for i in (0, 1) for k in (0, 1)) if f and f[0] else None
    r.check(gap is not None and gap < 130, 'let go on the board: thrown from the hand (%s px from it in a frame)' % gap, a)
    r.check(r.until(a, "__T.G.phase === 'move'", 6) and not a.js('__T.HAND'), 'and the throw counts', a)
    r.screen(a, 'after a throw from the hand'); close(a)
    a = r.phone('A'); r.seed(a, gdoc(phase='roll', turn='A')); r.open(a); time.sleep(5)
    a.tap(b[0] + b[2] * .7, b[1] + b[3] * .5)
    r.check(r.until(a, "__T.G.phase === 'move'", 6), 'a quick tap throws as before', a)
    close(a)


def board_shut(r):
    """The board closed by two hands, either half on top: the lid covers the other half to its edges, the clasp is down and
    on the lid's edge, the words clear of it; and checkers on a point touch."""
    for side, (dl, dr) in (('r', (.39, .30)), ('l', (.30, .39))):
        a = r.phone('A'); r.seed(a, gdoc(phase='roll', turn='A')); r.open(a); time.sleep(5)
        gaps = a.js("[2,3,5].map(function(n){return Math.abs(__T.posOf(8,1,n)[1]-__T.posOf(8,0,n)[1])/__T.L.r})")
        r.check(max(gaps) <= 2.1 and abs(gaps[0] - gaps[1]) < .01, 'checkers on a point touch (%s radii apart)' % gaps, a)
        b = a.js("(function(){var q=document.getElementById('board').getBoundingClientRect();return [q.left,q.top,q.width,q.height]})()")
        P = lambda u, i: {'x': b[0] + b[2] * u, 'y': b[1] + b[3] * .5, 'id': i}
        T = lambda t, *p: a.ws.call('Input.dispatchTouchEvent', type=t, touchPoints=list(p))
        T('touchStart', P(.08, 1)); T('touchStart', P(.08, 1), P(.92, 2))
        for i in range(1, 17): T('touchMove', P(.08 + dl * i / 16, 1), P(.92 - dr * i / 16, 2)); time.sleep(0.03)
        time.sleep(0.4); T('touchEnd'); time.sleep(2)
        q = a.js("""(function(){var F=__T.FOLD;if(!F)return null;var R=function(e){var q=e.getBoundingClientRect();return [q.left,q.top,q.right,q.bottom]};
          var top=F.side==='r'?F.lleaf:F.leaf, under=F.side==='r'?F.fr:F.lh;
          return {side:F.side,lk:F.lk,lid:R(top.querySelector('.bk')),under:R(under),cl:R(top.querySelector('.cl')),note:R(F.note.querySelector('small')),on:F.note.classList.contains('on')}})()""")
        r.check(bool(q) and q['side'] == side and q['on'], 'shut, the %s half below, and asking' % side, a)
        d = [q['under'][0] - q['lid'][0], q['under'][1] - q['lid'][1], q['lid'][2] - q['under'][2], q['lid'][3] - q['under'][3]]
        r.check(all(-0.6 < x < 8 for x in d), 'the lid covers the other half, edge to edge (%s px over)' % [round(x, 1) for x in d], a)
        c, l, n = q['cl'], q['lid'], q['note']
        edge = c[2] - l[2] if side == 'r' else l[0] - c[0]
        r.check(q['lk'] > .98 and 0 < edge < 6, 'the clasp is down, on the edge (%.1f px past it)' % edge, a)
        r.check(n[2] < c[0] if side == 'r' else n[0] > c[2], 'the words are clear of the clasp', a)
        close(a)


def stack_overlap(r):
    """Seen from a little in front, a checker nearer the bottom of the screen lies over the one above it, on both
    sides of the board: the near side's stacks overlap the same way as the far side's."""
    a = r.phone('A'); r.seed(a, gdoc(phase='roll', turn='A')); r.open(a); time.sleep(5)
    a.js("""window.__ck = []; (function () { var P = CanvasRenderingContext2D.prototype, di = P.drawImage; P.drawImage = function (im, x, y, w, h) {
      if (arguments.length === 5 && im && im.width === Math.ceil(__T.L.r * 2.5 * devicePixelRatio)) __ck.push([performance.now(), Math.round(x + w / 2), y + h / 2]);
      return di.apply(this, arguments); }; })(); 0""")
    time.sleep(0.6)
    ds = a.js('__ck'); frames, cur, last = [], [], None
    for t, x, y in ds:
        if last is not None and t - last > 5: frames.append(cur); cur = []
        cur.append((x, y)); last = t
    frames = [f for f in frames if len(f) >= 20]
    bad = []
    for f in frames:
        cols = {}
        for x, y in f: cols.setdefault(x, []).append(y)
        bad += [x for x, ys in cols.items() if ys != sorted(ys)]
    r.check(bool(frames) and not bad, 'the checker lower on the screen is drawn over the one above it (%d frames, %d stacks the wrong way)' % (len(frames), len(bad)), a)
    r.screen(a, 'stacks on both sides')
    close(a)


def rename(r):
    """With accounts: Quad changes the name friends see, on the page where he changes his checker. An empty name is not
    saved, Cancel keeps the old one; saved, it is his name on both phones (home and card) and in the admin's list."""
    ck = {'m': 'bone', 't': 2, 'f': 'rosette', 'i': 'brass', 'a': 0.2, 's': 4242}
    seed = {'players/ua': {'name': 'Quad', 'ck': ck, 'elo': 1500, 't': 1}, 'players/ub': {'name': 'Nolf', 'ck': ck, 'elo': 1500, 't': 2},
            'emails/ua': {'email': 'quad@example.com', 'name': 'Quad'}}
    a = cloud_phone(r, 'ua')
    a.js("Object.keys(localStorage).forEach(function(k){ if (/^fb:|^bgEnd:|^bgSeen:/.test(k)) localStorage.removeItem(k); });" +
         ''.join("localStorage.setItem('fb:%s', %s);" % (k, json.dumps(json.dumps(v))) for k, v in seed.items()) + "location.reload()")
    time.sleep(1); r.until(a, "!!window.BG && document.querySelectorAll('.star').length >= 2", 10)
    b = cloud_phone(r, 'ub'); r.until(b, "document.querySelectorAll('.star').length >= 2", 10)
    names = "[].map.call(document.querySelectorAll('.star'),function(x){return (x.getAttribute('aria-label')||'').split(',')[0]}).sort().join()"
    fb = lambda k: json.loads(a.js("localStorage.getItem('fb:%s')" % k) or 'null') or {}
    tap_star = "(function(n){var s=[].filter.call(document.querySelectorAll('.star'),function(x){return (x.getAttribute('aria-label')||'').indexOf(n+',')===0})[0]; if(!s) return false; var o={bubbles:true,pointerId:1,clientX:0,clientY:0}; s.dispatchEvent(new PointerEvent('pointerdown',o)); s.dispatchEvent(new PointerEvent('pointerup',o)); return true;})"
    def editor(who):
        a.js(tap_star + "('%s')" % who)
        if not r.until(a, "!!document.querySelector('#card.open [data-act=edit]')", 2): a.js(tap_star + "('%s')" % who)
        a.js("document.querySelector('#card.open [data-act=edit]').click()")
        return r.until(a, "!document.getElementById('edit').hidden && document.getElementById('edit').classList.contains('open')", 5)
    def type_name(t):
        a.js("var i=document.getElementById('eName'); i.focus(); i.select()")
        a.ws.call('Input.dispatchKeyEvent', type='keyDown', key='Backspace', code='Backspace', windowsVirtualKeyCode=8)
        a.ws.call('Input.dispatchKeyEvent', type='keyUp', key='Backspace', code='Backspace', windowsVirtualKeyCode=8)
        if t: a.ws.call('Input.insertText', text=t)
    shut = "document.getElementById('edit').hidden"
    r.check(editor('Quad'), 'Quad opens his checker from his own card', a)
    r.check(a.js("document.getElementById('eName').value") == 'Quad', 'his name is there, under the checker, to change', a)
    type_name('   ')
    a.js("document.querySelector('#edit [data-e=save]').click()"); time.sleep(0.8)
    r.check(not a.js(shut) and fb('players/ua').get('name') == 'Quad', 'an empty name is not saved: the page stays open', a)
    type_name('Someone')
    a.js("document.querySelector('#edit [data-e=cancel]').click()"); time.sleep(0.8)
    r.check(a.js(shut) and fb('players/ua').get('name') == 'Quad', 'Cancel: the name is still Quad', a)
    r.check(editor('Quad') and a.js("document.getElementById('eName').value") == 'Quad', 'opened again, it shows Quad, not the cancelled name', a)
    type_name('  Quad   the  Great ')
    a.js("document.querySelector('#edit [data-e=save]').click()")
    r.check(r.until(a, shut, 5), 'Save closes the page', a)
    r.check(fb('players/ua').get('name') == 'Quad the Great' and fb('players/ua').get('ck') == ck, 'saved as “Quad the Great” (spaces tidied), checker kept (%s)' % fb('players/ua').get('name'))
    r.check(fb('emails/ua').get('name') == 'Quad the Great' and fb('emails/ua').get('email') == 'quad@example.com', 'the admin’s list has the new name, email kept (%s)' % fb('emails/ua'))
    r.check(r.until(a, names + " === 'Computer,Nolf,Quad the Great'", 5), 'Quad’s home shows the new name (%s)' % a.js(names), a)
    r.check(r.until(b, names + " === 'Computer,Nolf,Quad the Great'", 8), 'Nolf’s home shows it too (%s)' % b.js(names), b)
    a.js(tap_star + "('Quad the Great')")
    r.check(r.until(a, "(document.querySelector('#card.open h4')||{}).textContent === 'Quad the Great'", 5), 'and Quad’s own card', a)
    for p in (a, b): p.ws.call('Page.close')


SCENARIOS = [home_music, offer_carry, invite_new_match, invite_elsewhere, invite_old_friend, note_corner, elo_after_match,offer_upright, offer_rotate_twice, open_variants, reopen_variants, wiped_pictures, rollout_variants, pinch_variants, rewind_move, rewind_mid_turn, rewind_computer, rewind_offered,
             double_take_back, double_too_late, double_reload, double_ahead, double_ahead_taken_back, double_after_own_throw, double_own_phone, double_computer, double_accounts, rollout_pace,
             undo_one_die, closed_out_skip, closed_out_double, closed_out_computer, computer_kept, end_card_challenge, end_always_seen,
             rollout_hold, replay_hold, rollout_unspoiled, rollout_double, rollout_double_follow, rollout_left, dice_sounds, board_sounds, dice_in_hand, board_shut, stack_overlap, rename]

if __name__ == '__main__':
    want = sys.argv[1:]
    c = Chrome()
    try:
        for f in SCENARIOS:
            if want and f.__name__ not in want: continue
            print(f.__name__, '—', f.__doc__.strip().split('\n')[0], flush=True)
            r = Run(c, f.__name__)
            try: f(r)
            except Exception: r.fails.append('crashed'); traceback.print_exc()
            c.close_tabs()
            results.append((f.__name__, r.n, r.fails))
    finally:
        c.close()
    bad = [x for x in results if x[2]]
    print('\n%d scenarios, %d checks, %d failed' % (len(results), sum(x[1] for x in results), sum(len(x[2]) for x in results)))
    sys.exit(1 if bad else 0)
