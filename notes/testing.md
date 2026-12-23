# Tests (design/tests) — run before every ship

Why it matters: fixes that broke other things cost Quad trust and time, and he can't easily test two phones himself.
A data-only check is not a bug check: the screen must be checked too.

## Order
1. `python3 design/build_app.py && python3 design/tests/make_sim.py && python3 design/tests/make_cloud.py`
2. Design server on 8771: `python3 -m http.server 8771 --directory design` (check nobody else is already serving it;
   another session may be working in this folder — then use a git worktree and `BASE=http://localhost:<port>/`).
3. `python3 design/tests/test_static.py` — no name declared twice with `var` (that once blanked the dice); opening die
   belongs to whoever starts.
4. `python3 design/tests/run_headless.py "tests/fixes.html"` and `"tests/end_of_game.html"`.
5. `python3 design/tests/scenarios.py [NAME …]` — real-phone scenarios (list with one-line docs in
   `notes/code-map.md`). Failures screenshot to `design/tests/shots/`. `APP=tests/sim_live.html` runs another build.
6. Simulated matches: `run_headless.py "tests/simulate.html?games=10"`, and again with `&echo` (store behaves like
   Firebase). Check the "played N games" line, not just 0 fails.
7. `python3 design/tests/offline.py` — the app without a connection (own server, real service worker and engine).
Run long ones under `caffeinate -is` and ask Quad to keep the lid open: a sleeping Mac ends runs early with 0 fails.

## What each piece is
- `simulate.html` — two phones (frames, `?mock`) play whole matches with random choices; every turn checked against an
  independent rules engine, phones agreeing with the shared game, stalls, script errors. Options `?rules`, `?bot`,
  `?reduce`, `?app=` (older build), `?echo`.
- `fixes.html` — exact scenarios for past bugs (numbered tests); `end_of_game.html` — end-of-match flow;
  `computer.html`, `engine.html` — the Computer.
- `make_sim.py` → `sim_app.html`: app + `window.__T` (the board's functions and state) + `?speed=4`;
  `window.__screen()` checks what is drawn (30 checkers at their points, dice on the board, cube tappable, no leftover
  overlay). `make_cloud.py` → `sim_cloud.html`: deployed page with `fake_firebase.js` (sign in with `?as=<uid>`).
- `phones.py` — each phone its own headless Chrome tab: phone-sized, turn upright/sideways, background, reload, shots.

- Sounds: scenarios `dice_sounds` and `board_sounds` record what is really played (`HEAR`) and where things are on screen at
  that moment.

## Traps
- Background tabs and hidden windows are throttled: separate windows + disable-backgrounding flags. The Browser pane is
  often hidden, so use `run_headless.py`, not the pane, for timing.
- Frames scrolled out of view stop drawing; headless draws ~10 fps, so give checkers time to arrive.
- Two runs at once (another chat's too) need their own ports: `CDP_PORT` for run_headless, `PHONES_PORT` for scenarios,
  and their own server (`BASE`). On a shared port they drive one page, or one closes the other's Chrome.
- `scenarios.py` closes its windows after each scenario; left open they made later scenarios fail at random.
- Every failure is real until proven otherwise (a long-ignored "already there" failure was a live bug).
