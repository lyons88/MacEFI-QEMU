import sys,struct,uuid,collections
T={1:'RAW',2:'FREEFORM',3:'SEC',4:'PEICORE',5:'DXECORE',6:'PEIM',7:'DRIVER',8:'COMBO',9:'APP',11:'FV',0xf0:'PAD'}
for fn in sys.argv[1:]:
    d=open(fn,'rb').read(); print('=====',fn,hex(len(d)),'base',hex(2**32-len(d)))
    print(' reset vector @fffffff0:',d[-16:].hex())
    p=0
    while True:
        i=d.find(b'_FVH',p)
        if i<0: break
        s=i-40; p=i+4
        g=str(uuid.UUID(bytes_le=d[s+16:s+32])); ln,_,attr,hl=struct.unpack('<QIIH',d[s+32:s+50])
        if ln>len(d) or hl>0x200: continue
        ck=sum(struct.unpack('<%dH'%(hl//2),d[s:s+hl]))&0xffff
        c=collections.Counter(); o=s+hl
        if g.startswith(('7a9354d9','04adeead','8c8ce578')):
            while o+24<s+ln:
                h=d[o:o+24]
                if h==b'\xff'*24: break
                sz=int.from_bytes(h[20:23],'little'); 
                if sz<24: c['BAD']+=1;break
                c[T.get(h[18],hex(h[18]))]+=1; o=s+((o-s+sz+7)&~7)
        print(f'  FV off {s:#08x} addr {2**32-len(d)+s:#x} len {ln:#x} guid {g[:8]} hdrsum {"ok" if ck==0 else hex(ck)} files {dict(c)}')
