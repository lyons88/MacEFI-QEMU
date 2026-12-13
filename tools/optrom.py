#!/usr/bin/env python3
"""optrom.py <file or folder>... : list PCI option ROM images (type 0 = PC BIOS, 1 = Open Firmware, 3 = EFI)"""
import sys,os,struct
def scan(p,quiet):
    try:
        if not 4096<=os.path.getsize(p)<=1<<20: return
        d=open(p,'rb').read()
    except OSError: return
    r=[]; o=0
    while o+28<len(d) and d[o:o+2]==b'\x55\xaa':
        q=o+struct.unpack('<H',d[o+24:o+26])[0]
        if d[q:q+4]!=b'PCIR': break
        v,dv=struct.unpack('<HH',d[q+4:q+8]); l=struct.unpack('<H',d[q+16:q+18])[0]*512; t,last=d[q+20],d[q+21]
        e=''
        if t==3: sz,sg,ss,m,c,off=struct.unpack('<HIHHHxxxxxxxxH',d[o+2:o+24]); e=' subsystem %d machine %#x compressed %d'%(ss,m,c)
        r.append('%#x %04x:%04x type %d len %#x%s'%(o,v,dv,t,l,e)); o+=l
        if last&0x80 or not l: break
    if r and (not quiet or any(' type 3' in x for x in r) or any(x.split()[1].startswith('1002:68') for x in r)): print(p); [print('   ',x) for x in r]
for a in sys.argv[1:]:
    if os.path.isfile(a): scan(a,False)
    else:
        for w,_,fs in os.walk(a):
            for f in fs: scan(os.path.join(w,f),True)
