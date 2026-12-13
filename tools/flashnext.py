#!/usr/bin/env python3
"""flashnext.py CHIP.bin DISK.img APP FILE.fd [OPTIONS] : make the next boot run Apple's EFI flasher, as `bless -firmware` does.
APP and FILE are names in \\EFI\\APPLE\\FIRMWARE on the disk's EFI partition (GPT partition 1). The chip must have booted once.
OPTIONS defaults to what Apple's updater app uses: -x efi-apple-payload0-data"""
import sys,struct,uuid
chip,disk,app,fd=sys.argv[1:5]; opt=sys.argv[5] if len(sys.argv)>5 else '-x efi-apple-payload0-data'
NV=0x1a0048; A=uuid.UUID('7c436110-ab2a-4bbb-a880-fe41995c9f82').bytes_le; E=uuid.UUID('8be4df61-93ca-11d2-aa0d-00e098032b8c').bytes_le
u=lambda s:(s+'\0').encode('utf-16le')
with open(disk,'rb') as f: f.seek(1024); e=f.read(128)
st,en=struct.unpack('<QQ',e[32:48]); hd=struct.pack('<BBHIQQ16sBB',4,1,42,1,st,en-st+1,e[16:32],2,2)
def path(n): n=u('\\EFI\\APPLE\\FIRMWARE\\'+n); return hd+struct.pack('<BBH',4,4,4+len(n))+n+b'\x7f\xff\4\0'
p=path(app); boot=struct.pack('<IH',1,len(p))+u('Mac OS X')+p+u(opt)
d=bytearray(open(chip,'rb').read()); assert d[NV:NV+4]==b'$VSS','boot the firmware once first'
size=struct.unpack('<I',d[NV+4:NV+8])[0]; o=NV+16; new=[('efi-apple-payload0-data',A,path(fd)),('Boot0081',E,boot),('BootNext',E,b'\x81\0')]
while d[o:o+2]==b'\xaa\x55':
    nl,dl=struct.unpack('<II',d[o+8:o+16]); nm=d[o+32:o+32+nl].decode('utf-16le').rstrip('\0')
    if d[o+2]==0x7f and nm in [x[0] for x in new]: d[o+2]=0x3c
    o+=32+nl+dl
for n,g,v in new:
    r=b'\xaa\x55\x7f\0'+struct.pack('<III',7,len(u(n)),len(v))+g+u(n)+v
    assert o+len(r)<NV+size and set(d[o:o+len(r)])=={0xff},'no room'
    d[o:o+len(r)]=r; o+=len(r)
open(chip,'wb').write(d); print('next boot runs',app,opt,'with',fd)
