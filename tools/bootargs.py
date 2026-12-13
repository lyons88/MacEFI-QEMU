#!/usr/bin/env python3
"""bootargs.py <file.nvram> [args] : set Mac OS X boot-args in an NVRAM file (default -v, verbose). Use "" to remove them"""
import sys,struct,uuid
G=uuid.UUID('7c436110-ab2a-4bbb-a880-fe41995c9f82').bytes_le; f=sys.argv[1]; v=(sys.argv[2] if len(sys.argv)>2 else '-v').encode()
d=bytearray(open(f,'rb').read()); o=0x58
if d[0x48:0x4c]!=b'$VSS': sys.exit('no $VSS store: boot the firmware once first')
size=struct.unpack('<I',d[0x4c:0x50])[0]
while d[o:o+2]==b'\xaa\x55':
    nl,dl=struct.unpack('<II',d[o+8:o+16])
    if d[o+2]==0x7f and d[o+16:o+32]==G and d[o+32:o+32+nl].decode('utf-16le').rstrip('\0')=='boot-args': d[o+2]=0x3c
    o+=32+nl+dl
if v:
    n='boot-args\0'.encode('utf-16le'); r=b'\xaa\x55\x7f\0'+struct.pack('<III',7,len(n),len(v))+G+n+v
    assert o+len(r)<0x48+size and set(d[o:o+len(r)])=={0xff},'no room'
    d[o:o+len(r)]=r
open(f,'wb').write(d); print('boot-args =',v.decode() or '(removed)')
