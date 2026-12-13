#!/usr/bin/env python3
"""who.py <image> <secs> <hexaddr> [hits] : boot <secs>, then stop each time <hexaddr> runs; prints stack values that look like code"""
import sys,os,subprocess,time,socket,struct
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); n,secs,A=sys.argv[1],float(sys.argv[2]),int(sys.argv[3],16); H=int(sys.argv[4]) if len(sys.argv)>4 else 3
def dial(port):
    for _ in range(100):
        try: return socket.create_connection(('127.0.0.1',port))
        except ConnectionRefusedError: time.sleep(.1)
    p.kill(); sys.exit('QEMU did not open its gdb port')
t=socket.socket(); t.bind(('127.0.0.1',0)); port=t.getsockname()[1]; t.close()
src=open(R+'/tools/run.py').read().split("q('qmp_capabilities')")[0]; sys.argv=['run.py',n,str(secs),'-gdb',f'tcp:127.0.0.1:{port}']
exec(src.replace('os.path.abspath(__file__)',repr(os.path.abspath(__file__))))
time.sleep(secs); g=dial(port); buf=b''
def recv(to=15):
    global buf
    g.settimeout(to)
    while True:
        i=buf.find(b'$'); j=buf.find(b'#',i) if i>=0 else -1
        if j>=0 and len(buf)>=j+3: r=buf[i+1:j]; buf=buf[j+3:]; g.sendall(b'+'); return r.decode('latin1')
        d=g.recv(65536); assert d; buf+=d
def cmd(c): g.sendall(b'$'+c.encode()+b'#%02x'%(sum(c.encode())&255)); return recv()
cmd('?'); cmd(f'Z0,{A:x},1'); 
for k in range(H):
    try: cmd('c')
    except socket.timeout: print('not reached'); break
    x=struct.unpack('<17Q',bytes.fromhex(cmd('g')[:272])); s=struct.unpack('<256Q',bytes.fromhex(cmd(f'm{x[7]:x},800')))
    print('hit',k,'regs',[hex(v) for v in x[:17]],'t=%.3f'%time.time(),' '.join(hex(v) for v in s if 0x7d800000<=v<0x7ec80000))
    cmd(f'z0,{A:x},1'); cmd('s'); cmd(f'Z0,{A:x},1')
g.close(); q('qmp_capabilities'); q('quit'); p.wait(); os.path.exists(sk) and os.unlink(sk)
