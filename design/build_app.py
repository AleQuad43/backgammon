"""Builds app.html: the friends home (orbs) + the board from game.html, with the sky following the time of day.
The board's script is taken from game.html and patched in a few named places, so board fixes made in game.html
can be carried over by running this again:  python3 build_app.py"""
import re, pathlib

HERE = pathlib.Path(__file__).parent
game = (HERE / 'game.html').read_text()
shell = (HERE / 'app_shell.html').read_text()

js = game[game.index('<script>') + len('<script>'):game.rindex('</script>')]

def sub(old, new, count=1):
    global js
    n = js.count(old)
    assert n == count, (old, n)
    js = js.replace(old, new)

def resub(pat, new, count=1):
    global js
    js, n = re.subn(pat, new, js, flags=re.S)
    assert n == count, (pat, n)

# The board fills the screen: no scaled phone frame.
resub(r"function fit\(\) \{.*?\n  \}\n", "function fit() {}\n")
# Board sky: the time-of-day pools, shared with the home screen.
sub("var sk = document.querySelector('.sky')", "var sk = $('gsky')")
sub("c: '--g1' }", "c: '--p1' }"); sub("c: '--g2' }", "c: '--p2' }"); sub("c: '--g3' }", "c: '--p3' }")
sub("}).join(', ') + ', var(--gbase)';", "}).join(', ') + ', var(--sky)';")
# Highlight colours follow the sky's hues as the day goes on.
sub("var SKYC = null;", "var SKYC = null; setInterval(function () { SKYC = null; }, 20000);")
# Prototype controls that lived in the notes below the board.
resub(r"\n  \$\('spinDur'\)[^\n]*\n  \$\('spinDur'\)[^\n]*\n  \$\('spinTry'\)[^\n]*", "")
resub(r"\n  \$\('holdMs'\)[^\n]*\n  \$\('holdMs'\)[^\n]*", "")
resub(r"\n  \$\('aiDbl'\)\.addEventListener[^\n]*", "")
sub(" $('aiDbl').textContent = 'Let Luca double you on his next turn';", "")
sub("\n    $('aiDbl').hidden = !!DUO;", "")
sub("\n  $('seatBtn').addEventListener('click', pickSeat);", "")
sub(" $('seatBtn').hidden = false;", "")
resub(r"\n  \$\('flip'\)[^\n]*\n  \$\('bearoff'\)[^\n]*\n  \$\('restart'\)[^\n]*", "")
sub("\n  $('goFull').addEventListener('click', goFull);", "")
resub(r"\n  document\.addEventListener\('pointerdown', function first[^\n]*", "")
# The opponent is whoever you opened the game with.
sub("SEATS[DUO.other] : { name: 'Luca', ini: 'LU' }", "SEATS[DUO.other] : OPP")
sub("say('Luca is playing.')", "say(NAME.them + ' is playing.')")
sub("say('Luca rolled ' + D[0].v + '. Throw yours.')", "say(NAME.them + ' rolled ' + D[0].v + '. Throw yours.')")
sub("'Luca starts'", "NAME.them + ' starts'")
sub("say('Luca rolled ' + v + ' when he challenged you. Throw yours.');", "say(NAME.them + ' rolled ' + v + ' when they challenged you. Throw yours.');")
sub("var keep = G ? G.score : { me: 3, them: 2 };", "var keep = G ? G.score : (OPP.score || { me: 0, them: 0 });")
# The two real players for the first test.
sub("var SEATS = { A: { name: 'Alessandro', ini: 'AL' }, B: { name: 'Luca', ini: 'LU' } };", "var SEATS = { A: { name: 'Quad', ini: 'QU' }, B: { name: 'Nolf', ini: 'NO' } };")
sub("'<button data-s=\"A\">Me (Alessandro)</button><button data-s=\"B\">Luca</button>", "'<button data-s=\"A\">Quad</button><button data-s=\"B\">Nolf</button>")
sub("me = DUO ? SEATS[DUO.seat] : { ini: 'AL' }", "me = DUO ? SEATS[DUO.seat] : { ini: window.MYID || 'qu' }")
# Seat choice: joining happens when you open the game with Luca, not on load.
resub(r"var m = q\.match\(/\[\?&\]seat=\(\[AB\]\)/\), s = m \? m\[1\] : null;\n\s*if \(!s\) try \{ s = localStorage\.getItem\('duoSeat'\); \} catch \(e\) \{\}\n\s*if \(s === 'A' \|\| s === 'B'\) joinDuo\(s\); else if \(s !== 'ai'\) pickSeat\(\);",
      "if (PENDING) { var f = PENDING; PENDING = null; f(); }")
sub("      if (!db) return;\n      DB = db;", "      if (!db) { NODB = true; if (PENDING) { var f0 = PENDING; PENDING = null; f0(); } return; }\n      DB = db;")
sub("}).catch(function () {});\n  }\n\n  /* ---------- start", "}).catch(function () { NODB = true; });\n  }\n\n  /* ---------- start")
# Start-up: nothing is shown until a game is opened from home.
sub("  fit(); layout(); start(); connect();", "  connect();")
sub("window.addEventListener('resize', function () { fit(); layout(); });", "window.addEventListener('resize', function () { if (!$('gv').hidden) layout(); });")

api = r"""
  /* ---------- App hooks: the home screen opens and closes the board ---------- */
  var OPP = { name: 'Nolf', ini: 'NO' }, CUR = null, PENDING = null, NODB = false;
  function comeBack() {
    if (!DUO || !DUO.away) return false;
    DUO.away = false;
    var d = DUO.pending; DUO.pending = null; if (!d) return false;
    applyShared(d, true); return true;
  }
  function storedSeat() { var m = location.search.match(/[?&]seat=([AB])/); if (m) return m[1]; try { return localStorage.getItem('duoSeat'); } catch (e) { return null; } }
  /* The board is a step in the phone's history, so the back gesture takes you to your friends. */
  function showBoard() { $('gv').hidden = false; layout(); paintSky(skyA); if (!(history.state && history.state.bg)) try { history.pushState({ bg: 1 }, ''); } catch (e) {} }
  window.BG = {
    open: function (o) {
      showBoard(); BOTG.on = false;
      /* Real accounts: one shared game per pair of friends, seat decided by the app. */
      if (o.gid && !NODB) {
        if (!DB) { PENDING = function () { window.BG.open(o); }; say('Connecting to the shared game…'); return; }
        /* another game, or the same pair seen from the other seat (signed out and in as the other player on this phone) */
        stopRewind();
        if (DUO && (DUO.gid !== o.gid || DUO.seat !== o.seat)) { if (DUO.unsub) DUO.unsub(); DUO = null; G = null; }
        CUR = o.id; SEATS.A = o.seats.A; SEATS.B = o.seats.B; OPP = SEATS[o.seat === 'A' ? 'B' : 'A'];
        /* a finished match on the table and "Play" pressed at home: a new one starts as soon as the old end is on screen */
        NEWM = o.newMatch ? { to: o.to || 5, pips: o.pips !== false, col: o.col } : null;
        if (!DUO) { CASE.fresh = true; MATCH = o.to || 5; SHOWPIPS = o.pips !== false; NEWCOL = o.col === 1 ? 1 : 0; window.GAMEID = o.gid; joinDuo(o.seat); DUO.gid = o.gid; }
        /* no match on the table (an invitation was turned down): Play starts a new one */
        else if (DUO.lastDoc && !DUO.lastDoc.board && !DUO.pending) { DUO.away = false; MATCH = o.to || 5; SHOWPIPS = o.pips !== false; NEWCOL = o.col === 1 ? 1 : 0; newGame(true); }
        /* back to the board: what came in while it was put away plays now, as missed turns */
        else if (comeBack()) {}
        /* back to a game that had ended (its card was closed with the board): show the end again, with its buttons */
        else if (DUO.lastDoc && G && (G.phase === 'over' || DUO.prevShow) && (NEWM || $('over').hidden)) { DUO.overShown = false; DUO.prevShow = null; applyShared(DUO.lastDoc, true); }
        /* back to an invitation whose note was put away with the board: it is waiting, so it comes up again */
        else if (DUO.lastDoc && G && G.phase === 'invite' && $('over').hidden) applyOpening(DUO.lastDoc, true);
        return;
      }
      if (o.duo && !NODB) {
        if (!DB) { PENDING = function () { window.BG.open(o); }; if (!G) { OPP = o; setNames(); start(); } say('Connecting to the shared game…'); return; }
        CUR = 'duo';
        if (!DUO) { CASE.fresh = true; var s = storedSeat(); if (s === 'A' || s === 'B') joinDuo(s); else pickSeat(); }
        else comeBack();
        return;
      }
      if (REPL) REPL.stop();
      stopRewind();
      if (DUO) { if (DUO.unsub) DUO.unsub(); DUO = null; }
      var fresh = CUR !== o.id || !G; CUR = o.id; OPP = o; setNames();
      /* the Computer: its level from its card, and its engine loading now, so it's ready by its first move */
      if (o.level) LEVEL = o.level; gnu();
      /* its game is kept on this phone and goes on where it was (see "The Computer's game, kept on this phone") */
      BOTG.on = !!o.bot; if (o.bot) { botOpen(o, fresh); return; }
      if (fresh) { CASE.fresh = true; G = null; SHOWPIPS = o.pips !== false; TONE = o.col === 1 ? { me: 1, them: 0 } : { me: 0, them: 1 }; if (o.to) { MATCH = o.to; $('scTo').textContent = 'match to ' + MATCH; } start(); }
    },
    close: function () {
      stopRewind();
      if (DAYF) { DAYF = 0; if (window.skyShift) window.skyShift(0, 600); }
      /* the shared game keeps listening, but holds what arrives until the board is back (see joinDuo); a catch-up cut
         short starts again then */
      if (DUO) { DUO.away = true; roLeave(); if (REPL) { REPL.stop(); DUO.repKey = null; DUO.prevShow = null; if (!DUO.pending) DUO.pending = DUO.lastDoc; } }
      $('gv').hidden = true; $('over').hidden = true; if (history.state && history.state.bg) try { history.back(); } catch (e) {}
    },
    seat: function () { CUR = 'duo'; showBoard(); if (DB) pickSeat(); else say('The shared game needs the published page.'); },
    bearOff: function () { tryBearOff(); },
    restart: function () { if (DUO) newGame(true); else { G = null; start(); } },
    current: function () { return DUO && !DUO.gid ? 'no' : CUR; },
    /* home's view of the Computer: the game kept on this phone (null when none is on the table) and its finished matches */
    botGame: function () { return botOnTable(); },
    botMatches: function () { return botMatches(); },
    ready: function () { return !!G && $('over').hidden && !$('gv').hidden && (CUR !== 'duo' || !!(DUO && DUO.lastDoc)); }
  };
  window.addEventListener('popstate', function () { if (!$('gv').hidden) { window.BG.close(); if (window.onBoardClosed) window.onBoardClosed(); } });
  if (window.onBotSaved) window.onBotSaved();   /* home can show the kept game now that the board is here */
"""
sub("\n  /* ---------- start ---------- */", api + "\n  /* ---------- start ---------- */")

# Board styles, scoped under #gv so they don't clash with the home screen's.
css = game[game.index('\n.sky {'):game.index('\n.notes {')]
css = css.replace('breathe', 'gbreathe').replace('wob', 'gwob')
def scope(line):
    if not line.strip() or line.startswith('@') or line.startswith(' ') or '{' not in line: return line
    sel, rest = line.split('{', 1)
    return ', '.join('#gv ' + s.strip() for s in sel.split(',')) + ' {' + rest
css = '\n'.join(scope(l) for l in css.split('\n'))

# The rail on the board shows each player's checker instead of initials.
sub("ref: DB.doc('games/duo')", "ref: DB.doc('games/' + (window.GAMEID || 'duo'))")
sub("$('avThem').textContent = them.ini; $('avMe').textContent = me.ini;",
    "if (window.ckAv) { ckAv($('avThem'), them.ini); ckAv($('avMe'), me.ini); } else { $('avThem').textContent = them.ini; $('avMe').textContent = me.ini; }")

# Checker avatars: the drawing code lives in checkers.html (the workshop); the app gets the same code.
work = (HERE / 'checkers.html').read_text()
ck = work[work.index('  /* ---------- materials'):work.index('  /* ---------- canvases ---------- */')]
ages = re.search(r"  var AGES = .*?\n  function ageName.*?\n", work).group(0)
rnd = re.search(r"  function randomChecker\(\) .*?\n", work).group(0)
checker = ("(function () {\n" + ck + ages + rnd +
           "  window.Checker = { MAT: MAT, FACES: FACES, INLAYS: INLAYS, AGES: AGES, ageName: ageName, random: randomChecker, EDGE: EDGE, top: drawTop, tilt: drawTilt, texture: texture, chips: chipsFor, frac: fracColour, THICK: THICK,\n    /* drop the textures made so far (the phone may have wiped them, see freshCaches in the board) */\n    reset: function () { TEX = {}; DIRT = {}; } };\n})();")

out = shell.replace('/*BOARD_SCRIPT*/', js).replace('/*BOARD_CSS*/', css).replace('/*CHECKER*/', checker)
(HERE / 'app.html').write_text(out)
print('app.html', len(out))
(HERE / 'preview.html').write_text('<!doctype html>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n' + out)
(HERE / 'double-demo.html').write_text('<!doctype html>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>Double demo</title>\n<script>window.DEMO = "double";</script>\n' + out)
(HERE / 'over-demo.html').write_text('<!doctype html>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>End of game</title>\n<script>window.DEMO = "over";</script>\n' + out)

# The deployed version (GitHub Pages, ../docs): same page, installable, with Firebase as the shared store.
WEB_HEAD = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover, user-scalable=no">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="Backgammon">
<meta name="theme-color" content="#E6ECEA">
<link rel="manifest" href="manifest.webmanifest">
<link rel="apple-touch-icon" href="icon3-180.png">
<link rel="icon" href="icon3-192.png">
/*LAUNCH*/<script>
window.BG_WEB = true;
/* Firebase behind the same small doc/set/update/onSnapshot shape the board already uses.
   Each game is kept as one JSON string, so nested arrays are fine; update is a read-merge-write transaction. */
window.fbDb = function () {
  if (!window.firebase || !window.FB_CONFIG) return null;
  var fs = firebase.apps.length ? firebase.firestore() : (firebase.initializeApp(window.FB_CONFIG), firebase.firestore());
  function merge(a, b) { Object.keys(b).forEach(function (k) { if (b[k] && typeof b[k] === 'object' && !Array.isArray(b[k]) && a[k] && typeof a[k] === 'object') merge(a[k], b[k]); else a[k] = b[k]; }); return a; }
  function val(s) { return s.exists ? JSON.parse(s.data().j) : null; }
  return { doc: function (p) { var r = fs.doc(p); return {
    set: function (d) { return r.set({ j: JSON.stringify(d), t: Date.now() }); },
    update: function (d) { return fs.runTransaction(function (tx) { return tx.get(r).then(function (s) {
      var v = val(s); if (!v) throw { code: 'invalid_argument' }; tx.set(r, { j: JSON.stringify(merge(v, d)), t: Date.now() }); }); }); },
    onSnapshot: function (fn) { return r.onSnapshot(function (s) { var v = val(s); fn({ exists: !!v, data: function () { return v; }, metadata: s.metadata }); }); }
  }; },
    /* several records read and written in one step (fn gets what is there and returns what to write, or null) */
    swap: function (paths, fn) { var refs = paths.map(function (p) { return fs.doc(p); }); return fs.runTransaction(function (tx) {
      return Promise.all(refs.map(function (r) { return tx.get(r); })).then(function (ss) { var w = fn(ss.map(val)); if (w) w.forEach(function (d, i) { if (d) tx.set(refs[i], { j: JSON.stringify(d), t: Date.now() }); }); return w; }); }); } };
};
/*SW*/
/* The app is kept on the phone (docs/sw.js). A few seconds after it opens, out of the way of the start, it asks for all
   that a game against the Computer needs, so that one can be played without a connection from the first day. */
if ('serviceWorker' in navigator) addEventListener('load', function () {
  navigator.serviceWorker.register('sw.js');
  navigator.serviceWorker.ready.then(function (reg) { setTimeout(function () {
    if (navigator.onLine === false) return;
    var far = [].map.call(document.querySelectorAll('script[src^="https://www.gstatic.com/"], link[rel=stylesheet][href^="https://fonts."]'), function (x) { return x.src || x.href; });
    reg.active.postMessage({ keep: ['./', 'firebase-config.js', 'board/points.webp', 'board/band.webp', 'board/rosette.webp', 'sounds/sounds.json', 'sounds/sounds.wav'].concat(far) });
    /* installed: ask the phone not to clear it when it runs short of space */
    if (navigator.standalone && navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(function () {});
  }, 4000); });
});
/*END SW*/
</script>
</head>
<body>
/*SPLASH*/
/*FIREBASE*/"""
# The loading screen (design/splash.html) comes first in <body>, so it is painted before anything else; Firebase's
# scripts come after it (they hold up the page until loaded); the iPhone launch images (make_launch.py) go in <head>.
import make_launch
splash = (HERE / 'splash.html').read_text()
splash = splash[splash.index('<!--SPLASH-->\n') + len('<!--SPLASH-->\n'):splash.index('<!--/SPLASH-->')]
WEB_HEAD = (WEB_HEAD.replace('/*LAUNCH*/', make_launch.tags()).replace('/*SPLASH*/\n', splash)
            .replace('/*FIREBASE*/', """<script src="https://www.gstatic.com/firebasejs/10.14.1/firebase-app-compat.js"></script>\n<script src="https://www.gstatic.com/firebasejs/10.14.1/firebase-auth-compat.js"></script>\n<script src="https://www.gstatic.com/firebasejs/10.14.1/firebase-firestore-compat.js"></script>\n<script src="firebase-config.js"></script>\n"""))
assert out.count("Promise.resolve(/[?&]mock/.test(q) ? mockDb() : null)") == 1
web = out.replace("Promise.resolve(/[?&]mock/.test(q) ? mockDb() : null)",
                  "Promise.resolve(/[?&]mock/.test(q) ? mockDb() : (window.fbDb ? window.fbDb() : null))")
web = web.replace('<meta name="claude:viewport-fit-sides" content="cover">\n', '')
docs = HERE.parent / 'docs'
docs.mkdir(exist_ok=True)
(docs / 'index.html').write_text(WEB_HEAD + web + '\n</body>\n</html>\n')
print('docs/index.html', len(web))

# The board's photographs (the old inlaid case and its checkers) go next to the page.
import shutil
shutil.copytree(HERE / 'board', docs / 'board', dirs_exist_ok=True, ignore=shutil.ignore_patterns('src', '*.py'))
print('docs/board copied')
# So do the recorded sounds (cut by design/sounds/make_sounds.py).
shutil.copytree(HERE / 'sounds', docs / 'sounds', dirs_exist_ok=True, ignore=shutil.ignore_patterns('src', '*.py'))
print('docs/sounds copied')

# The map of the source files for Claude (notes/code-map.md): sections, line ranges, functions.
import codemap
codemap.main()
