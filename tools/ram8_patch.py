#!/usr/bin/env python3
"""ram8_patch.py IN.fd OUT.fd
iMac7,1 firmware, early memory module 233df097: the size of memory above 4 GB was added up with only the low 32 bits of
each block's length, so 4+4 GB (a 5 GB block) counted as 1 GB and the other 4 GB stayed uncached. Adds all 64 bits.
This module is in the boot block (1D0000h): a bad write there needs an external programmer to recover. IN.fd is never changed.
The 4 bytes at 1D0008h look like a checksum of the boot block, but they do not match Apple's own ROM by any rule tried, so they are left alone."""
import sys,os,uuid
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
G=uuid.UUID('233df097-3218-47b2-9e09-fe58c2b20d22').bytes_le; V=0x1d0000; A=0xfffdba80-0xffe00000
OLD=bytes.fromhex('83f901 7211 7704 3bd7 720b 8b4828 014dc4 117dc8 eb09 8b4828 014df4 117df8')
NEW=bytes.fromhex('83f901 720e 8b4828 014dc4 8b482c 114dc8 eb0c 8b4828 014df4 117df8 909090')
def patch(r):
    o=r.find(G); assert o>0 and r.find(G,o+1)<0; z=int.from_bytes(r[o+20:o+23],'little'); assert o<A<o+z and len(OLD)==len(NEW)==31
    assert r[A:A+31]==OLD,'unexpected bytes'; r[A:A+31]=NEW
    r[o+17]=-(sum(r[o:o+17])+sum(r[o+18:o+23])+sum(r[o+24:o+z]))&0xff
if __name__=='__main__':
    if len(sys.argv)!=3: sys.exit(__doc__)
    s,d=sys.argv[1:]; assert os.path.abspath(s)!=os.path.abspath(d); r=bytearray(open(s,'rb').read()); patch(r); open(d,'wb').write(r); print('written',d)
