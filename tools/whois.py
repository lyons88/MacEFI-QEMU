"""whois.py <image> <mem.bin> <base> <addr>... : name the loaded EFI module holding each address"""
import sys,os,struct
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,R+'/tools')
import ffs
n,mp,base=sys.argv[1],sys.argv[2],int(sys.argv[3],0); m=open(mp,'rb').read()
d=open(f'{R}/vm/{n}.fd','rb').read(); mods={}
for s,o,g,t,b in ffs.vols(d):
    name=None; pes=[]
    for st,y in ffs.sections(b):
        if st==0x15: name=bytes(y).decode('utf-16le','ignore').strip('\0')
        if st in(0x10,0x12): pes.append(bytes(y))
    for y in pes: mods[len(y)]=mods.get(len(y),[])+[(str(g),t,name,y)]
def who(a):
    p=(a-base)&~0xf
    for q in range(p,max(p-0x60000,0),-0x10):
        if m[q:q+2]==b'MZ':
            e=struct.unpack('<I',m[q+60:q+64])[0]
            if e<0x400 and m[q+e:q+e+4]==b'PE\0\0':
                sz=struct.unpack('<I',m[q+e+0x50:q+e+0x54])[0]
                if q+sz<=a-base: return None
                hdr=m[q+e:q+e+24]+m[q+e+24:q+e+48]
                for l in mods.values():
                    for g,t,nm,y in l:
                        k=struct.unpack('<I',y[60:64])[0] if y[:2]==b'MZ' else None
                        if k and y[k:k+48]==hdr: return g,hex(t),nm,hex(base+q),hex(a-base-q)
                return 'unknown',hex(base+q),hex(a-base-q)
    return None
for a in sys.argv[4:]: print(a,who(int(a,0)))
