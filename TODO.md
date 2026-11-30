# Backgammon — to-do

Last updated 30 November 2026, after the review of FEATURES.md. Gathered from past chats, the notes, FEATURES.md and a search of the code.

## Fixes from the FEATURES.md review
- [ ] Invitation: a challenge (rematches too) must not start before it is accepted. Seen on a real phone; first
      reproduce it with a two-phone test (reading the code, every new match is sent as an invitation).
- [ ] Double tap takes back one die, not every move of that checker (it undoes them all now).
- [ ] Closed out on the bar: skip the turn without a throw. A cube already waiting must still be offered.
- [ ] Doubling during a roll-out, for whoever is watching it live (the whole roll-out is now decided and saved at once,
      and the cube is switched off).
- [ ] Roll-out: touch and hold = double speed, and a tap no longer skips it.
- [ ] Missed-turn replays: touch and hold = double speed too.
- [ ] No spoilers after a roll-out: if the next game or match was already started, the roll-out is not replayed, and a
      new invitation skips the old ending altogether.
- [ ] Everyone always sees the end of a game before an invitation.
- [ ] New match from the end card: very much like the regular invitation (points, Pip counts, colour). The invitation
      problem was seen starting from the end card.
- [ ] A roll-out double pauses the roll-out until it is answered, then it goes on.

## Sound effects
- [ ] Set up the recording together: phone or computer microphone (guided).
- [ ] Record our own sounds: dice, checkers, board, cube. Cards: still to decide. One long recording is fine, to be cut
      into single sounds afterwards.
- [ ] Cut and level the recordings, several takes per sound.
- [ ] Build the sound player and connect it to the game, replays included.
- [ ] iPhone: play over other music, stay quiet on silent.
- [ ] Mute switch, offline copy, FEATURES.md.
- [ ] Run the tests, try on a real iPhone, ship.

## Checks on real phones
- [ ] A double between two real phones (never checked against the real Firebase).
- [ ] The Computer on a real iPhone, above all the speed at World class.

## Decisions
- [ ] Approve or correct FEATURES.md before any clean-up rewrite. The Computer opponent is missing from it.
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

## Later features
- [ ] Show who is online.
- [ ] Open the app to everybody, not only friends (not for now).
- [ ] Pace of play: gentle nudges at day 1 and 3, claim the game at day 7.
- [ ] Gentle notifications.
- [ ] One-tap chat and reactions.
- [ ] Dice calls after a roll (shesh besh, dubara…).
- [ ] Replay speed slider for roll-outs.
- [ ] Stats and move grading.
- [ ] Your own checkers on the board (parked).
- [ ] Choice of boards, "who brings the board", paired checker sets.

## Way later
- [ ] Photograph or film your own physical board with the phone camera and upload it into the app.

## Low priority
- [ ] Music. A Spotify playlist can't be built into a game under Spotify's terms, so: a link to the playlist, or our
      own tracks in the app (not decided).
