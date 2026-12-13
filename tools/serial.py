#!/usr/bin/env python3
"""serial.py <image> <secs> [extra qemu args] : boot with Apple's status-code logger printing ALL codes to COM1.
The stock logger prints only errors and debug strings. Its "errors only" checks are removed in guest RAM through
QEMU's gdb port; the ROM file is not changed. Output: logs/<image>.com1 (the firmware's text), logs/<image>.codes (raw codes)."""
import sys,os,subprocess,time,socket,struct
os.environ.setdefault('MACEFI_HDA','1')
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); n=sys.argv[1]; secs=float(sys.argv[2])
BASE=int(os.environ.get('LOGGER','0x7eab8000'),16); ENTRY=BASE+0xe28
PATCH=((0xf10,'0f858e010000'),(0xfd5,'0f85c9000000'))
com=f'{R}/logs/{n}.com1'; codes=open(f'{R}/logs/{n}.codes','w')
if os.path.exists(com): os.unlink(com)
def dial(port):
    for _ in range(100):
        try: return socket.create_connection(('127.0.0.1',port))
        except ConnectionRefusedError: time.sleep(.1)
    p.kill(); sys.exit('QEMU did not open its gdb port')
t=socket.socket(); t.bind(('127.0.0.1',0)); port=t.getsockname()[1]; t.close()
src=open(R+'/tools/run.py').read().split("q('qmp_capabilities')")[0]
sys.argv=['run.py',n,str(secs),'-S','-gdb',f'tcp:127.0.0.1:{port}','-serial','file:'+com]+sys.argv[3:]
exec(src.replace('os.path.abspath(__file__)',repr(os.path.abspath(__file__))))
g=dial(port); g.setsockopt(socket.IPPROTO_TCP,socket.TCP_NODELAY,1); buf=b''
def send(c): g.sendall(b'$'+c.encode()+b'#%02x'%(sum(c.encode())&255))
def recv(to=None):
    global buf
    g.settimeout(to)
    while True:
        i=buf.find(b'$'); j=buf.find(b'#',i) if i>=0 else -1
        if j>=0 and len(buf)>=j+3:
            r=buf[i+1:j]; buf=buf[j+3:]; g.sendall(b'+'); return r.decode('latin1')
        d=g.recv(65536)
        if not d: raise EOFError
        buf+=d
def cmd(c): send(c); return recv(10)
def mem(a,l): return bytes.fromhex(cmd(f'm{a:x},{l:x}'))
cmd('?'); assert cmd(f'Z0,{ENTRY:x},1')=='OK'
end=time.time()+secs; patched=False; hits=0; send('c')
while time.time()<end:
    try: r=recv(max(.1,end-time.time()))
    except (socket.timeout,EOFError): break
    if r[:1] not in 'TS': continue
    x=struct.unpack('<17Q',bytes.fromhex(cmd('g')[:272].replace('x','0')))
    if x[16]==ENTRY:
        if not patched:
            for o,w in PATCH:
                h_=mem(BASE+o,6).hex()
                if h_!=w: print('logger code not as expected at',hex(BASE+o),h_); break
                assert cmd(f'M{BASE+o:x},6:'+'90'*6)=='OK'
            else: patched=True
        hits+=1; codes.write('%.2f type %08x value %08x inst %d\n'%(time.time()-end+secs,x[2]&0xffffffff,x[3]&0xffffffff,x[8]&0xffffffff)); codes.flush()
        cmd(f'z0,{ENTRY:x},1'); cmd('s'); cmd(f'Z0,{ENTRY:x},1')
    send('c')
try: g.sendall(b'\x03'); 
except OSError: pass
g.close(); q('qmp_capabilities'); q('quit'); p.wait(); os.path.exists(sk) and os.unlink(sk)
print('logger calls',hits,'| checks removed:',patched,'| COM1 bytes',os.path.getsize(com))
