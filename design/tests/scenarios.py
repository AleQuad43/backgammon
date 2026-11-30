"""Real-phone scenarios: two tabs (phones.py), each checked on what its screen shows (window.__screen in the test build).
  python3 design/build_app.py && python3 design/tests/make_sim.py
  python3 -m http.server 8771 --directory design   (in another terminal)
  python3 design/tests/scenarios.py [name ...]     (no names: all of them)
Screenshots of failures go to design/tests/shots/."""
import json, os, sys, time, traceback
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
        p.js("Object.keys(localStorage).forEach(function(k){ if (/^mock:|^bgSeen:|^bgEnd:/.test(k)) localStorage.removeItem(k); });"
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


def invite_new_match(r):
    """With accounts: Quad and Nolf have never played. Quad opens Nolf's card and taps Play. Nolf's phone must show the
    challenge (his turn), open it, see Quad's opening die, and throw his own. Also times how long each step takes to
    reach the other phone."""
    ck = {'m': 'bone', 't': 2, 'f': 'rosette', 'i': 'brass', 'a': 0.2, 's': 4242}
    seed = {'players/ua': {'name': 'Quad', 'ck': ck, 'elo': 1500, 't': 1}, 'players/ub': {'name': 'Nolf', 'ck': ck, 'elo': 1500, 't': 2}}
    a = cloud_phone(r, 'ua')
    a.js("Object.keys(localStorage).forEach(function(k){ if (/^fb:|^bgEnd:|^bgSeen:|^newMatch/.test(k)) localStorage.removeItem(k); });" +
         ''.join("localStorage.setItem('fb:%s', %s);" % (k, json.dumps(json.dumps(v))) for k, v in seed.items()) + "location.reload()")
    time.sleep(1); r.until(a, "!!window.BG && document.querySelectorAll('.star').length >= 2", 10)
    b = cloud_phone(r, 'ub'); r.until(b, "document.querySelectorAll('.star').length >= 2", 10)
    tap_star = "(function(n){var s=[].filter.call(document.querySelectorAll('.star'),function(x){return (x.getAttribute('aria-label')||'').indexOf(n+',')===0})[0]; if(!s) return false; var o={bubbles:true,pointerId:1,clientX:0,clientY:0}; s.dispatchEvent(new PointerEvent('pointerdown',o)); s.dispatchEvent(new PointerEvent('pointerup',o)); return true;})"
    r.check(a.js(tap_star + "('Nolf')"), 'Quad taps Nolf on home', a)
    r.check(r.until(a, "!!document.querySelector('#card.open [data-act=board]')", 5), 'Nolf’s card shows a Play button', a)
    r.check(r.until(a, "document.querySelectorAll('#card.open .cpick canvas').length === 2", 5), 'the card offers the white and black checkers', a)
    a.js("(function(){var b=document.querySelector('#card.open .cpick[data-c=\"1\"]'); b.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,pointerId:3,clientX:5})); b.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,pointerId:3,clientX:5}));})()")
    r.check('black' in (a.js("document.getElementById('colHint').textContent") or '').split(',')[0], 'Quad taps black: %s' % a.js("document.getElementById('colHint').textContent"), a)
    a.size(False)
    a.js("document.querySelector('#card.open .big[data-act=board]').click()")
    t0 = time.time()
    r.check(r.until(a, "!!localStorage.getItem('fb:games/ua_ub')", 10), 'the new match is saved (games/ua_ub)', a)
    d = json.loads(json.loads(a.js("localStorage.getItem('fb:games/ua_ub')") or 'null')['j']) if a.js("localStorage.getItem('fb:games/ua_ub')") else {}
    r.check(d.get('phase') == 'opening' and (d.get('open') or {}).get('A'), 'it is the opening, with Quad’s die thrown (%s)' % [d.get('phase'), d.get('open')])
    r.check(d.get('col') == {'A': 1, 'B': 0}, 'Quad is black, Nolf white, in the shared game (%s)' % d.get('col'))
    r.check(r.until(a, "__T.TONE && __T.TONE.me === 1 && __T.TONE.them === 0", 5), 'Quad’s board draws him black (%s)' % a.js("JSON.stringify(__T.TONE)"), a)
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
    r.check(r.until(a, "__T.G && ['move','remote','roll'].indexOf(__T.G.phase) >= 0", 15), 'Quad’s phone learns who starts after %.1f s (%s)' % (time.time() - t1, a.js("__T.G && __T.G.phase")), a)
    for p in (a, b): p.ws.call('Page.close')


def invite_old_friend(r):
    """With accounts: Quad and Nolf finished a match long ago (both saw the end, or not). Quad taps Play on Nolf's card:
    his board goes straight to the new match (his die thrown, waiting), never the end of the old one. Nolf gets the
    invitation, not the old ending."""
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
        ok = r.until(a, "(function(){var d=JSON.parse(JSON.parse(localStorage.getItem('fb:games/ua_ub')).j); return d.game === 4 && d.phase === 'opening';})()", 6)
        r.check(ok, tag + ' Quad’s new match is saved at once', a)
        time.sleep(0.5)
        bad = a.js("!document.getElementById('over').hidden || (__T.G && (__T.G.phase === 'over' || __T.G.phase === 'replay'))")
        r.check(not bad and r.until(a, "/Waiting for Nolf to accept/.test(document.getElementById('status').textContent)", 6),
                tag + ' Quad sees his new opening, not the old end (%s, “%s”)' % (a.js("__T.G && __T.G.phase"), a.js("document.getElementById('status').textContent")), a)
        b = cloud_phone(r, 'ub'); r.until(b, "document.querySelectorAll('.star').length >= 2", 10)
        b.size(False)
        b.js("BG.open({id: 'ua', gid: 'ua_ub', seat: 'B', seats: {A: {name: 'Quad', ini: 'ua'}, B: {name: 'Nolf', ini: 'ub'}}, name: 'Quad', ini: 'ua', to: 5, pips: true, newMatch: false})")
        r.check(r.until(b, "!!document.querySelector('#over .card3.inv')", 8), tag + ' Nolf gets the invitation, not the old ending (%s)' % b.js("__T.G && __T.G.phase"), b)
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
    a.tap(300, 200)
    r.check(r.until(a, OVER, 5), 'a tap still jumps to the end', a)
    time.sleep(0.8); r.screen(a, 'after skipping')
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


SCENARIOS = [invite_new_match, invite_old_friend, elo_after_match,offer_upright, offer_rotate_twice, open_variants, reopen_variants, wiped_pictures, rollout_variants, pinch_variants, rewind_move, rewind_mid_turn, rewind_computer,
             double_take_back, double_too_late, double_reload, double_ahead, double_ahead_taken_back, double_after_own_throw, double_own_phone, double_computer, double_accounts, rollout_pace]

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
