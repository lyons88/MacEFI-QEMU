import sys,struct
M={0x14c:'IA32',0x8664:'X64',0xebc:'EBC',0x200:'IA64'}; C={0:'x86 BIOS',1:'Open Firmware',3:'EFI'}
for fn in sys.argv[1:]:
    try: d=open(fn,'rb').read()
    except Exception as e: print(fn,e); continue
    o=0; out=[]
    while o+0x1c<len(d) and d[o:o+2]==b'\x55\xaa':
        p=o+struct.unpack('<H',d[o+0x18:o+0x1a])[0]
        if d[p:p+4]!=b'PCIR': out.append('bad PCIR'); break
        v,i=struct.unpack('<HH',d[p+4:p+8]); ln=struct.unpack('<H',d[p+16:p+18])[0]*512; ct,ind=d[p+20],d[p+21]
        s=f'{C.get(ct,ct)} {v:04x}:{i:04x} off {o:#x} len {ln:#x}'
        if ct==3:
            sig,sub,mt,comp=struct.unpack('<IHHH',d[o+4:o+14]); s+=f' machine {M.get(mt,hex(mt))} subsys {sub:#x} compressed {comp}'
        out.append(s); o+=ln
        if ind&0x80 or not ln: break
    if out: print(fn,len(d)); [print('   ',x) for x in out]
