# How the app is built and works

## Files
- `design/game.html` — the board, runnable alone as a prototype (sample opponent "Luca", notes and sliders below the
  board; those controls are cut out by the build). One IIFE script.
- `design/app_shell.html` — home and everything around the board. Placeholders `/*BOARD_CSS*/`, `/*BOARD_SCRIPT*/`,
  `/*CHECKER*/` are filled by the build.
- `design/checkers.html` — checker workshop (avatar look: material × tone × face × inlay × age/wear); its drawing code
  is pasted into the app as `/*CHECKER*/`.
- `design/navigation.html`, `design/elo-notes.html` — early design studies, not in the app.
- `design/board/make_board.py` — cuts `board/src/board_drawn.png` (the old inlaid case) into `points.webp` and the other
  pieces the board reassembles at exact geometry. `design/make_icons.py` → app icon (shesh besh 6–5 on marquetry).
- `design/splash.html` — the loading screen: the icon grown to the screen, dice thrown again until home calls
  `window.bgReady` (signed in with the friends loaded, or the sign-in screen; 8 s at most), then the ring opens onto home.
  Taps go through it. The build pastes it first in `<body>` of docs/index.html only (not app.html), Firebase's scripts
  after it. `design/make_launch.py` photographs its first frame (`?shot`, headless Chrome) into `docs/launch/` for
  every iPhone size (`DEVICES`; the build writes the `apple-touch-startup-image` tags from it). Rerun after changing
  the splash or the icon; iOS takes new launch images only when the app is added to the home screen again.
- `design/sounds/` — `src/` the recordings (dice: Nolf), `make_sounds.py` cuts them into `sounds.wav` + `sounds.json`
  (where each cut is), played by `SFX` in game.html (section "sounds"). New sound: a cut there, a `play` in SFX.
  Checkers are heard by one rule in `drawFrame` (`c.at`, where each last lay), so every move, undo and replay has it.
- `design/copy_engine.py` — copies GNU Backgammon (gnubg-web, GPL v3) into `docs/engine/`. The app is GPL v3 too
  (`LICENSE`, `NOTICE.md`).

## Build: `python3 design/build_app.py`
1. Takes game.html's script, patches it in named places (`sub`/`resub`, each asserts exactly one match): board fills
   the screen, sky = time-of-day pools shared with home, prototype controls removed, …
2. Scopes game.html's CSS under the app, pastes the checker code.
3. Writes `design/app.html` (+ `preview.html`, `double-demo.html`, `over-demo.html` = same page with `window.DEMO`).
4. Writes `docs/index.html` = app + `WEB_HEAD` (PWA meta, Firebase compat SDK, `fbDb` adapter, service worker);
   copies `design/board` → `docs/board` and `design/sounds` → `docs/sounds`; rewrites `notes/code-map.md`.

## Modes of the same page
- No Firebase (inside Claude, local server): sample players Quad and Nolf + the Computer; nothing shared.
- `?mock` — shared test store in localStorage (`mockDb`), two tabs/frames act as two phones.
- Deployed (`window.BG_WEB`, `CLOUD` true): Firebase accounts, real friends.
- Test URLs: `?hour=21` pins the sky hour, `?fastday` runs a day in minutes, `?demo=over|double`.

## Shared game (games/{uidA_uidB}, seat A = the smaller uid)
- One JSON doc holds the whole game from seat A's side; seat B mirrors points (25 − a). Built by `buildDoc`,
  applied by `applyShared` (section "Two devices").
- Fields: `v` (version), `by` (writer seat), `game`, `round`, `phase` (opening | roll | move | offered | rollout | over |
  sync), `turn`, `open {A,B}` (opening dice), `board {pts[25] signed +A −B, bar, off}`, `dice {by,n,t,list[{v,used}]}`,
  `cube {v,owner}`, `offerBy`, `offerN`, `score {A,B}`, `result`, `to` (match length), `log` (turn log, replayed to
  whoever missed it), `race`, `ro` (roll-out), `t0` (match start), `pips` (show pip counts), `prev` (the finished game,
  so a phone that missed the end still sees it), `col {A,B}` (0 white, 1 black), `inv` (inviter seat while invited).
- The phone whose turn it is writes after each throw, move, undo, offer, answer; the other replays it. In the opening
  roll each phone merges only its own die.
- Local phase values also include watch, replay, rewind, rolling, wait, remote, ai, demo.

## Firebase (project backgammon-fcac7, Spark plan, Firestore in Europe, no backups)
- `fbDb` stores each doc as `{ j: JSON string, t }`; `update` = read-merge-write transaction; `swap` = several docs
  in one transaction.
- Collections: `players/{uid} {name, ck, elo}`, `emails/{uid}` (owner + admin only), `meta/admin {uid}` (first
  account = Quad), `matches/{id} {players, winner, loser, to, score, t, t0}`, `games/{gid}`. Rules: `firestore.rules`.
- Accounts: name + email + 4-digit PIN; Firebase password = `'bg-' + PIN + '-pin'`. Forgotten PIN → Firebase's own
  reset page, where the user types the PIN twice; sign-in therefore also tries PIN+PIN. `docs/reset.html` is unused.
- Elo: computed on every phone from all matches (`ratings` in app_shell), FIBS-style, weighs match length.

## Kept on the phone (localStorage)
`bgEnd:<gid>_<game>:<seat>` end card seen · `bgRo:` roll-out seen · `bgSeen:` turns seen · `bgDec:` decline shown ·
`bgBot:<player>` the Computer's game · `bgBotM:<player>` its finished matches · `bgHome` home as last seen · `newMatch` last match setup · `myChecker` · `railSide` · `skySpin` · `duoSeat` · `mock:*` test store.

## The Computer
`bot` player (home `BOT`), opened with `BG.open({bot: true, …})`, plays on the phone only. Moves and cube from GNU
Backgammon in a worker (`docs/engine/engine.worker.mjs`, section "The Computer's brain"); falls back to the simple
stand-in ("Luca") if the engine fails.
- The race roll-out (`roPlay`, also against a friend) asks the same engine for each play at `expert`, ~3 ms a move;
  `racePlay`, a simple rule that loses ~7× more, only if the engine can't answer. A friends' roll-out is planned whole
  (`planRoll`) before it is written; taking a double mid roll-out plans the rest first (`roAhead`), outside the swap.
- Kept on the phone (game.html section "The Computer's game, kept on this phone"): `botSave(at)` at every quiet moment
  (`start`, `rolled`, `openingResult`, `finishTurn`, `endAi`, `aiOffer`, `takeDouble`, its answer to yours, `gameOver`)
  writes `bgBot:<MYID|local>`; `botOpen` → game in memory, else `botResume` of the kept one, else a new match.
  Mid-turn moves are not kept (the turn restarts with the same dice). Not kept: a double put in ahead, a roll-out
  under way (both start again from the turn's beginning).
- Finished matches: `bgBotM:<player>`, shown on its card via `BG.botMatches()`; never in `MATCHES` (Elo).
- Home reads it through `BG.botGame()` (`botGame`/`matchesWith` in app_shell); the board calls `window.onBotSaved`
  after each save so the orb follows.

## Without a connection
- A few seconds after opening, the page (`/*SW*/` in build_app.py) hands `docs/sw.js` its list of files (`keepAll`): page,
  board, sounds, Firebase's scripts, fonts, the whole engine. A new file the Computer's game needs goes in that list.
  Music is kept only once heard.
- Home: `keepHome` writes `bgHome` (friends, matches, games) at each change, `showKept` shows it (at once if
  `navigator.onLine` is false, else after 4 s) until the server answers (`LIVE`). `offline()` closes everything shared:
  friends' boards, saving the checker, presence.
- Firestore's own disk cache stays off. Its first answers without a server are empty (`fromCache`): never take them for
  real (home would empty, a player would be asked to sign up again and lose their record).

## Deploy
GitHub Pages serves `/docs` from `main` on the public repo AleQuad43/backgammon. `docs/sw.js` is network-first
(saved copy after 4 s without an answer); Firebase's scripts, fonts and `engine/v/` are saved copy first.
Work goes on a branch → PR → merge.
