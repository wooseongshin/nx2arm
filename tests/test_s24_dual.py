"""Two real TLS sockets, the production motion filter and browser calibration."""
import shutil
import socket
import ssl
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path
from test_s24_remote_pad import ROOT, GAME, HOST, send_frame, read_headers

class Dual(unittest.TestCase):
    def test_independent_tracks(self):
        if not shutil.which("cc"):
            self.skipTest("C compiler required")
        s=(HOST/"hle_hid.c").read_text(encoding='utf-8')
        code=s[s.index("typedef struct { int64_t delta_ns, sampling; float acc"):s.index("// SixAxisSensorHandle: byte")]
        with tempfile.TemporaryDirectory() as d:
            exe=Path(d)/"tracks"
            src=r"""
#include <math.h>
#include <stdint.h>
#include <string.h>
#include <stdatomic.h>
#include <pthread.h>
#include <assert.h>
#define SHAKE_HZ 6.0
static _Atomic uint64_t g_shake_t0,g_shake_end;
static uint64_t now=1000000000;
static uint64_t guest_ns(void){return now;}
""" + code + r"""
int main(void){
    float a[]={0,0,-1}, g[]={0,0,1}, b[]={1,0,0}, h[]={0,-2,0};
    SixAxisState s;
    dm_motion_set(b,g,now);
    for(int i=0;i<2;i++){
        dm_lan_motion(0,1,a,g,now);
        dm_lan_motion(1,1,b,h,now);
        now+=10000000;
    }
    assert(mo_moving(0) && mo_moving(1));
    six_sample(&s,now/SIX_PERIOD_NS,0);
    assert(s.gyro[2]==1 && s.acc[2]==-1 && fabs(s.angle[2]-.01)<1e-6);
    six_sample(&s,now/SIX_PERIOD_NS,1);
    assert(s.gyro[1]==-2 && s.acc[0]==1 && fabs(s.angle[1]+.02)<1e-6);
    dm_lan_motion(0,1,NULL,NULL,0);
    assert(!mo_moving(0) && mo_moving(1));
    six_sample(&s,now/SIX_PERIOD_NS,0); assert(s.gyro[2]==0);
    dm_lan_motion(0,0,NULL,NULL,0);
    six_sample(&s,now/SIX_PERIOD_NS,0); assert(s.gyro[2]==1);
    now+=300000000;
    six_sample(&s,now/SIX_PERIOD_NS,1); assert(s.gyro[1]==0 && s.acc[2]==-1);
}
"""
            subprocess.run(["cc","-x","c","-","-o",str(exe),"-lm","-pthread"],input=src,text=True,check=True)
            subprocess.run([exe],check=True)

    def test_browser_motion(self):
        if not shutil.which('node'): self.skipTest('node required')
        script=(ROOT/'android/app/src/main/assets/remote_pad.html').read_text(encoding='utf-8').split('<script>')[1].split('</script>')[0]
        pre=r"""
const assert=require('assert'), elements={}, events={}, sent=[];
const document={querySelector:s=>elements[s]??={classList:{add(){},remove(){}}},querySelectorAll:()=>[],addEventListener(){}};
const window={isSecureContext:true,DeviceMotionEvent:{requestPermission:async()=>'granted'},
  addEventListener:(n,f)=>events[n]=f,removeEventListener:n=>delete events[n],orientation:90};
const location={protocol:'https:',host:'localhost',pathname:'/a'};
class WebSocket {static OPEN=1;readyState=1;bufferedAmount=0;
  constructor(url){assert.equal(url,'wss://localhost/a/ws')}
  send(a){sent.push(Buffer.from(new Uint8Array(a)))}}
function setInterval(){}
"""
        post=r"""
(async()=>{
  connect.onclick();ws.onopen();await motion.onclick();
  for(const sign of [-1,1]){
    zero.onclick();
    events.devicemotion({timeStamp:100,accelerationIncludingGravity:{x:0,y:0,z:sign*9.81},rotationRate:{alpha:0,beta:0,gamma:0}});
    events.devicemotion({timeStamp:125,accelerationIncludingGravity:{x:0,y:0,z:sign*9.81},rotationRate:{alpha:0,beta:180,gamma:0}});
    const b=sent.at(-1);assert.equal(b.length,13);assert.equal(b[0],1);
    assert.equal(b.readInt16LE(5),-2049);assert.equal(b.readInt16LE(9),1024);
  }
  stopMotion();assert.equal(sent.at(-1)[0],0);assert(!events.devicemotion);
})().catch(e=>{console.error(e);process.exitCode=1});
"""
        subprocess.run(['node'],input=pre+script+post,text=True,encoding='utf-8',check=True)

    def test_two_tls_controllers(self):
        if not all(shutil.which(k) for k in ('java','keytool')): self.skipTest("JDK required")
        with tempfile.TemporaryDirectory() as d:
            d=Path(d)
            (d/'Pair.java').write_text("""
import java.net.*;
import java.io.*;
import com.nx.android.game.RemotePadServer;
class Pair {
 public static void main(String[] args) throws Exception {
  var tls=RemotePadServer.identity(new FileInputStream("test.p12"),"secret".toCharArray());
  var servers=new RemotePadServer[2];
  for(int i=0;i<2;i++){
   final int p=i;
   servers[i]=RemotePadServer.open(InetAddress.getByName("127.0.0.1"),new byte[0],
    (live,b,x,y,u,v)->{System.out.println(p+" pad "+live+" "+b);return true;},
    (reset,x,y,z,gx,gy,gz)->System.out.println(p+" motion "+reset+" "+x+" "+gz),tls);
   System.out.println(servers[i].url());
  }
  System.in.read();
  for(var s:servers)s.close();
 }
}
""")
            subprocess.run(['keytool','-genkeypair','-alias','test','-keystore','test.p12','-storetype','PKCS12','-keyalg','EC','-dname','CN=localhost','-ext','SAN=ip:127.0.0.1','-storepass','secret'],cwd=d,check=True)
            subprocess.run(['keytool','-exportcert','-alias','test','-keystore','test.p12','-storepass','secret','-rfc','-file','test.pem'],cwd=d,check=True)
            compiler=['javac'] if shutil.which('javac') else ['java','-m','jdk.compiler/com.sun.tools.javac.Main']
            subprocess.run(compiler+['-d','.',str(GAME/'RemotePadServer.java'),'Pair.java'],cwd=d,check=True)
            from urllib.parse import urlparse
            ctx=ssl.create_default_context(cafile=str(d/'test.pem'))
            with subprocess.Popen(['java','-cp','.','Pair'],cwd=d,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as proc:
                pads=[]
                try:
                    urls=[urlparse(proc.stdout.readline().strip()) for _ in range(2)]
                    self.assertNotEqual(urls[0].path,urls[1].path)
                    for i,url in enumerate(urls):
                        self.assertEqual(url.scheme,'https')
                        sock=ctx.wrap_socket(socket.create_connection((url.hostname,url.port),timeout=3),server_hostname=url.hostname)
                        pads.append(sock)
                        req=(f'GET {url.path}/ws HTTP/1.1\r\nHost: {url.netloc}\r\nOrigin: https://{url.netloc}\r\n'
                             'Upgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Version: 13\r\nSec-WebSocket-Key: AAECAwQFBgcICQoLDA0ODw==\r\n\r\n')
                        sock.sendall(req.encode())
                        self.assertIn(b'101 Switching',read_headers(sock))
                        self.assertEqual(proc.stdout.readline().strip(),f'{i} pad true 0')
                    for i in (0,1,0,1):
                        send_frame(pads[i],struct.pack('<Hhhhh',i+1,0,0,0,0))
                        self.assertEqual(proc.stdout.readline().strip(),f'{i} pad true {i+1}')
                        send_frame(pads[i],struct.pack('<Bhhhhhh',1,i+2,0,0,0,0,-400))
                        self.assertEqual(proc.stdout.readline().strip(),f'{i} motion false {i+2} -400')
                    send_frame(pads[0],b'',opcode=8)
                    self.assertEqual(proc.stdout.readline().strip(),'0 pad false 0')
                    send_frame(pads[1],bytes(13))
                    self.assertEqual(proc.stdout.readline().strip(),'1 motion true 0 0')
                finally:
                    for sock in pads: sock.close()
                    proc.stdin.close()
                    proc.wait(timeout=5)
