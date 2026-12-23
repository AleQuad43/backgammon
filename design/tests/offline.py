"""The app without a connection: the deployed page with its real service worker (docs/sw.js) and the real engine, on a
server of its own that can be switched off (nothing answers) or made slow (nothing answers for a long time). Accounts
come from fake_firebase.js, which loses its connection too (localStorage.fbOff).
  python3 design/build_app.py && python3 design/tests/offline.py
Needs Google Chrome, no other server. Failures screenshot to design/tests/shots/."""
import functools, http.server, json, os, pathlib, subprocess, sys, threading, time

HERE = pathlib.Path(__file__).resolve().parent
DOCS = HERE.parent.parent / 'docs'
PORT = int(os.environ.get('OFFLINE_PORT', 8797))
os.environ['BASE'] = 'http://localhost:%d/' % PORT
os.environ.setdefault('PHONES_PORT', '9347')
sys.path.insert(0, str(HERE))
from phones import Chrome

subprocess.run([sys.executable, str(HERE / 'make_cloud.py')], check=True, env=dict(os.environ, KEEP_SW='1', OUT='sim_offline.html'))
PAGE = (HERE / 'sim_offline.html').read_text()
for old, new in [('<script src="fake_firebase.js"></script>', '<script>' + (HERE / 'fake_firebase.js').read_text() + '</script>'),
                 ("window.ENGINE_DIR = '../engine/'; window.SOUND_DIR = '../sounds/';", '')]:
    assert PAGE.count(old) == 1, old
    PAGE = PAGE.replace(old, new)
NET = {'mode': 'on'}


class Server(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if NET['mode'] == 'slow':
            t = time.time()
            while NET['mode'] == 'slow' and time.time() - t < 40: time.sleep(0.1)
        if NET['mode'] != 'on': self.close_connection = True; self.connection.close(); return
        if self.path.split('?')[0] in ('/', '/index.html'):
            b = PAGE.encode(); self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b); return
        super().do_GET()
    def log_message(self, *a): pass
    def handle_one_request(self):
        try: super().handle_one_request()
        except (OSError, ValueError): self.close_connection = True


Server.extensions_map = dict(Server.extensions_map, **{'.mjs': 'text/javascript', '.wasm': 'application/wasm'})
http.server.ThreadingHTTPServer.daemon_threads = True
srv = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), functools.partial(Server, directory=str(DOCS)))
threading.Thread(target=srv.serve_forever, daemon=True).start()

fails, n = [], 0
def check(ok, what):
    global n
    n += 1; print('  ✓' if ok else '  ✗', what, flush=True)
    if not ok:
        fails.append(what); (HERE / 'shots').mkdir(exist_ok=True); p.shot(str(HERE / 'shots' / ('offline_%d.png' % len(fails))))

def until(expr, secs=10):
    t = time.time()
    while time.time() - t < secs:
        try:
            if p.js(expr): return True
        except Exception: pass
        time.sleep(0.15)
    return False

def net(mode, told=True):
    """told: the phone knows it has no connection (airplane mode); else it only finds nothing answers"""
    NET['mode'] = mode
    p.js("localStorage.%s" % ("removeItem('fbOff')" if mode == 'on' else "setItem('fbOff','1')"))
    p.js("window.dispatchEvent(new StorageEvent('storage',{key:'fbOff'}))")
    p.ws.call('Network.emulateNetworkConditions', offline=mode != 'on' and told, latency=0, downloadThroughput=-1, uploadThroughput=-1)

def load():
    """the app closed and opened again; False if no page comes"""
    p.js("window.__old = 1")
    try: p.ws.call('Page.navigate', url=os.environ['BASE'] + '?as=ua')
    except RuntimeError: return False
    return until("!window.__old && !!window.BG && document.readyState === 'complete'", 15)

HOME = "document.querySelectorAll('.star').length === 3 && !document.getElementById('home').classList.contains('out')"
NAMES = "[].map.call(document.querySelectorAll('.star'),function(x){return (x.getAttribute('aria-label')||'').split(',')[0]}).sort().join()"
TITLE = "document.getElementById('bTitle').textContent"
def tap(name):
    p.js("(function(){var s=[].filter.call(document.querySelectorAll('.star'),function(x){return x.getAttribute('aria-label').indexOf('%s,')===0})[0],o={bubbles:true,pointerId:1,clientX:0,clientY:0};"
         "s.dispatchEvent(new PointerEvent('pointerdown',o)); s.dispatchEvent(new PointerEvent('pointerup',o)); s.click();})()" % name)
    return until("document.querySelector('#card.open h4') && document.querySelector('#card.open h4').textContent === '%s'" % name, 4)
def shut(): p.js("document.getElementById('scrim').click()"); time.sleep(0.6)
def computer():
    """opens the Computer's board and waits for its engine: True if GNU Backgammon itself is there"""
    if not tap('Computer'): return False
    p.js("document.querySelector('#card.open [data-act=board]').click()")
    return until("window.__eng === 'ready'", 25)

ck = {'m': 'bone', 't': 2, 'f': 'rosette', 'i': 'brass', 'a': 0.2, 's': 4242}
pts = [0] * 25
for a, k in {24: 2, 13: 5, 8: 3, 6: 5, 1: -2, 12: -5, 17: -3, 19: -5}.items(): pts[a] = k
game = {'v': 10, 'by': 'B', 'game': 1, 'round': 0, 'phase': 'roll', 'turn': 'A', 'open': {'A': None, 'B': None}, 'board': {'pts': pts, 'bar': {'A': 0, 'B': 0}, 'off': {'A': 0, 'B': 0}},
        'dice': None, 'cube': {'v': 1, 'owner': None}, 'offerBy': None, 'score': {'A': 1, 'B': 0}, 'result': None, 'to': 5, 'log': [], 'race': None, 'ro': None, 't0': 1, 'pips': True, 'prev': None}
seed = {'players/ua': {'name': 'Quad', 'ck': ck, 'elo': 1500}, 'players/ub': {'name': 'Nolf', 'ck': ck, 'elo': 1500},
        'matches/m1': {'players': ['ua', 'ub'], 'winner': 'ua', 'loser': 'ub', 'to': 5, 'score': [5, 2], 't0': 1, 't': 2},
        'games/ua_ub': {'j': json.dumps(game), 't': 1}}

c = Chrome()
try:
    p = c.tab('about:blank'); p.size(True); p.ws.call('Network.enable')
    p.ws.call('Page.addScriptToEvaluateOnNewDocument', source="(function(){var W=window.Worker; window.Worker=function(u,o){var w=new W(u,o); w.addEventListener('message',function(e){if(e.data&&/^(ready|init-error)$/.test(e.data.type))window.__eng=e.data.type}); return w;};})()")
    p.go('?as=ua')
    p.js(''.join("localStorage.setItem('fb:%s', %s);" % (k, json.dumps(json.dumps(v))) for k, v in seed.items()))
    load(); print('first visit, with a connection')
    check(until(HOME) and p.js("!!window.firebase") and until("/One game/.test(%s)" % TITLE, 5), 'home is there')
    until("(async function(){var c=await caches.open('bg-v2'), k=await c.match('engine/manifest.json'); window.__kept=!!k})(), window.__kept", 60)
    elo = p.js(NAMES + " + [].map.call(document.querySelectorAll('.star'),function(x){return x.getAttribute('aria-label')}).sort().join()")

    print('airplane mode, the Computer never played on this phone')
    net('off'); t = time.time()
    check(load(), 'the app opens'); check(until(HOME, 5), 'home shows everyone (%s)' % p.js(NAMES))
    check(p.js(NAMES + " + [].map.call(document.querySelectorAll('.star'),function(x){return x.getAttribute('aria-label')}).sort().join()") == elo, 'with the same Elo')
    check('No connection' in p.js(TITLE), 'it says there is no connection (%s)' % p.js(TITLE))
    time.sleep(3); p.shot(str(HERE / 'shots' / 'offline_home.png'))   # (after the loading screen)
    check(tap('Nolf'), 'Nolf’s card opens'); time.sleep(0.6); p.shot(str(HERE / 'shots' / 'offline_card.png'))
    p.js("(document.querySelector('#card.open [data-act=board]')||{click:function(){}}).click()"); time.sleep(1)
    check(p.js("document.getElementById('gv').hidden"), 'his game does not open'); shut()
    tap('Quad'); p.js("(document.querySelector('#card.open [data-act=edit]')||{click:function(){}}).click()"); time.sleep(1)
    p.js("document.querySelector('#edit [data-e=save]').click()"); time.sleep(0.5)
    check(not p.js("document.querySelector('#edit [data-e=save]').disabled"), 'saving the checker does not hang')
    p.js("document.querySelector('#edit [data-e=cancel]').click()"); time.sleep(0.8); shut()
    check(computer(), 'the Computer plays with its real engine (%s)' % p.js('window.__eng'))
    p.size(False)
    for _ in range(40):
        if p.js("!!__T.G && __T.G.phase === 'roll' && __T.G.turn === __T.ME || __T.G.phase === 'move'"): break
        if p.js("__T.canThrow()"): p.js("__T.myThrow(null)")
        time.sleep(1)
    check(p.js("/^(roll|move)$/.test(__T.G.phase)"), 'the match is under way (%s)' % p.js('__T.G.phase'))
    p.shot(str(HERE / 'shots' / 'offline_board.png'))
    errs = p.js("window.__errors.splice(0)"); check(not errs, 'no script errors %s' % (errs or ''))
    p.size(True); load(); until(HOME, 5)
    check(until("/move/.test((document.querySelector('.star[aria-label^=Computer] .st')||{}).textContent)", 4), 'closed and opened again: the Computer’s game is kept')

    print('the connection comes back')
    p.js("var g=JSON.parse(localStorage.getItem('fb:games/ua_ub')); window.__g=g.j; g=1")
    net('on')
    check(until("!/No connection/.test(%s)" % TITLE, 10), 'home is live again (%s)' % p.js(TITLE))
    check(p.js(NAMES) == 'Computer,Nolf,Quad' and p.js("document.getElementById('edit').hidden && document.getElementById('auth').hidden"), 'same friends, nobody asked to sign up again')
    check(json.loads(p.js("localStorage.getItem('fb:games/ua_ub')"))['j'] == json.dumps(game), 'the shared game is untouched')
    check(tap('Nolf'), 'Nolf’s card'); p.js("document.querySelector('#card.open [data-act=board]').click()")
    check(until("!document.getElementById('gv').hidden && __T.DUO && __T.DUO.lastDoc", 8), 'and his game opens')

    print('a connection that never answers')
    net('slow', told=False); t = time.time()
    check(load() and until(HOME, 15), 'home opens all the same (%.1f s)' % (time.time() - t))
    check('No connection' in p.js(TITLE), 'and says so'); net('on')

    print('signed out')
    until("!/No connection/.test(%s)" % TITLE, 10); tap('Quad'); p.js("document.querySelector('#card.open [data-act=signout]').click()"); time.sleep(0.8)
    check(not p.js("localStorage.getItem('bgHome')") and not p.js("document.getElementById('auth').hidden"), 'nothing of the home stays on the phone')
finally:
    c.close(); srv.shutdown()
print('\n%d checks, %d failed' % (n, len(fails)))
sys.exit(1 if fails else 0)
