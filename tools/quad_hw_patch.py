#!/usr/bin/env python3
"""quad_hw_patch.py IN.fd OUT.fd UCODE [CPUID]        CPUID in hex: 1067a (QX9300, default) or 10676 (X9000, with Intel's file 06-17-06)
iMac7,1 firmware: what a real Core 2 Extreme QX9300 (CPUID 1067A) needs and QEMU does not.
 1. Microcode. UCODE is Intel's file 06-17-0a; its update for platform 7 goes in the free space after Apple's (ROM 19C100h).
 2. Apple's microcode loader in the boot block cuts the CPUID to 12 bits, so it would look for 67A and find nothing.
    Same fix as Apple's own in the MacBook3,1 ROM: and eax,0FFFh -> and eax,0FFF3FFFh. A bad write there needs an external programmer.
 3. Bus speed. The chip is made for a 1066 bus and may still report 1066 (MSR CDh = 0) when the board is set to 800. This board
    cannot run 1066, so 1066 is read as 800 in modules 62d171cb and 91538ac9.
Use after c2e_patch.py --half --x9000 12:own, cpuid_patch.py and quad_patch.py. IN.fd is never changed."""
import sys,os,struct,uuid
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from c2e_patch import replace_module,fix_volume,check_volume
CPUID,PLAT=0x1067a,0x80; START,END=0x194100,0x1a0000; LOADER=0x1ffc08
def updates(b,i=0,end=None):
    end=len(b) if end is None else end
    while i+48<=end and b[i:i+4]!=b'\xff'*4:
        h=struct.unpack_from('<9I',b,i); n=h[8] or 2048; assert h[0]==1 and h[5]==1 and n%1024==0 and i+n<=end,'not a microcode update at %#x'%i
        assert sum(struct.unpack_from('<%dI'%(n//4),b,i))&0xffffffff==0,'bad checksum at %#x'%i; yield i,n,h; i+=n
def patch(r,u,CPUID=CPUID):
    m=[(i,n,h) for i,n,h in updates(u) if h[3]==CPUID and h[6]&PLAT]; assert len(m)==1,'no single update for this CPU'; i,n,h=m[0]
    l=list(updates(r,START,END)); assert all(x[2][3]!=CPUID for x in l); at=l[-1][0]+l[-1][1]
    assert at+n<END and r[at:END]==b'\xff'*(END-at),'no room'; r[at:at+n]=u[i:i+n]; print('microcode %x rev %x at %#x, %d bytes'%(h[3],h[1],at,n)); assert len(list(updates(r,START,END)))==len(l)+1
    assert r[LOADER:LOADER+5]==bytes.fromhex('25ff0f0000'); r[LOADER:LOADER+5]=bytes.fromhex('25ff3fff0f')
    old=struct.pack('<8H',1066,533,800,667,1333,400,1600,0)
    for g,a in(('62d171cb-78cd-4480-8678-c6a2a797a8de',0x50d0),('91538ac9-a5d3-4def-9a70-28a087defa79',0x21f0)):
        def fn(p): assert p[a:a+16]==old; p[a:a+2]=struct.pack('<H',800)
        replace_module(r,uuid.UUID(g).bytes_le,fn)
    fix_volume(r,0)
if __name__=='__main__':
    if len(sys.argv) not in(4,5): sys.exit(__doc__)
    s,d,u=sys.argv[1:4]; c=int(sys.argv[4],16) if len(sys.argv)==5 else CPUID; assert os.path.abspath(s)!=os.path.abspath(d); r=bytearray(open(s,'rb').read()); assert check_volume(r,0)
    patch(r,open(u,'rb').read(),c); assert check_volume(r,0); open(d,'wb').write(r); print('written',d)
