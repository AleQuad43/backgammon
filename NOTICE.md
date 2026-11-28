# Backgammon — licence

Copyright (C) 2026 the authors of https://github.com/AleQuad43/backgammon

This program is free software: you can redistribute it and/or modify it under the terms of the GNU General Public
License as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later
version. It is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied
warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See [LICENSE](LICENSE) for the full text.

## What else is inside

- **GNU Backgammon** (gnubg 1.08.003), the Computer's engine, in `docs/engine/`: compiled to WebAssembly by the
  gnubg-web project, https://github.com/TomMHarris/backgammon (commit `bff3a6a`), GPL v3 or later. Its source, the
  patches and the build are there; GNU Backgammon itself is at https://www.gnu.org/software/gnubg/.
  `design/copy_engine.py` copies the prebuilt files in.
- **Firebase** (accounts and shared games) is loaded from Google's servers and is not part of this repository.
