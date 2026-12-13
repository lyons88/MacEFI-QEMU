#!/usr/bin/env python3
"""live.py [image] : follow the firmware's boots live. COM1 = text Apple's firmware sent; QEMU = what the emulated hardware saw."""
import sys,os,time,re
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); n=sys.argv[1] if len(sys.argv)>1 else 'IM71'
C={'COM1':'\033[1;32m','QEMU':'\033[36m','BOOT':'\033[1;33m'}; t0=time.time(); boots=0
def say(k,s): print('%s%7.2fs %s\033[0m  %s'%(C[k],time.time()-t0,k,s),flush=True)
CP={'58':'  (USB bus driver starting a controller; five are normal)'}
SW={0x3040002:'driver starting',0x3040003:'driver finished',0x3041000:'DXE core: hand-off point'}
class F:
    def __init__(s,p): s.p=p; s.ino=None; s.o=0; s.b=b''; s.new=False; s.init()
    def init(s):
        try: st=os.stat(s.p); s.ino,s.o=st.st_ino,0      # show the current boot from its first line
        except OSError: pass
    def lines(s):
        s.new=False
        try: st=os.stat(s.p)
        except OSError: return []
        if st.st_ino!=s.ino or st.st_size<s.o: s.ino,s.o,s.b,s.new=st.st_ino,0,b'',True
        if st.st_size==s.o: return []
        with open(s.p,'rb') as f: f.seek(s.o); d=f.read(4<<20)
        s.o+=len(d); s.b+=d; *l,s.b=s.b.split(b'\n'); return [x.decode('latin1').strip() for x in l]
com,post=F(f'{R}/logs/{n}.com1'),F(f'{R}/logs/{n}.post'); seen=set(); drv=0; last=None
print('Serial output of %s, live; a yellow line marks each new boot. Green = COM1 text from the firmware, blue = emulated hardware.'%n,flush=True)
while True:
    L=post.lines()
    if post.new: boots+=1; t0=time.time(); seen=set(); drv=0; say('BOOT','======== boot %d of %s, %s ========'%(boots,n,time.strftime('%H:%M:%S')))
    for x in L:
        m=re.match(r'POST (\w+)',x)
        if m:
            if m[1] not in (last,'ff'): last=m[1]; say('QEMU','checkpoint '+m[1]+CP.get(m[1],''))
            continue
        for key,txt in (('NVRAM','%s'),('ALC885 nid 04 data 24011','chime: sound format set, 44.1 kHz stereo'),('ALC885 nid 04 data 70610','chime: PLAYING'),('ALC885 nid 04 data 70503','chime: finished'),('SMC read  RPlt','SMC: firmware asked which Mac this is'),('SMC read  BNum','boot manager is idling (polls the battery forever)'),('radeon-juniper','%s')):
            if key in x and (key=='radeon-juniper' or key not in seen): seen.add(key); say('QEMU',txt%x if '%s' in txt else txt)
    for x in com.lines():
        m=re.search(r'V(?:F+|7F+)?(\w{7,8}) I',x); v=int(m[1],16)&0xfffffff if m else 0
        if v==0x3040002: drv+=1
        if not m: say('COM1',x) if x else None; continue      # kernel console (boot-args serial=1) and other plain text
        say('COM1',(SW.get(v,'')+(' #%d'%drv if v in(0x3040002,0x3040003) else '')).ljust(28)+x[:44])
    time.sleep(.1)
