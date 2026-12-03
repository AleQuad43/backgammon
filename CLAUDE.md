# Backgammon — start here

Free turn-based backgammon for ~10 friends (no ads, no groups, one Elo). Installable web app on GitHub Pages
(https://alequad43.github.io/backgammon/), Firebase for accounts and shared games. Quad (the owner) designs it; the
friend he tests with is Nolf. This file is the index: read only what the table below sends you to.

## Find before you read
- Never read `design/game.html` (4000 lines) or `design/app_shell.html` whole. Open `notes/code-map.md`, pick the
  section, then `Read` with offset/limit; or `grep -n "function NAME" design/game.html`.
- Search only the sources, by name: `grep -n PATTERN design/game.html design/app_shell.html`. Never `grep -r design/`
  or `docs/`: the build copies every line into 6 more files.
- Generated, never read or edit (400 KB each): `design/app.html`, `design/preview.html`, `design/double-demo.html`,
  `design/over-demo.html`, `docs/index.html`, `design/tests/sim_*.html`, `docs/board/*`, `docs/engine/*`.

## Where to look
| The task touches | Read first |
|---|---|
| any code | `notes/code-map.md` → only the section you need |
| build, shared game doc, sync between phones, Firebase, accounts, deploy, the Computer | `notes/architecture.md` |
| tests, a reported bug, shipping | `notes/testing.md` |
| anything Quad will see or touch (look, gestures, wording, new UI) | `notes/decisions.md` |
| what the app must do | `FEATURES.md` (the agreed spec; grep its heading) |
| what is open | `TODO.md` |
| a "later" feature (boards, pace of play, chat, sounds, music), or the board look / avatars — Quad wants his ideas raised then | `notes/ideas.md` |

## Rules that always hold
- Edit the sources: board → `design/game.html`, home/cards/accounts → `design/app_shell.html`, checker workshop →
  `design/checkers.html`. Then `python3 design/build_app.py` (also rewrites `notes/code-map.md`).
- `build_app.py` patches exact strings of game.html and asserts each matches once. An `AssertionError: (old, n)` means
  you changed a patched line: update the patch, don't work around it.
- Nothing ever plays for a player (no auto moves, no auto throws). Only exceptions: closed out on the bar, and a race
  roll-out both agreed to.
- Soothing, real materials (wood, bone, wear); no tab bar, no drill-in/back, as few buttons as possible.
- Before every ship: the test kit in `notes/testing.md`. For a reported bug, first a scenario that fails, then the fix.
- Ship = build, tests, commit, push (`main` deploys). `firestore.rules` changes must be pasted into the Firebase
  console by Quad.
- The repo is public: no secrets or personal data in any file.

## Keeping this memory lean
- One fact, one place: spec → FEATURES.md · open work → TODO.md · why/taste → decisions.md · how the code works →
  architecture.md · test know-how → testing.md · not-yet-built ideas → ideas.md. This file: rules and routes only,
  under ~70 lines.
- Write the current truth: replace the old line, never append "changed on…" (git keeps history). Terse bullets.
- Name functions and sections, never line numbers (only the generated code map has those).
- A new area of code gets its own marker, `/* ---------- title ---------- */`, so the map shows it.
- Finishing a task includes updating the one note it changed, if the next session would otherwise have to search.
