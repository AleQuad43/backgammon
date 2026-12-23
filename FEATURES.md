# Backgammon — the features we keep

The list for the clean-up: everything Quad has asked for across our chats, gathered from the notes Claude kept. If it's
not on this list, it goes (or comes back only when asked for). Strike out or correct anything that's wrong before the
rewrite starts.

## The idea
- Free backgammon for about ten friends. No ads, nobody pays, no groups: everyone plays everyone, one Elo ranking.
- Turn-based. You can open any game and watch live while the other player moves. No pushy notifications.
- Laid-back, soothing, easy on the eyes. Real materials: wood, bone, wear. Middle Eastern touches (shesh besh).
- Installable web app (GitHub Pages), Firebase for accounts and shared games.

## Accounts
- Name, email and a 4-digit PIN. Forgot it: Firebase's reset email (new PIN typed twice).
- The first account (Quad) is admin and sees everyone's email.

## Home
- No tab bar, no drill-in/back navigation.
- Friends as floating checkers (orbs); height = Elo. Pull them around: water/air physics (Quad's tuned values).
- The Elo scale: at every 100, two of the board's points lying on their side, one from each edge, tips at that height.
- Sky follows the time of day (aurora pools, Bubble app feel).
- Your-turn signal: that friend's checker slowly flips with a lit edge.

## Your checker (avatar)
- The checker workshop is the avatar picker: material (wood, marble, bone, bakelite) × tone × face × inlay × age/wear.
- A turning checker always shows its thickness (the wall), from every side.
- Your name, as friends see it, is written under the checker there: tap it to change it (up to 20 letters, never empty).

## A friend's card
- Their checker, name, Elo and rank ("2nd of 5").
- Your record together in matches won (no win rate, no gammon stats).
- The match in progress as a small real board; tap it to play.
- Past matches as green/red tiles: score, "to N", start–end day and time.
- No match on: set one up here (below).
- Your own card: same layout, plus sign out.

## The Computer
- Always on home among the friends, to play alone. Its card: the same as a friend's, plus how strongly it plays (six
  levels, from GNU Backgammon); no rank, its Elo stays 1500 and its matches never count for anyone's Elo.
- No invitation: Play starts the match at once, with the opening roll.
- Its game is never lost: going home, opening a friend's game, closing the app or restarting the phone, it waits on
  this phone exactly where it was (board, score, cube, level, colours, a double of its waiting). A turn you had not
  handed over comes back as it began, with the same dice; its own turn goes on with its dice. One game at a time.
- On home: its orb says "your move" while a game is on; its card shows the match as a small board, and past matches
  as tiles. It never counts among the games waiting for you.
- Kept on the phone only (not shared, not on your other devices).
- Playable without a connection, at full strength, once the app has been opened and signed in with one. Home then says
  so and shows everyone as last seen; friends' games can be looked at on their card, not opened, and nothing can be
  changed or sent until the connection is back.

## Starting a match (the invitation)
- On the friend's card: points to win on a sliding selector (1, 3, 5, 7, 9, 11, 15), Pip counts on/off, your colour
  (white or black: the two checkers turning like coins on a strip of wood), then Play. Last choices remembered.
- Starting the match throws nothing for you: you throw your opening die yourself on the board (round your finger like
  any throw), before or after the friend accepts.
- The friend gets an invitation card (café note, a greeting from one of five backgammon cultures): who, how long, the two
  checkers. They may swap the colours once, then accept. After that the colours stay for the whole match.
- Every new match goes through the invitation, rematches too: no game starts until the friend accepts.
- Both phones show each player in their own colour.

## The board
- Landscape. Wooden board, rail on one side (switchable), score on the sky, names and avatars, match length.
- Board sky follows the real time of day; turn change = the pools rotate half a turn.
- Dice: tap or flick to throw, real physics, result obvious. Hold a finger on the board and the dice
  circle it, rattling as they knock together at a sharp turn; let go to throw them from there.
- Moves: tap a checker = higher die first (tap the dice to swap order); drag lights up only reachable points; next-door
  points warn and snap to the good one. Highlights in sky colours, lifted above the board.
- Undo: drag a moved checker back, or double tap it. A double tap takes back one die at a time, also when one checker
  used both. No Undo/Done buttons.
- End your turn: flick the dice toward the other player.
- Nothing ever plays for a player: no automatic moves (even with only one way to play), and each player throws their
  own dice and moves their own checkers. A throw with no move says so and the turn passes. Turns alternate one for one.
- Two exceptions. Closed out (on the bar with all six entry points held by two or more checkers): no throw, the turn
  passes. And the race roll-out, agreed by both.
- Race roll-out: when it's a pure race, both may agree to roll it out automatically. Each play is GNU Backgammon's
  best (Expert), for both players.
  - Whoever is watching it as it happens may put the cube in at any moment; it is offered when their turn comes. The
    roll-out pauses until the other answers, then goes on.
  - Whoever wasn't watching sees the complete roll-out later, as a replay, with no doubling.
  - Pace: the dice, one second, checkers half a second apart, about a second and a half before the next throw. Touch and
    hold the screen to play it at double speed. A tap does not skip it.
- Missed turns replay move by move with a short caption, then a summary. Tap to skip; touch and hold for double speed.
- "See their move again" on the rail plays their last turn once more: on your turn, and while their double waits for
  your answer (once the die has landed). Nothing is saved; a tap ends it.

## Doubling and giving up
- Drag the cube from the rail onto the board to offer (it turns over, ×2).
- The cube can go onto the board at any time, also during their turn or after your own throw: it waits on your side and
  goes in by itself when your turn comes, even if your phone is closed.
- Until the other player has answered, you can always take your double back: drag it off the board, or tap it twice.
- Receiving: the sky turns to you at once; a second later the die drifts slowly (under 3 s) from the rail onto the bar in the middle of the board. Nothing answers it until it has landed. Then pick it up: Pass comes out on the left, Take on the right; carry it about two points to one side, hold until the line under the word fills (a quarter of a second), let go. Short of that it slides back onto the bar. A tap, a flick or a touch elsewhere never answers. Same for the Computer's doubles.
- Give up the match: pinch the board shut with two fingers; only then it asks "Give up the match?". The lid covers
  the other half edge to edge, and a brass clasp comes down on it.

## Rules (the Israeli friend's)
- Single 1, gammon (mars) 2, backgammon 3.
- No doubling while either player is one point from winning. Cube up to 64.
- Last game's winner starts the next game; opening roll only for a match's first game.

## End of a game / match
- Café-note card with a phrase from one of five cultures (Turkish, Levantine Arabic, Persian, Greek, Hebrew), both
  players' checkers spinning on the paper.
- Every note (end card, set-up card, invitation) has its top right corner folded over: the way off it, back home.
  Tap it, or pull it down and left: the note peels over and is taken off the table. A short pull falls back. Opening
  the board again brings the note back (the invitation still waiting); "Not now" alone turns an invitation down.
- A finished game stays finished; a phone that missed the end sees it before the next game. No spoilers: home and Elo
  hold the result back until you've seen it. After a roll-out, you see the whole roll-out before anything shows how it
  ended, even if the next game or match has already been started.
- Everyone always sees the end of a game before anything new, an invitation included.
- Setting up the next match from the end card works very much like the regular invitation (points, Pip counts, your
  colour), and the friend gets the same invitation card.
- Match end: saved once; Elo (FIBS-style, weighs match length) updates for everyone.

## Later (agreed, not built)
- Board personalization ("who brings the board"), paired checker sets.
- Pace of play: gentle nudges at day 1 and 3, claim the game at day 7. Notifications (gentle).
- One-tap chat / reactions. Dice calls after a roll (shesh besh, dubara…).
- Replay speed slider for roll-outs. Stats and move grading.
- Sound effects, recorded by us.
- Showing who is online.
- Open to everybody, not only friends (not for now).
- Way later: photograph or film your own physical board and upload it into the app.
- Music: Nolf's guitar. Behind the home screen one piece, quiet, going on where it stopped; behind a board one of two
  other pieces, at random each time a board opens, softer still (when it ends, again one at random). The two fade
  across. A small note, top right of the home, turns all music off (the phone remembers).

## Test kit (stays)
- design/tests: two-phone scenarios, whole-match simulator, end-of-game and fixes pages, static check. Run before
  every ship.
