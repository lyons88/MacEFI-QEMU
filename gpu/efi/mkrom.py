#!/usr/bin/env python3
"""mkrom.py <in.obj> <card.rom> <out.rom> : link one x86-64 COFF object into an EFI driver and append it to a card's option ROM"""
import sys,struct
o=open(sys.argv[1],'rb').read(); U=struct.unpack_from
mach,ns,_,sp,nsym,osz,_=U('<HHIIIHH',o,0); assert mach==0x8664; stab=sp+nsym*18
secs=[]; rva=0x1000; img=bytearray()
for i in range(ns):
    b=20+osz+i*40; name=o[b:b+8].rstrip(b'\0').decode(); vs,va,rs,rp,relp,_,nr,_,fl=U('<IIIIIIHHI',o,b+8)
    keep=name[:5] in('.text','.rdat','.data','.bss') or name[:6]=='.rdata'
    secs.append([name,rp,rs,relp,nr,fl,None])
    if keep and rs:
        while len(img)%64: img.append(0)
        secs[-1][6]=rva+len(img); img+=bytes(rs) if fl&0x80 else o[rp:rp+rs]
syms={}; com={}; i=0
def sname(b): return o[stab+U('<I',o,b+4)[0]:].split(b'\0')[0].decode() if o[b:b+4]==b'\0'*4 else o[b:b+8].rstrip(b'\0').decode()
while i<nsym:
    b=sp+i*18; v,sn,_,cl,na=U('<IhHBB',o,b+8); n=sname(b)
    if sn>0 and secs[sn-1][6] is not None: syms[i]=secs[sn-1][6]+v
    elif sn==0 and v:
        while len(img)%16: img.append(0)
        syms[i]=rva+len(img); img+=bytes(v)
    else: com[i]=n
    if n=='efi_main': entry=syms[i]
    i+=1+na
for n,rp,rs,relp,nr,fl,at in secs:
    if at is None: continue
    for k in range(nr):
        a,s,t=U('<IIH',o,relp+k*10); assert s in syms,('undefined',com.get(s)); w=at+a-rva
        if 4<=t<=9: struct.pack_into('<i',img,w,U('<i',img,w)[0]+syms[s]-(at+a+4+t-4))
        else: sys.exit('relocation type %d in %s needs a fixed address'%(t,n))
while len(img)%0x200: img.append(0)
# PE32+ header, one code+data section, empty relocation block
rel=struct.pack('<II',0x1000,8+4)+b'\0'*4; rel+=bytes(0x200-len(rel)); relrva=rva+(len(img)+0xfff&~0xfff)
hdr=bytearray(0x400); hdr[:2]=b'MZ'; struct.pack_into('<I',hdr,60,0x80)
struct.pack_into('<4sHHIIIHH',hdr,0x80,b'PE\0\0',0x8664,2,0,0,0,240,0x2022)
struct.pack_into('<HBBIIIIIQIIHHHHHHIIIIHHQQQQII',hdr,0x98,0x20b,14,0,len(img),0x200,0,entry,rva,0x10000000,0x1000,0x200,0,0,0,0,0,0,0,relrva+0x1000,0x400,0,11,0,0,0,0,0,0,16)
struct.pack_into('<II',hdr,0x98+112+5*8,relrva,12)
struct.pack_into('<8sIIIIIIHHI',hdr,0x98+240,b'.text',len(img),rva,len(img),0x400,0,0,0,0,0xe0000020)
struct.pack_into('<8sIIIIIIHHI',hdr,0x98+280,b'.reloc',12,relrva,0x200,0x400+len(img),0,0,0,0,0x42000040)
pe=bytes(hdr)+bytes(img)+rel; open(sys.argv[1].rsplit('.',1)[0]+'.efi','wb').write(pe)
rom=bytearray(open(sys.argv[2],'rb').read()); p=0
while True:
    q=p+U('<H',rom,p+24)[0]; assert rom[q:q+4]==b'PCIR'; vid,did=U('<HH',rom,q+4); l=U('<H',rom,q+16)[0]*512
    if rom[q+21]&0x80: rom[q+21]&=0x7f; p+=l; break
    p+=l
n=(0x200+len(pe)+511)//512; e=bytearray(n*512); struct.pack_into('<HHIHHH8xHH',e,0,0xaa55,n,0xef1,11,0x8664,0,0x200,0x1c)
struct.pack_into('<4sHHHHB3sHHBBH',e,0x1c,b'PCIR',vid,did,0,0x18,0,b'\0\0\3',n,0,3,0x80,0); e[0x200:0x200+len(pe)]=pe
open(sys.argv[3],'wb').write(rom[:p]+e); print('driver %d bytes, ROM %d bytes'%(len(pe),p+len(e)))
