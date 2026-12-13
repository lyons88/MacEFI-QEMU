#!/usr/bin/env python3
"""quad_patch.py IN.fd OUT.fd
iMac7,1 firmware, 4 cores: adds two CPUs to the APIC table (MADT) and \\_PR.CPU2 and CPU3 to the DSDT (both in FFS file 7e374e25).
The module that fills the APIC table (fc90eb7a) already walks any number of entries and is left alone.
CPU2 and CPU3 have no steps or idle states of their own in ACPI; Yosemite changes their speed anyway. IN.fd is never changed.
For a QX9300 run c2e_patch.py --half first, then cpuid_patch.py, this, and ram8_patch.py."""
import sys,os,struct,uuid
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import ffs,eficomp
from c2e_patch import fix_volume,check_volume
G=uuid.UUID('7e374e25-8e01-4fee-87f2-390c23c606cd').bytes_le
def madt(t):
    e=t.index(bytes.fromhex('0008010100000000'))+8; t=t[:e]+bytes.fromhex('0008020200000000 0008030300000000')+t[e:]
    assert t.endswith(bytes.fromhex('040601050001')); return t+bytes.fromhex('040602050001 040603050001')
def dsdt(t):
    old=bytes.fromhex('10205c5f50525f5b830b435055300010040000065b830b43505531011004000006'); assert t.count(old)==1
    new=bytes([0x10,0x20+26])+old[2:]+b''.join(b'\x5b\x83\x0bCPU%d'%n+bytes([n])+bytes.fromhex('1004000006') for n in(2,3)); return t.replace(old,new)
def table(t):
    ok=sum(t)&255==0; t=bytearray(t); struct.pack_into('<I',t,4,len(t)); t[9]=0 if ok else t[9]
    if ok: t[9]=-sum(t)&255
    return bytes(t)
def patch(r):
    o=r.find(G); assert o>0 and r.find(G,o+1)<0; z=int.from_bytes(r[o+20:o+23],'little'); S=o+24; sz=int.from_bytes(r[S:S+3],'little'); assert r[S+3]==1 and r[S+8]==1 and sz==z-24
    x=ffs.tiano(bytes(r[S+9:S+sz]),5); assert len(x)==struct.unpack_from('<I',r,S+4)[0]
    out=bytearray(); p=0; done=set()
    while p+4<=len(x):
        s=int.from_bytes(x[p:p+3],'little')
        if s<4: break
        b=x[p+4:p+s]; n=b[:4]; ln=struct.unpack_from('<I',b,4)[0]
        if n in(b'APIC',b'DSDT'): assert ln==len(b); b=table((madt if n==b'APIC' else dsdt)(b)); done.add(n)
        while len(out)&3: out.append(0)
        out+=(len(b)+4).to_bytes(3,'little')+x[p+3:p+4]+b; p=(p+s+3)&~3
    assert done=={b'APIC',b'DSDT'}; c=eficomp.compress(bytes(out),5); assert ffs.tiano(c,5)==bytes(out); room=sz-9; assert len(c)<=room,'does not fit: %d > %d'%(len(c),room)
    print('compressed %d of %d bytes'%(len(c),room)); struct.pack_into('<I',r,S+4,len(out)); r[S+9:S+sz]=c+bytes(room-len(c))
    assert r[o+19]&0x40; r[o+17]=-(sum(r[o:o+17])+sum(r[o+18:o+23])+sum(r[S:o+z]))&0xff; return bytes(out)
if __name__=='__main__':
    if len(sys.argv)!=3: sys.exit(__doc__)
    s,d=sys.argv[1:]; assert os.path.abspath(s)!=os.path.abspath(d); r=bytearray(open(s,'rb').read()); assert check_volume(r,0)
    patch(r); fix_volume(r,0); assert check_volume(r,0); open(d,'wb').write(r); print('written',d)
