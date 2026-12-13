#!/usr/bin/env python3
"""cpuid_patch.py IN.fd OUT.fd
iMac7,1 firmware, modules 62d171cb and 91538ac9: they cut the CPU signature to (EAX >> 4) & 3FFh, which drops the extended
model. A Penryn (1067x: X9000, T9x00) turns into 067h, a Pentium III, so its bus speed and ratio are read the Pentium III
way: 66 MHz x 5 = 330 MHz in SMBIOS, and Mac OS X shows 333 MHz. The patch makes 067h into 06Fh, the Core 2 these modules
know. 06Fh (T7700, X7900) stays as it is. IN.fd is never changed."""
import sys,os,uuid
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from c2e_patch import replace_module,fix_volume,check_volume
h=bytes.fromhex
EBX=h('81e3ff030000'),h('83cb08 0fb6db')                       # and ebx,3ffh -> or ebx,8 / movzx ebx,bl
R11=h('448b5c2420 41c1eb04 4181e3ff030000'),h('8b442420 c1e804 0c08 440fb6d8 0f1f00')      # same for r11d, by way of eax
P={'62d171cb-78cd-4480-8678-c6a2a797a8de':((0x3fb,)+R11,(0x605,)+EBX),'91538ac9-a5d3-4def-9a70-28a087defa79':((0x6bf,)+EBX,(0x8c5,)+EBX)}
def patch(r):
    for g,l in P.items():
        def fn(p):
            for at,old,new in l: assert len(old)==len(new) and bytes(p[at:at+len(old)])==old,'unexpected bytes at %#x'%at; p[at:at+len(new)]=new
        replace_module(r,uuid.UUID(g).bytes_le,fn)
    fix_volume(r,0)
if __name__=='__main__':
    if len(sys.argv)!=3: sys.exit(__doc__)
    s,d=sys.argv[1:]; assert os.path.abspath(s)!=os.path.abspath(d); r=bytearray(open(s,'rb').read()); assert check_volume(r,0)
    patch(r); assert check_volume(r,0); open(d,'wb').write(r); print('written',d)
