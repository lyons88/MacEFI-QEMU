#!/usr/bin/env python3
"""nvserial.py <in.nvram> <out.nvram> : point ConOut/ErrOut/ConIn at COM1 (115200 8N1, ANSI) as well as the graphics card"""
import sys,struct,uuid
G=uuid.UUID('8be4df61-93ca-11d2-aa0d-00e098032b8c').bytes_le
root=bytes.fromhex('02010c00d041030a00000000'); end=bytes.fromhex('7fff0400'); more=bytes.fromhex('7f010400')
com=root+bytes.fromhex('01010600001f')+bytes.fromhex('02010c00d041010500000000')+struct.pack('<BBHIQBBB',3,14,19,0,115200,8,1,1)+struct.pack('<BBH',3,10,20)+uuid.UUID('e0c14753-f9be-11d2-9a0c-0090273fc14d').bytes_le
gpu=root+bytes.fromhex('010106000001')+bytes.fromhex('010106000000')
d=bytearray(open(sys.argv[1],'rb').read()); o=0x58; new={'ConOut':gpu+more+com+end,'ErrOut':com+end,'ConIn':com+end}
assert d[0x48:0x4c]==b'$VSS'
while d[o:o+2]==b'\xaa\x55':
    nl,dl=struct.unpack('<II',d[o+8:o+16]); nm=d[o+32:o+32+nl].decode('utf-16le').rstrip('\0')
    if nm in new and d[o+16:o+32]==G and d[o+2]==0x7f: d[o+2]=0x7d
    o+=32+nl+dl
for k,v in new.items():
    n=(k+'\0').encode('utf-16le'); r=b'\xaa\x55\x7f\0'+struct.pack('<III',7,len(n),len(v))+G+n+v; d[o:o+len(r)]=r; o+=len(r)
open(sys.argv[2],'wb').write(d)
