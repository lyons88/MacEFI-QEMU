#!/usr/bin/env python3
"""ebcw.py <image> <secs> <hexaddr> [hits] : log each call instruction at <hexaddr> (a 2-byte call) with its arguments and result. CR = number of the register that holds the target. Needs MEMDUMP=file."""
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

import uuid
CR=int(os.environ.get('CR','1'));B=A+2; cmd('?'); cmd(f'Z0,{A:x},1'); cmd(f'Z0,{B:x},1'); seen=False
def mem(a,n):
    try: return bytes.fromhex(cmd(f'm{a:x},{n:x}'))
    except Exception: return b''
for k in range(H):
    try: cmd('c')
    except socket.timeout: print('end'); break
    x=struct.unpack('<17Q',bytes.fromhex(cmd('g')[:272])); ip=x[16]      # rax rbx rcx rdx rsi rdi rbp rsp r8..r15 rip
    if ip==A:
        gs=[]
        for v in (x[2],x[3]):
            m=mem(v,16); gs.append(str(uuid.UUID(bytes_le=m)) if len(m)==16 else '-')
        print('call %x'%x[CR],[hex(v) for v in (x[2],x[3],x[8],x[9])],gs,'from',hex(int.from_bytes(mem(x[7],8),'little')),flush=True)
    else: print('   ret %x'%x[0],flush=True)
    cmd(f'z0,{ip:x},1'); cmd('s'); cmd(f'Z0,{ip:x},1')
g.close(); q('qmp_capabilities'); MD=os.environ.get('MEMDUMP'); q('stop'); h('pmemsave 0x7e000000 0x2000000 "%s"'%MD); q('quit'); p.wait(); os.path.exists(sk) and os.unlink(sk)
