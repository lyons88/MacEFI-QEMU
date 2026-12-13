"""List FFS files/sections; decompress EFI 1.1/Tiano and LZMA sections."""
import sys,struct,uuid,lzma,collections
MT={0x14c:'IA32',0x8664:'X64',0xebc:'EBC'}
class Bits:
    def __init__(s,d): s.v=int.from_bytes(d,'big'); s.n=len(d)*8; s.p=0
    def peek(s,k):
        sh=s.n-s.p-k
        return (s.v>>sh)&((1<<k)-1) if sh>=0 else (s.v<<-sh)&((1<<k)-1)
    def get(s,k): r=s.peek(k); s.p+=k; return r
def table(L):
    t={}; c=0
    for l in range(1,17):
        for i,x in enumerate(L):
            if x==l: t[(l,c)]=i; c+=1
        c<<=1
    return t
def sym(b,t):
    if isinstance(t,int): return t
    c=0
    for l in range(1,17):
        c=(c<<1)|b.get(1)
        if (l,c) in t: return t[(l,c)]
    raise ValueError('code')
def tiano(d,pb):
    cs,os_=struct.unpack('<II',d[:8]); raw=d[8:8+cs]
    class B2(Bits):   # chunked for speed
        def __init__(s,d): s.d=d+b'\0'*8; s.p=0
        def peek(s,k):
            i=s.p>>3; return (int.from_bytes(s.d[i:i+5],'big')>>(40-(s.p&7)-k))&((1<<k)-1)
    b=B2(raw); out=bytearray()
    def plen(nn,nb,sp):
        n=b.get(nb)
        if n==0: return b.get(nb)
        L=[0]*nn; i=0
        while i<n:
            c=b.get(3)
            if c==7:
                while b.get(1): c+=1
            L[i]=c; i+=1
            if i==sp: i+=b.get(2)
        return table(L)
    while len(out)<os_:
        bs=b.get(16); T=plen(19,5,3)
        n=b.get(9)
        if n==0: C=b.get(9)
        else:
            L=[0]*510; i=0
            while i<n:
                c=sym(b,T)
                if c<=2: i+= 1 if c==0 else b.get(4)+3 if c==1 else b.get(9)+20
                else: L[i]=c-2; i+=1
            C=table(L)
        P=plen(31,pb,-1)
        for _ in range(bs):
            c=sym(b,C)
            if c<256: out.append(c)
            else:
                ln=c-253; p=sym(b,P); off=p if p<2 else (1<<(p-1))+b.get(p-1)
                q=len(out)-off-1
                if q<0: raise ValueError('ref')
                for k in range(ln): out.append(out[q+k])
            if len(out)>=os_: break
    return bytes(out)
def sections(d):
    o=0
    while o+4<=len(d):
        z=int.from_bytes(d[o:o+3],'little'); t=d[o+3]
        if z<4 or o+z>len(d): break
        b=d[o+4:o+z]
        if t==1:
            un,ct=struct.unpack('<IB',b[:5]); b=b[5:]
            r=b if ct==0 else None
            if ct==1:
                for pb in (4,5):
                    try: r=tiano(b,pb); break
                    except Exception: pass
            if ct==2 or (ct and r is None):
                try: r=lzma.decompress(b)
                except Exception: r=None
            if r is None: yield ('?comp%d'%ct,b)
            else: yield from sections(r)
        elif t==2:
            yield ('GUIDED '+str(uuid.UUID(bytes_le=b[:16])),b)
            off=struct.unpack('<H',b[16:18])[0]; yield from sections(d[o+off:o+z])
        else: yield (t,b)
        o=(o+z+3)&~3
def vols(d):
    p=0
    while (i:=d.find(b'_FVH',p))>=0:
        s=i-40; p=i+4; ln=struct.unpack('<Q',d[s+32:s+40])[0]; hl=struct.unpack('<H',d[s+48:s+50])[0]
        if str(uuid.UUID(bytes_le=d[s+16:s+32]))[:8] not in('7a9354d9','04adeead') or ln>len(d): continue
        o=s+hl
        while o+24<s+ln:
            h=d[o:o+24]; z=int.from_bytes(h[20:23],'little')
            if h==b'\xff'*24 or z<24: break
            yield s,o,str(uuid.UUID(bytes_le=h[:16])),h[18],d[o+24:o+z]
            o=s+((o-s+z+7)&~7)
def pe(b):
    if b[:2]==b'MZ': return struct.unpack('<H',b[(q:=struct.unpack('<I',b[60:64])[0])+4:q+6])[0]
    if b[:2]==b'VZ': return struct.unpack('<H',b[2:4])[0]
if __name__=='__main__':
    for fn in sys.argv[1:]:
        d=open(fn,'rb').read(); c=collections.Counter(); names=[]
        for s,o,g,t,b in vols(d):
            if t in(1,2,0xf0): continue
            nm='';m=None;unk=''
            for st,x in sections(b):
                if st in(0x10,0x12): m=MT.get(pe(x),pe(x))
                elif st==0x15: nm=x.decode('utf-16le','ignore').strip('\0')
                elif isinstance(st,str): unk=st
            c[(t,m or unk)]+=1; names.append((hex(2**32-len(d)+o),hex(t),m or unk,nm or g))
        print('==',fn,dict(c)); open(fn+'.list','w').write('\n'.join(map(str,names)))
