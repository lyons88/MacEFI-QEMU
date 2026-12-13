#!/usr/bin/env python3
"""gputest.py <out.ppm> : check the Radeon model by itself: map it, read its registers, set an 800x600 mode, draw bars, take a picture"""
import subprocess,socket,json,time,os,sys,atexit
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); k,t='/tmp/macefi-gt%d.q'%os.getpid(),'/tmp/macefi-gt%d.t'%os.getpid()
p=subprocess.Popen([R+'/qemu/qemu-system-x86_64','-machine','pc','-S','-bios',R+'/vm/IM71.fd','-m','256','-display','none','-vga','none','-nodefaults','-device','radeon-juniper,addr=5,bar_mb=128,vram_mb=1024,romfile='+R+'/gpu/rdn-visiontek6770.rom','-qmp','unix:'+k+',server,nowait','-qtest','unix:'+t+',server,nowait'],stderr=subprocess.DEVNULL)
atexit.register(lambda:(p.kill(),[os.path.exists(x) and os.unlink(x) for x in(k,t)]))
def dial(x):
    for _ in range(100):
        s=socket.socket(socket.AF_UNIX)
        try: s.connect(x); return s.makefile('rw')
        except OSError: time.sleep(.1)
    sys.exit('QEMU did not start')
f,g=dial(k),dial(t); f.readline()
def q(c,**a):
    f.write(json.dumps({'execute':c,'arguments':a})+'\n'); f.flush()
    while True:
        r=json.loads(f.readline())
        if 'return' in r or 'error' in r: return r
def w(c):
    g.write(c+'\n'); g.flush()
    while True:
        r=g.readline().split()
        if r[0]!='IRQ': assert r[0]=='OK',r; return int(r[1],16) if len(r)>1 else None
def cfg(o,v=None):
    w(f'outl 0xcf8 {0x80002800+o:#x}'); return w('inl 0xcfc') if v is None else w(f'outl 0xcfc {v:#x}')
q('qmp_capabilities'); print('ID %08x'%cfg(0)); cfg(0x10,0xc0000000); cfg(0x18,0xd0000000); cfg(4,7)
FB,M=0xc0000000,0xd0000000; rd=lambda o:w(f'readl {M+o:#x}'); wr=lambda o,v:w(f'writel {M+o:#x} {v:#x}')
print('memory size before setup',rd(0x5428)); wr(0x5428,1); print('memory size after setup',rd(0x5428),'MB')
W,H=800,600; wr(0x2024,0)
for o,v in((0x6804,2),(0x6810,0),(0x681c,0),(0x6818,W),(0x682c,0),(0x6830,0),(0x6834,W),(0x6838,H),(0x6800,1)): wr(o,v)
bars=(0xff0000,0xff8000,0xffff00,0x00ff00,0x00ffff,0x0000ff,0x8000ff,0xffffff); row=b''.join(bars[x*8//W].to_bytes(4,'little') for x in range(W))
for y in range(H): w(f'write {FB+y*W*4:#x} {W*4:#x} 0x{row.hex()}')
q('screendump',filename=os.path.abspath(sys.argv[1])); d=open(sys.argv[1],'rb').read().split(b'\n',3)
px=d[3][:W*3]; got=[px[(i*100+50)*3:(i*100+50)*3+3].hex() for i in range(8)]; print('picture',d[1].decode(),'bars',got,'OK' if got==['%06x'%b for b in bars] else 'WRONG')
