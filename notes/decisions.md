# Quad's taste and the reasons behind the design

What FEATURES.md doesn't say: how it should feel, what he dislikes, what was rejected and why. Check new UI against it.

## Feel
- Laid-back, soothing, easy on the eyes, so being in the app is a pleasure. Reference: his Bubble to-do app
  (`../to do/app/bubble.html`): Figtree, aurora pools, frosted glass, slow transitions. Its look, not its structure.
- Backgammon's rugged-but-sophisticated material nature: wood, bone, wear, real objects. Any material aspect that can
  be translated into the app should be.
- Middle Eastern touches: the name stays "Backgammon"; his friend calls it shesh besh. Phrases come from five cultures
  (Turkish, Levantine Arabic, Persian, Greek, Hebrew), funny is good ("Yalla, nil'ab", "Tfaddal!").
- Every turning checker shows its thickness (the wall) from every side. He insists.
- Highlights read as a lifted overlay, in the sky's colours: good = pool 1, undo-back = pool 2, warning = dulled pool 3.

## Dislikes
- Bottom tab bars, drill-in/back navigation, many buttons (a button only when clearly the best option).
- Win rate and gammon stats (records are counted in matches won).
- The eight-point star emblem (tacky), though he likes that something rotates.
- Rule variants or choices (Tavla etc.): one fixed ruleset, his Israeli friend's.

- Sounds: our own recordings only, each tied to what is seen at that instant (a checker when it reaches its place, the
  thud when the halves meet); nothing plays without something moving. Music is the exception, and
  stays soft over a board (Quad and Nolf want it there; the board's own sounds come first).
- Dice sliding over to the other player are silent: the hush of the wood was too much for Quad and Nolf. Maybe another
  sound there later.

## Home
- Friends float as checkers, height = Elo. Each Elo line is a water surface: pulled to the "air" side an orb falls
  back faster and faster, past the line "water" slows it and floats it back; sideways is free; collisions only bounce
  when thrown fast. His tuned values: fall 1100, thick 8, buoy 9, bounce 230, float 3, grip 29, resist 2.2; water
  lines and splashes off.
- Elo scale: the board's points in glass (a pale veil and an accent one, swapping sides at each 100), chosen over the
  board's real wooden points at half transparency and over bone outlines on alternate sides. No lines.
- Online glow: a thin green rim, not a halo. His tuned values: reach 4px past the checker's edge, strength 0.60,
  falloff 1.1, breathing 10%, 4.2 s, green hue 155.
- Background: pool 1 = smoothed mean of the orbs; pools 2–3 on a spiral around it, wound by its sideways shift.
- His own checker: bone, tone Tea, rosette face, brass inlay, gently used.

## Opening the app
- The icon stays (6–5 on the marquetry rosette). The loading screen is that icon grown to the screen, so the phone's
  zoom from the icon lands on it; while loading the dice are thrown again and again; then the ring opens onto home.
  Chosen over a rotating rosette and a light running round the mosaic ring. A new icon (closed case, board close-up,
  his checker on the sky) was shown and set aside "for now".

## The board
- Landscape only. Their turn = sky pools 1 and 3 swapped by a half-turn rotation (ease-in-out, 0.5 s). He wants the
  turn change more noticeable: no idea yet.
- Nobody's opening die is thrown for them, the challenger's included: each throws their own on the board, so it can go
  round the finger like every other throw.
- Your own checkers on the board (instead of the classic set): parked, too many conditions.
- Checkers on a point always touch: overlapping when there are many is fine, a gap between two is not. Seen from a little
  in front: the one lower on the screen lies over the one above it, on both sides.
- A metal part on the case must look like a real one (a screwed plate, a hinged tongue), and the shut halves must meet
  with nothing sticking out.

## Rejected — don't propose again
- A coffee-cup ring on the café notes (Nolf: it looked like a button that did nothing). The way off a note is its
  folded corner, chosen over a pencilled X, a tear-off strip and a paper clip.
- Sign-in: PIN only with a club word; anonymous "who are you" (impersonation); Google (popup trouble in iOS PWAs). A
  custom Firebase reset page: the console refused the action URL.
- Spotify inside the app: Spotify's Developer Policy and Widget Terms forbid it in games without written approval.
  Options: a plain link to a playlist, or our own tracks.
- South Park clips or art for chat: copyrighted; an original look in that spirit is fine.
- Rewatching whole past games: not needed.
