"""iPhone launch images (what iOS shows between the tap on the icon and the page's first paint): photographs of the
loading screen's first frame (design/splash.html?shot), one per iPhone screen size, into ../docs/launch. Since the
picture is the page's own first frame, the launch image and the page that follows are the same picture.
Needs Google Chrome. Run after changing splash.html or the icon:  python3 design/make_launch.py
build_app.py reads DEVICES to write the matching <link rel="apple-touch-startup-image"> tags. Adding the app to the
home screen again picks up new images (iOS keeps the ones it had)."""
import base64, json, os, pathlib, shutil, socket, struct, subprocess, tempfile, time, urllib.request

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parent / 'docs' / 'launch'
# iPhone screens: CSS width, height, pixel ratio (portrait; the app opens on home, which is upright)
DEVICES = [(320, 568, 2), (375, 667, 2), (414, 736, 3), (375, 812, 3), (414, 896, 2), (414, 896, 3), (390, 844, 3),
           (428, 926, 3), (393, 852, 3), (430, 932, 3), (402, 874, 3), (440, 956, 3), (420, 912, 3)]


def name(w, h, d):
    return 'launch-%dx%d.jpg' % (w * d, h * d)


def tags():
    return ''.join('<link rel="apple-touch-startup-image" href="launch/%s" media="(device-width: %dpx) and (device-height: %dpx) '
                   'and (-webkit-device-pixel-ratio: %d) and (orientation: portrait)">\n' % (name(w, h, d), w, h, d) for w, h, d in DEVICES)


class WS:
    def __init__(self, wsurl):
        host, path = wsurl[len('ws://'):].split('/', 1)
        h, p = host.split(':')
        self.s = socket.create_connection((h, int(p)))
        key = base64.b64encode(os.urandom(16)).decode()
        self.s.sendall(('GET /%s HTTP/1.1\r\nHost: %s\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n' % (path, host, key)).encode())
        buf = b''
        while b'\r\n\r\n' not in buf:
            buf += self.s.recv(4096)
        self.rest, self.n = buf.split(b'\r\n\r\n', 1)[1], 0

    def _recv(self, n):
        while len(self.rest) < n:
            self.rest += self.s.recv(1 << 20)
        out, self.rest = self.rest[:n], self.rest[n:]
        return out

    def send(self, obj):
        data = json.dumps(obj).encode()
        hdr, ln = bytes([0x81]), len(data)
        if ln < 126: hdr += bytes([0x80 | ln])
        elif ln < 65536: hdr += bytes([0x80 | 126]) + struct.pack('>H', ln)
        else: hdr += bytes([0x80 | 127]) + struct.pack('>Q', ln)
        mask = os.urandom(4)
        self.s.sendall(hdr + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def recv(self):
        msg = b''
        while True:
            b0, b1 = self._recv(2)
            ln = b1 & 0x7f
            if ln == 126: ln = struct.unpack('>H', self._recv(2))[0]
            elif ln == 127: ln = struct.unpack('>Q', self._recv(8))[0]
            msg += self._recv(ln)
            if b0 & 0x80: return json.loads(msg)

    def call(self, method, **params):
        self.n += 1
        self.send({'id': self.n, 'method': method, 'params': params})
        while True:
            r = self.recv()
            if r.get('id') == self.n: return r


def main():
    chrome, port = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', int(os.environ.get('CDP_PORT', 9341))
    prof = tempfile.mkdtemp(prefix='bglaunch')
    proc = subprocess.Popen([chrome, '--headless=new', '--remote-debugging-port=%d' % port, '--user-data-dir=' + prof,
                             '--no-first-run', '--hide-scrollbars', 'about:blank'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                page = [t for t in json.loads(urllib.request.urlopen('http://127.0.0.1:%d/json' % port).read()) if t['type'] == 'page'][0]
                break
            except Exception:
                time.sleep(0.2)
        ws = WS(page['webSocketDebuggerUrl'])
        ws.call('Page.enable')
        if OUT.exists(): shutil.rmtree(OUT)
        OUT.mkdir(parents=True)
        for w, h, d in DEVICES:
            ws.call('Emulation.setDeviceMetricsOverride', width=w, height=h, deviceScaleFactor=d, mobile=True, screenWidth=w, screenHeight=h)
            ws.call('Page.navigate', url=(HERE / 'splash.html').as_uri() + '?shot')
            time.sleep(1.0)
            shot = ws.call('Page.captureScreenshot', format='jpeg', quality=88)['result']['data']
            (OUT / name(w, h, d)).write_bytes(base64.b64decode(shot))
            print(name(w, h, d))
    finally:
        proc.terminate()
        try: proc.wait(5)
        except Exception: proc.kill()
        shutil.rmtree(prof, ignore_errors=True)


if __name__ == '__main__':
    main()
