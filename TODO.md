# Backgammon — to-do

Last updated 30 November 2026, after the review of FEATURES.md. Gathered from past chats, the notes, FEATURES.md and a search of the code.

## Fixes from the FEATURES.md review
Built and tested on simulated phones (30 November), in pull request 2:
- [x] Double tap takes back one die.
- [x] Closed out on the bar: the turn passes without a throw; a cube already waiting is still offered.
- [x] Doubling during a roll-out; the roll-out pauses until the answer.
- [x] Touch and hold = double speed on roll-outs and missed turns; a tap no longer skips a roll-out.
- [x] A missed roll-out is replayed in full before its result shows.
- [x] The end of a game is always seen before an invitation.
- [x] New match from the end card: a set-up card, then the usual invitation.

Still to do:
- [x] Merge and publish.
- [ ] Try them on two real phones.
- [ ] The invitation problem seen from the end card was not reproduced exactly: check that it is gone.

## Sound effects
- [x] Nolf's recordings cut, levelled and in the game: dice (thrown, one alone, in the hand, gathered), checkers
      (wood, bar, off), the doubling die, the board folded shut.
- [ ] Quad and Nolf listen: does it fit, too loud, too hard? (`VOL` in game.html, `PEAK` in make_sounds.py)
- [ ] Still to record: 4 or 5 more takes of each checker (wood above all: the most heard sound, with one take) and of the
      doubling die; the board opening. Cards: still to decide.
- [ ] Mute switch, FEATURES.md.
- [ ] Run the tests, try on a real iPhone, ship.

## Fixed 2 December
- [x] The published app showed the old sample players (Rafi) when Firebase didn't load: now a "Can't reach your
      friends" screen with Try again, and Firebase's scripts are kept on the phone.
- [x] End of a match between two phones simulated (match to 15): end card, set-up card (length, colour, pip counts),
      invitation on the other phone: all as built.

## Checks on real phones
- [ ] Their double, carried to answer (2 December): feel the distance (2.3 points) and the hold (0.26 s) on a real phone; tune PICK in game.html.
- [ ] A double between two real phones (never checked against the real Firebase).
- [ ] The Computer in airplane mode on a real iPhone: open the app once with a connection, wait half a minute, close it, try.
- [ ] The Computer on a real iPhone, above all the speed at World class.

## Decisions
- [ ] Approve or correct FEATURES.md before any clean-up rewrite (the Computer section is new: 6 December).
- [ ] Early double: confirm that, with a double waiting, you can't roll until you take it back.
- [ ] Turn change on the board: make it more noticeable (idea still missing).
- [ ] Hints for hidden gestures (pinch to give up, flick the dice to end the turn).
- [ ] Home background: leaning sunflower or galaxy.
- [ ] Board moved left or right, the rest on the other side; make the switch smooth.
- [ ] Keep the house doubling rule at one point from winning, or use Crawford with friends too.

## People and upkeep
- [ ] Bring in the other friends (on 28 November it was only Quad and Nolf).
- [ ] Back up the Firebase database (there are no backups).
- [ ] When firestore.rules changes, paste it into the Firebase console.
- [ ] PIN reset: the new PIN has to be typed twice (Firebase's own page).
- [ ] Clean-up rewrite, after FEATURES.md is approved.
      Leftover to remove then: the hold-and-slide code (hold, holdTick, placeSlide, #slide), unused since the double is carried.

## Later features
- [x] Show who is online: a green glow behind a friend's checker while their app is open, and "online" on their card.
- [ ] Open the app to everybody, not only friends (not for now).
- [ ] Pace of play: gentle nudges at day 1 and 3, claim the game at day 7.
- [ ] Gentle notifications: paused by Quad, maybe later. Code written, never live, on local branch `notifications-parked`.
      The local-only `functions/` (with the VAPID private key) is kept outside the repo, in `../backgammon-notifications-local/`.
- [ ] One-tap chat and reactions.
- [ ] Dice calls after a roll (shesh besh, dubara…).
- [ ] Replay speed slider for roll-outs.
- [ ] Stats and move grading.
- [ ] Your own checkers on the board (parked).
- [ ] Choice of boards, "who brings the board", paired checker sets.

## Way later
- [ ] Photograph or film your own physical board with the phone camera and upload it into the app.

## Low priority
- [ ] More music by Nolf (more pieces for home and board; game volume, now 0.3 against 0.5 at home, by ear). When the notifications cog ships, consider moving the
      music switch into its panel.
