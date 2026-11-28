"""Puts GNU Backgammon (the gnubg-web build) into docs/engine/, where the app loads it for the Computer.

    python3 design/copy_engine.py <gnubg-web checkout>

The checkout is https://github.com/TomMHarris/backgammon (GPL v3 or later). Only its prebuilt files are used: the engine
(engine/dist: gnubg.mjs + gnubg.wasm), gnubg's data files (engine/data: neural net, bearoff databases, match equity
tables) and the Web Worker that runs it (web/public/engine/engine.worker.mjs). Like that project's copy-engine.mjs,
every engine and data file gets a name that starts with its SHA-256, and manifest.json lists them, so phones keep them
for good and fetch them again only when they change. The data files are checked against engine/data/SHA256SUMS."""
import hashlib, json, pathlib, shutil, sys

src = pathlib.Path(sys.argv[1]).resolve()
out = pathlib.Path(__file__).resolve().parent.parent / 'docs' / 'engine'
ver = out / 'v'
shutil.rmtree(ver, ignore_errors=True)
ver.mkdir(parents=True)

sums = {}
for line in (src / 'engine/data/SHA256SUMS').read_text().splitlines():
    h, name = line.split()
    sums[name] = h


def hashed(path, name):
    data = path.read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    base = name.split('/')[-1]
    if base in sums:
        assert sums[base] == sha, 'checksum mismatch for ' + name
    f = sha[:12] + '-' + name.replace('/', '_')
    (ver / f).write_bytes(data)
    return {'url': 'v/' + f, 'size': len(data), 'sha256': sha}


mets = sorted(p.name for p in (src / 'engine/data/met').iterdir() if p.suffix in ('.xml', '.dtd'))
data = ['gnubg.wd', 'gnubg_os0.bd', 'gnubg_ts0.bd'] + ['met/' + m for m in mets]
manifest = {
    'module': hashed(src / 'engine/dist/gnubg.mjs', 'gnubg.mjs')['url'],
    'wasm': hashed(src / 'engine/dist/gnubg.wasm', 'gnubg.wasm')['url'],
    'files': [dict(path=f, **hashed(src / 'engine/data' / f, f)) for f in data],
}
(out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
shutil.copy(src / 'web/public/engine/engine.worker.mjs', out / 'engine.worker.mjs')
shutil.copy(src / 'LICENSE', out / 'LICENSE.txt')
total = sum(f['size'] for f in manifest['files']) + (ver / manifest['wasm'][2:]).stat().st_size
print('docs/engine: %d files, %.1f MB' % (len(data) + 2, total / 1e6))
