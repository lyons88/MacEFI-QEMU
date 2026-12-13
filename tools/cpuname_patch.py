#!/usr/bin/env python3
"""cpuname_patch.py IN OUT [NAME [NAME4]]
Mac OS X 10.10 AppleSystemInfo (the list of CPU names that System Information and About This Mac use): shows NAME instead of
"Intel Core 2 Duo" for processor type 0301h with 2 cores. Default NAME: Intel Core 2 Extreme X9000.
With 4 cores the stock list has no name at all; NAME4 (default Intel Core 2 Extreme QX9300) takes over the row of the one-core Core 2 Solo. Sign OUT again afterwards.
The new names go into the tails of two error messages that are far longer than they need to be; nothing else moves. IN is not changed."""
import sys,struct
OLD=b'Intel Core 2 Duo\0'; MSG=b'cpu-type data length incorrect size, expect 2, received %d\0'; SHORT=b'cpu-type data length %d\0'
MSG4=b'CopyPropertyAsData called with NULL variableNameRef or value.\0'; SHORT4=b'CopyPropertyAsData: NULL ref\0'
def slice_(d,o,n):
    b64=struct.unpack_from('<I',d,o)[0]==0xfeedfacf; assert b64 or struct.unpack_from('<I',d,o)[0]==0xfeedface
    nc=struct.unpack_from('<I',d,o+16)[0]; q=o+(32 if b64 else 28); secs=[]
    for _ in range(nc):
        c,z=struct.unpack_from('<II',d,q)
        if c==(0x19 if b64 else 1):
            k=struct.unpack_from('<I',d,q+(64 if b64 else 48))[0]
            for j in range(k):
                s=q+(72+80*j if b64 else 56+68*j); a,sz,f=struct.unpack_from('<QQI' if b64 else '<III',d,s+32); secs.append((a,sz,f,bytes(d[s:s+16]).strip(b'\0')))
        q+=z
    va=lambda f:next(a+f-(o+g) for a,sz,g,_ in secs if o+g<=f<o+g+sz)
    e=o+n; i=d.find(OLD,o,e); m=d.find(MSG,o,e); assert i>0 and m>0 and d.find(OLD,i+1,e)<0 and d.find(MSG,m+1,e)<0
    room=len(MSG)-len(SHORT); assert len(NAME)+1<=room,'name too long: at most %d letters'%(room-1)
    d[m:m+len(MSG)]=(SHORT+NAME+b'\0').ljust(len(MSG),b'\0'); new=va(m+len(SHORT)); f='<Q' if b64 else '<I'; w=8 if b64 else 4; hits=0
    # majorMinor table rows: major, minor, cores, (pad), marketing name, technical name
    row=struct.pack('<III',3,1,2)+(b'\0'*4 if b64 else b'')+struct.pack(f,va(i))*2
    p=d.find(row,o,e); assert p>0 and d.find(row,p+1,e)<0
    at=p+len(row)-2*w; d[at:at+2*w]=struct.pack(f,new)*2
    m=d.find(MSG4,o,e); assert m>0 and d.find(MSG4,m+1,e)<0 and len(SHORT4)+len(NAME4)+1<=len(MSG4),'4-core name too long'
    q=p-len(row); solo=struct.pack('<III',3,1,1); assert d[q:q+12]==solo
    d[m:m+len(MSG4)]=(SHORT4+NAME4+b'\0').ljust(len(MSG4),b'\0'); d[q:q+12]=struct.pack('<III',3,1,4); at=q+len(row)-2*w; d[at:at+2*w]=struct.pack(f,va(m+len(SHORT4)))*2
    print('x86_64' if b64 else 'i386','name at %#x, row at %#x'%(new,va(p)))
if __name__=='__main__':
    if len(sys.argv)<3: sys.exit(__doc__)
    NAME=(sys.argv[3] if len(sys.argv)>3 else 'Intel Core 2 Extreme X9000').encode(); NAME4=(sys.argv[4] if len(sys.argv)>4 else 'Intel Core 2 Extreme QX9300').encode(); d=bytearray(open(sys.argv[1],'rb').read())
    assert struct.unpack_from('>I',d)[0]==0xcafebabe
    for k in range(struct.unpack_from('>I',d,4)[0]): _,_,o,n,_=struct.unpack_from('>5I',d,8+20*k); slice_(d,o,n)
    open(sys.argv[2],'wb').write(d)
