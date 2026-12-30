"""Host checks of the real LAN controller and Android native slot/CPU policy."""
import base64
import hashlib
from pathlib import Path
import re
import shutil
import socket
import struct
import time
import statistics
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / 'android/app/src/main/java/com/nx/android/game'
ANDROID = ROOT / 'nxnative/dm/android'
HOST = ROOT / 'nxnative/dm/host'


class NativePolicy(unittest.TestCase):
    def test_remote_player_two_and_single_prime_policy(self):
        cc = shutil.which('cc')
        if not cc:
            self.skipTest('C compiler required')
        with tempfile.TemporaryDirectory() as tmp:
            src, exe = Path(tmp)/'test.c', Path(tmp)/'test'
            src.write_text(r'''
#include <assert.h>
#include "remote_pad_slot.h"
#include "replay_cpu_mask.h"
int main(void) {
    pad_slots s = {0}; int lan = 1, a = 2, b = 3;
    assert(remote_pad_claim(&s, &lan));
    assert(pad_slot_of(&s, &lan) == 1 && (pad_slot_mask(&s) | 1) == 3);
    assert(pad_slot_take(&s, &a, "pad") == 0);
    assert(pad_slot_take(&s, &b, "other") == 2);
    assert(remote_pad_release(&s, &lan));
    assert(pad_slot_of(&s, &a) == 0 && pad_slot_of(&s, &b) == 2);
    assert(!remote_pad_release(&s, &lan));
    int c = 4;
    assert(pad_slot_take(&s, &c, "third") == 1);
    assert(!remote_pad_claim(&s, &lan));
    assert(pad_slot_of(&s, &c) == 1);
    const long exynos[] = {1950,1950,1950,1950,2600,2600,2600,2900,2900,3200};
    assert(replay_cpu_mask(exynos, 10, 3) == 0x3f0u);
    assert(replay_cpu_mask(exynos, 10, 1) == 0x200u);
    assert(replay_cpu_mask(exynos, 10, 0) == 0x3ffu);
    const long dual[] = {1900,1900,2600,2600,3200,3200};
    assert(replay_cpu_mask(dual, 6, 3) == 0x30u);
    const long homogeneous[] = {2000,2000,2000};
    assert(replay_cpu_mask(homogeneous, 3, 3) == 0);
    return 0;
}
''')
            subprocess.run([cc, '-std=c11', '-Wall', '-Wextra', '-Werror', '-Wno-unused-function',
                            '-I'+str(ANDROID), '-I'+str(HOST), str(src), '-o', str(exe)], check=True)
            subprocess.run([str(exe)], check=True)


    def test_native_remote_publish_and_release(self):
        cc = shutil.which('cc')
        if not cc:
            self.skipTest('C compiler required')
        core = (ANDROID/'front_android.c').read_text(encoding="utf-8")
        start = core.index('int dm_front_lan_pad(')
        end = core.index('int dm_front_pointers(', start)
        impl = core[start:end]
        preamble = r"""
#include <assert.h>
#include <stdatomic.h>
#include <pthread.h>
#include "remote_pad_slot.h"
#include "stick_axis.h"
static pad_slots g_slots;
static int g_remote_pad_owner[2];
static int64_t mono_ns(void) { return 1; }
void dm_lan_motion(int p,int live,const float *a,const float *g,int64_t t) {
    (void)p; (void)live; (void)a; (void)g; (void)t;
}
static pthread_mutex_t g_slot_mu = PTHREAD_MUTEX_INITIALIZER;
static _Atomic int g_bg, g_menu, g_tx_on;
static uint32_t mask;
static int player, lx2, ly2, rx2, ry2;
static uint64_t buttons2;
void dm_pad_set_player(int p, uint64_t b, int32_t lx, int32_t ly, int32_t rx, int32_t ry) {
    player=p; buttons2=b; lx2=lx; ly2=ly; rx2=rx; ry2=ry;
}
void dm_pad_players(uint32_t m) { mask=m; }
"""
        main = r"""
int main(void) {
    assert(dm_front_remote_pad(1, 0x10001, 32767, 0, 0, -32767));
    assert(player==1 && mask==3 && buttons2==1 && lx2==32767 && ry2==-32767);
    assert(dm_front_lan_pad(0,1,2,0,0,0,0));
    assert(player==0 && mask==3 && buttons2==2);
    assert(g_slots.owner[1] && g_slots.owner[0]!=g_slots.owner[1]);
    assert(!dm_front_lan_pad(2,1,0,0,0,0,0));
    assert(dm_front_lan_pad(0,0,0,0,0,0,0));
    assert(mask==3 && g_slots.owner[1]);
    int p1=1, p2=2;
    assert(pad_slot_take(&g_slots,&p1,"physical 1")==0);
    atomic_store(&g_menu,1);
    assert(dm_front_remote_pad(1, 1,32767,0,0,0));
    assert(player==1 && !buttons2 && !lx2 && !ly2 && !rx2 && !ry2);
    atomic_store(&g_menu,0);
    assert(dm_front_remote_pad(0,0,0,0,0,0));
    assert(mask==1 && pad_slot_of(&g_slots,&p1)==0);
    assert(pad_slot_take(&g_slots,&p2,"physical 2")==1);
    assert(!dm_front_remote_pad(1, 1,0,0,0,0));
    assert(pad_slot_of(&g_slots,&p2)==1);
    return 0;
}
"""
        with tempfile.TemporaryDirectory() as tmp:
            src, exe = Path(tmp)/'test.c', Path(tmp)/'test'
            src.write_text(preamble + impl + main)
            subprocess.run([cc, '-std=c11', '-Wall', '-Wextra', '-Werror', '-Wno-unused-function',
                            '-I'+str(ANDROID), '-I'+str(HOST), str(src), '-o', str(exe), '-pthread', '-lm'], check=True)
            subprocess.run([str(exe)], check=True)


def read_headers(sock):
    data = bytearray()
    while not data.endswith(b'\r\n\r\n'):
        b = sock.recv(1)
        if not b:
            break
        data.extend(b)
    return bytes(data)


def send_frame(sock, packet, opcode=2, masked=True):
    mask = b'\x01\x02\x03\x04'
    header = bytes([0x80 | opcode, (0x80 if masked else 0) | len(packet)])
    sock.sendall(header + (mask + bytes(b ^ mask[i % 4] for i, b in enumerate(packet)) if masked else packet))


class LanController(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        java = shutil.which('java')
        javac = shutil.which('javac')
        if not java or subprocess.run([java, '-version'], capture_output=True).returncode:
            raise unittest.SkipTest('JDK required')
        if javac and subprocess.run([javac, '-version'], capture_output=True).returncode:
            javac = None
        if not javac and subprocess.run([java, '-m', 'jdk.compiler/com.sun.tools.javac.Main', '-version'], capture_output=True).returncode:
            raise unittest.SkipTest('Java compiler required')
        cls.tmp = tempfile.TemporaryDirectory()
        target = Path(cls.tmp.name)
        harness = target / 'Harness.java'
        harness.write_text('''
import com.nx.android.game.RemotePadServer;
import java.net.*;
import java.nio.charset.StandardCharsets;
public class Harness {
  public static void main(String[] args) throws Exception {
    try (RemotePadServer s = RemotePadServer.open(InetAddress.getLoopbackAddress(),
            "<html>Pad</html>".getBytes(StandardCharsets.UTF_8),
            (connected, buttons, lx, ly, rx, ry) -> {
              System.out.println("STATE "+connected+" "+buttons+" "+lx+" "+ly+" "+rx+" "+ry);
              return true;
            })) {
      System.out.println("URL "+s.url());
      System.in.read();
    }
  }
}
''')
        compiler = [javac] if javac else [java, '-m', 'jdk.compiler/com.sun.tools.javac.Main']
        subprocess.run(compiler + (['--release', '17'] if javac else ['-source', '17', '-target', '17', '-Xlint:-options']) + ['-d', str(target), str(GAME/'RemotePadServer.java'), str(harness)], check=True)
        cls.java, cls.target = java, target

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        self.p = subprocess.Popen([self.java, '-cp', str(self.target), 'Harness'],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        url_line = self.p.stdout.readline().strip()
        self.assertTrue(url_line.startswith('URL '), url_line)
        from urllib.parse import urlparse
        self.url = urlparse(url_line[4:])
        self.origin = f'http://{self.url.netloc}'
        self.host, self.port = self.url.hostname, self.url.port

    def tearDown(self):
        self.p.stdin.close()
        self.p.wait(timeout=5)
        self.p.stdout.close()

    def connect(self, path=None, origin=None, good=True):
        s = socket.create_connection((self.host, self.port), timeout=3)
        key = base64.b64encode(bytes(range(16))).decode()
        req = (f'GET {path or self.url.path + "/ws"} HTTP/1.1\r\n'
               f'Host: {self.url.netloc}\r\nOrigin: {origin or self.origin}\r\n'
               f'Upgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Version: 13\r\n'
               f'Sec-WebSocket-Key: {key}\r\n\r\n')
        s.sendall(req.encode())
        res = read_headers(s)
        if good:
            self.assertIn(b'101 Switching Protocols', res)
            accept = base64.b64encode(hashlib.sha1((key+'258EAFA5-E914-47DA-95CA-C5AB0DC85B11').encode()).digest())
            self.assertIn(accept, res)
            self.assertEqual(self.p.stdout.readline().strip(), 'STATE true 0 0 0 0 0')
        else:
            self.assertNotIn(b'101 Switching Protocols', res)
        return s

    def test_authorized_page_and_origin(self):
        with socket.create_connection((self.host, self.port), timeout=3) as s:
            s.sendall(f'GET {self.url.path} HTTP/1.1\r\nHost: {self.url.netloc}\r\n\r\n'.encode())
            self.assertIn(b'200 OK', read_headers(s))
            self.assertIn(b'<html>Pad</html>', s.recv(4096))
        with self.connect(path='/wrong/ws', good=False):
            pass
        with self.connect(origin='http://other.example', good=False):
            pass
        with self.connect() as s:
            send_frame(s, b'', opcode=8)
        self.assertEqual(self.p.stdout.readline().strip(), 'STATE false 0 0 0 0 0')

    def test_buttons_axes_and_watchdog_release(self):
        with self.connect() as s:
            send_frame(s, struct.pack('<Hhhhh', 0x8101, 32767, -32767, 1234, -20))
            self.assertEqual(self.p.stdout.readline().strip(), 'STATE true 33025 32767 -32767 1234 -20')
            send_frame(s, struct.pack('<Hhhhh', 0, 0, 0, 0, 0))
            self.assertEqual(self.p.stdout.readline().strip(), 'STATE true 0 0 0 0 0')
            send_frame(s, struct.pack('<Hhhhh', 4, 0, 0, 0, 0))
            self.assertEqual(self.p.stdout.readline().strip(), 'STATE true 4 0 0 0 0')
            self.assertEqual(self.p.stdout.readline().strip(), 'STATE false 0 0 0 0 0')
        with self.connect() as s:
            send_frame(s, b'', opcode=8)
        self.assertEqual(self.p.stdout.readline().strip(), 'STATE false 0 0 0 0 0')

    def test_reject_unmasked_frame_and_release(self):
        with self.connect() as s:
            send_frame(s, b'\x00'*10, masked=False)
            self.assertEqual(self.p.stdout.readline().strip(), 'STATE false 0 0 0 0 0')


    def test_loopback_input_burst(self):
        samples=[]
        with self.connect() as s:
            s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            for i in range(100):
                packet=struct.pack('<Hhhhh', i & 1, 0, 0, 0, 0)
                before=time.perf_counter_ns()
                send_frame(s, packet)
                self.assertEqual(self.p.stdout.readline().strip(), f'STATE true {i & 1} 0 0 0 0')
                samples.append((time.perf_counter_ns()-before)/1e6)
        self.assertEqual(self.p.stdout.readline().strip(), 'STATE false 0 0 0 0 0')
        ordered=sorted(samples)
        print(f'Loopback send-to-JVM-callback witness (100 packets, ms; not device latency): median={statistics.median(samples):.3f}, p95={ordered[94]:.3f}, max={ordered[-1]:.3f}', flush=True)

    def test_browser_wire_bytes(self):
        node = shutil.which('node')
        if not node:
            self.skipTest('Node.js required for browser protocol simulation')
        page = (ROOT/'android/app/src/main/assets/remote_pad.html').read_text(encoding="utf-8")
        script = re.search(r'<script>(.*?)</script>', page, re.S).group(1)
        runner = r"""
const vm = require('vm'), assert = require('assert');
const sent = [];
const item = (dataset={}) => ({dataset, classList:{add(){},remove(){}},
  setPointerCapture(){}, firstElementChild:{style:{}},
  getBoundingClientRect(){return {left:0,top:0,width:100,height:100};}});
const button = item({bit:'0'}), stick = item({stick:'0'}), connect = item(), status = item();
const context = {location:{host:'127.0.0.1:8765',pathname:'/secret'},
  document:{querySelector:s=>s==='#connect'?connect:status,
    querySelectorAll:s=>s==='[data-bit]'?[button]:s==='[data-stick]'?[stick]:[],
    addEventListener(){}},
  window:{addEventListener(){}}, setInterval(){},
  WebSocket:class {static OPEN=1;constructor(url){assert.equal(url,'ws://127.0.0.1:8765/secret/ws');this.readyState=1;this.bufferedAmount=0;context.socket=this;}
    send(packet){sent.push(Buffer.from(new Uint8Array(packet)).toString('hex'));}
    close(){this.readyState=3;}},
  Int16Array, ArrayBuffer, DataView, Math};
vm.createContext(context);
vm.runInContext(require('fs').readFileSync(process.argv[1],'utf8'),context);
connect.onclick();context.socket.onopen();
const e = {pointerId:1,preventDefault(){},clientX:86,clientY:50};
button.onpointerdown(e);stick.onpointerdown({...e,pointerId:2});button.onpointerup(e);stick.onpointerup({...e,pointerId:2});
console.log(JSON.stringify(sent));
"""
        import json
        with tempfile.TemporaryDirectory() as tmp:
            js = Path(tmp)/'pad.js'
            js.write_text(script, encoding='utf-8')
            lines = json.loads(subprocess.check_output([node, '-e', runner, str(js)], text=True, encoding='utf-8'))
        self.assertEqual(lines[-5:], [
            '00000000000000000000', '01000000000000000000',
            '0100ff7f000000000000', '0000ff7f000000000000',
            '00000000000000000000'])
        with self.connect() as s:
            for line in lines[-4:]:
                send_frame(s, bytes.fromhex(line))
                want = struct.unpack('<Hhhhh', bytes.fromhex(line))
                self.assertEqual(self.p.stdout.readline().strip(), 'STATE true ' + ' '.join(map(str, want)))
        self.assertEqual(self.p.stdout.readline().strip(), 'STATE false 0 0 0 0 0')


if __name__ == '__main__':
    unittest.main()
