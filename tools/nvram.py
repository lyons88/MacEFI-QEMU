#!/usr/bin/env python3
"""nvram.py <file.nvram> : list the EFI variables in an NVRAM file"""
import sys,struct,uuid
d=open(sys.argv[1],'rb').read(); o=0x48
if d[o:o+4]!=b'$VSS': sys.exit('no $VSS store')
size,fmt,state=struct.unpack('<IBB',d[o+4:o+10]); print('store size %#x format %#x state %#x'%(size,fmt,state)); o+=16
while d[o:o+2]==b'\xaa\x55':
    st=d[o+2]; attr,nl,dl=struct.unpack('<III',d[o+4:o+16]); g=uuid.UUID(bytes_le=d[o+16:o+32])
    nm=d[o+32:o+32+nl].decode('utf-16le','replace').rstrip('\0'); v=d[o+32+nl:o+32+nl+dl]
    print('%-8s %-28s %s attr %x len %d  %s'%('live' if st==0x7f else 'old(%02x)'%st,nm,g,attr,dl,v[:40].hex())); o+=32+nl+dl
print('end at %#x'%o, d[o:o+4].hex())
