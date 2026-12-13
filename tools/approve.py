#!/usr/bin/env python3
"""approve.py EfiUpdaterApp2.efi OUT.efi ROM.fd CURRENT_VERSION
Apple's flasher takes only images whose CRC32 is in its list, and only over the listed older versions. This makes a copy whose
first three iMac7,1 entries allow ROM.fd over CURRENT_VERSION (e.g. IM71.88Z.007A.B03.0803051705). All its other checks stay on."""
import sys,struct,zlib
d=bytearray(open(sys.argv[1],'rb').read()); rom=open(sys.argv[3],'rb').read(); crc=zlib.crc32(rom); v=sys.argv[4]; assert len(rom)==0x200000
assert rom.find(v.encode('utf-16le'))>0,'ROM is for another model or version'; n=0
old=struct.pack('<II',0x2b90a155,0x200000); i=0
while (i:=d.find(old,i))>=0: d[i:i+4]=struct.pack('<I',crc); n+=1; i+=8
m=0; o='IM71.88Z.007A.B02.0711271251'.encode('utf-16le'); i=0; assert len(v)==28
while (i:=d.find(o,i))>=0: d[i:i+56]=v.encode('utf-16le'); m+=1; i+=56
assert n and m; open(sys.argv[2],'wb').write(d); print('approved CRC %08x over %s (%d list entries)'%(crc,v,n))
