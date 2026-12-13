#!/usr/bin/env python3
"""relabel.py IN.fd OUT.fd VERSION : change the firmware's version string (same length), e.g. IM71.88Z.007A.B02.0711271251.
For emulator tests of Apple's updater only: it refuses to update a chip that is already up to date."""
import sys,uuid,struct,zlib
def vol(d,s,fix):                                 # Apple keeps a CRC32 of the volume's contents at +8; 16-bit sum of the header is 0
    ln,=struct.unpack_from('<Q',d,s+32); hl,=struct.unpack_from('<H',d,s+48); c=zlib.crc32(bytes(d[s+hl:s+ln]))
    if not fix: return struct.unpack_from('<I',d,s+8)[0]==c
    struct.pack_into('<I',d,s+8,c); struct.pack_into('<H',d,s+50,0); struct.pack_into('<H',d,s+50,-sum(struct.unpack_from('<%dH'%(hl//2),d,s))&0xffff)
d=bytearray(open(sys.argv[1],'rb').read()); v=sys.argv[3].encode('utf-16le'); G=uuid.UUID('c3e36d09-8294-4b97-a857-d5288fe33e28').bytes_le; i=0; n=0; crc=[o for o in (0,0x1d0000) if vol(d,o,False)]
while (i:=d.find(G,i))>=0:
    h=i; size=int.from_bytes(d[h+20:h+23],'little'); at=d[h+19]; b=d.find('IM71.88Z'.encode('utf-16le'),h,h+size); i+=16
    if b<0: continue
    assert d[b+len(v):b+len(v)+2]==b'\0\0','length differs'; d[b:b+len(v)]=v; n+=1
    print('at %#x attr %#x file checksum byte %#x'%(b,at,d[h+17]))
    if at&0x40:                                   # sum of header and contents without the state byte is 0
        d[h+17]=-(sum(d[h:h+17])+sum(d[h+18:h+23])+sum(d[h+24:h+size]))&0xff
assert n,'no version file'
for o in crc: vol(d,o,True); print('volume CRC updated at %#x'%o)
open(sys.argv[2],'wb').write(d)
