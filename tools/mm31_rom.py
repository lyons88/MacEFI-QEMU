#!/usr/bin/env python3
"""mm31_rom.py MM31_0081_06B_LOCKED.scap OUT.fd : build the 4 MB Mac mini 3,1 flash image from Apple's update capsule.
Apple's updater writes these pieces one by one. The 16 KB at ffca4000 (two 8 KB volumes) and the NVRAM are not all in the capsule: the
volume 66e06cb8 is used twice, as is the microcode volume. A real chip also holds serial number data; this image has none."""
import sys,os,struct
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import ffs
def dec(b):
    z=int.from_bytes(b[:3],'little')
    if b[3]!=1: return b[4:z]
    un,ct=struct.unpack('<IB',b[4:9]); raw=b[9:z]
    if ct==0: return dec(raw)
    for pb in(4,5):
        try:
            x=ffs.tiano(raw,pb)
            if len(x)==un: return dec(x)
        except Exception: pass
    raise SystemExit('cannot decompress')
MAP=(('afccaa0e',(0,)),('584c51b3',(0x40000,)),('0d058d9b',(0x80000,)),('66e06cb8',(0xa4000,0xa6000)),('990a0860',(0xa8000,0xae000)),('77ad7fdb',(0xb4000,)),('77777777',(0x3fc000,)))
if __name__=='__main__':
    d=open(sys.argv[1],'rb').read(); i=d.index(bytes.fromhex('eea23f282c534d4893839f93b36f0b7e')); p=d[i+24:]; r=bytearray(b'\xff'*0x400000); seen={}
    for s,o,g,t,b in ffs.vols(p[:0x400000]):
        if s==0 and t==0xb: seen[g[:8]]=dec(b)[0x1c:]
    for g,at in MAP:
        for a in at: assert r[a:a+len(seen[g])]==b'\xff'*len(seen[g]),'overlap'; r[a:a+len(seen[g])]=seen[g]; print(g,'%#x'%(0xffc00000+a),'%#x'%len(seen[g]))
    open(sys.argv[2],'wb').write(r); print('written',sys.argv[2])
