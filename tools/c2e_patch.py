#!/usr/bin/env python3
"""c2e_patch.py IN.fd OUT.fd [--x9000 RATIO:VID] [--x7900 RATIO:VID] [--only-fix]
Patch the iMac7,1 firmware's CPU power driver (FFS f7731b4c) for a Core 2 Extreme.
 1. CPUID 1067x: do not write 10627h (ratio 6) to MSR 194h. This alone is --only-fix.
 2. If the CPU's name says "Extreme": top step = RATIO x 200 MHz at 0.7125 V + VID x 12.5 mV, 44 W. Other CPUs are unchanged.
Defaults 16:0x2b (3.2 GHz, 1.25 V) and 15:0x2f (3.0 GHz, 1.30 V). The voltages are starting guesses, not measured.
VID can be "own": use the voltage the chip itself asks for at its rated speed.
IN.fd is never changed."""
import sys,struct,zlib,argparse,uuid,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import ffs,eficomp
G=uuid.UUID('f7731b4c-58a2-4df4-8980-5645d39ece58').bytes_le
def fix_volume(r,s):
    ln=struct.unpack_from('<Q',r,s+32)[0]; hl=struct.unpack_from('<H',r,s+48)[0]
    struct.pack_into('<I',r,s+8,zlib.crc32(bytes(r[s+hl:s+ln]))); struct.pack_into('<H',r,s+50,0)
    struct.pack_into('<H',r,s+50,-sum(struct.unpack_from('<%dH'%(hl//2),r,s))&0xffff)
def check_volume(r,s):
    ln=struct.unpack_from('<Q',r,s+32)[0]; hl=struct.unpack_from('<H',r,s+48)[0]
    return struct.unpack_from('<I',r,s+8)[0]==zlib.crc32(bytes(r[s+hl:s+ln])) and sum(struct.unpack_from('<%dH'%(hl//2),r,s))&0xffff==0
def replace_module(r,guid,fn):
    """run fn(bytearray pe) on the module's PE image; same file size, so nothing else moves"""
    o=r.find(guid); assert o>0 and r.find(guid,o+1)<0,'module not found exactly once'
    z=int.from_bytes(r[o+20:o+23],'little'); S=o+24; sz=int.from_bytes(r[S:S+3],'little'); assert r[S+3]==1 and r[S+8]==1 and sz==z-24
    raw=bytes(r[S+9:S+sz]); d=None
    for pb in(5,4):
        try:
            d=ffs.tiano(raw,pb)
            if len(d)==struct.unpack_from('<I',r,S+4)[0]: break
        except Exception: d=None
    assert d; d=bytearray(d); i=d.find(b'MZ'); pe=d[i:]; n=len(pe); fn(pe); assert len(pe)==n; d[i:]=pe
    c=eficomp.compress(bytes(d),pb); assert ffs.tiano(c,pb)==bytes(d); room=sz-9; assert len(c)<=room,'does not fit: %d > %d'%(len(c),room)
    r[S+9:S+sz]=c+bytes(room-len(c))
    assert r[o+19]&0x40; r[o+17]=-(sum(r[o:o+17])+sum(r[o+18:o+23])+sum(r[S:o+z]))&0xff
def cpu_patch(a):
    def fn(p):
        def put(at,old,new):
            assert len(old)==len(new) and bytes(p[at:at+len(old)])==old,'unexpected bytes at %#x'%at; p[at:at+len(new)]=new
        rel=lambda frm,to: struct.pack('<i',to-frm)
        put(0x220d,b'\x72\x1f',b'\xeb\x1f')                     # never force ratio 6 on 1067x
        if a.only_fix: return
        put(0xff4,b'\x83\xe1\x0f',b'\x83\xe1\x1f')             # the MHz column kept only 4 bits of the ratio: x16 came out as 0 MHz
        put(0x7cb,b'\x75\x6b',b'\xeb\x6b'); put(0x85e,b'\x75\x6b',b'\xeb\x6b')      # Dothan and Yonah setup: not possible in this socket, so its space is free
        isx=0x7cd; k=b'\x50\x53\xb8\x03\x00\x00\x80\x0f\xa2\x3d\x29\x32\x20\x45\x5b\x58\xc3'      # name bytes 16..19 == ")2 E"
        p[isx:isx+len(k)]=k
        def top(at,back,power0,pw,fid,vid,ratio,v,half=0):             # a step limit hook: registers kept except cx
            c=b'\xe8'+rel(at+5,isx)+b'\x66\xb9'+struct.pack('<H',power0)+b'\x75'+bytes([0x16+(7 if half else 0)-(9 if v is None else 0)])
            for addr,val in((fid,ratio),(vid,v)):
                if val is None: continue                                  # keep the chip's own voltage
                c+=b'\x66\xc7\x05'+rel(at+len(c)+9,addr)+struct.pack('<H',val)
            if half: c+=b'\xc6\x05'+rel(at+len(c)+7,half)+b'\0'          # the rated top was a half ratio (9.5x), RATIO is whole
            c+=b'\x66\xb9'+struct.pack('<H',44000); c+=b'\x66\x89\x0d'+rel(at+len(c)+7,pw); c+=b'\xe9'+rel(at+len(c)+5,back)
            p[at:at+len(c)]=c; return at+len(c)
        e=top(0x7e0,0x22bb,0x7d00,0x6778,0x676c,0x6760,*a.x9000,*([0x677e] if a.half else [])); assert e<=0x838
        e=top(0x860,0x3087,0x88b8,0x67a8,0x679c,0x6790,*a.x7900)
        c=b'\xe8'+rel(e+5,isx)+b'\x0f\x84'+rel(e+11,0x3018)+b'\x25\x3f\x0f\x00\x00'+b'\xe9'+rel(e+21,0x3006); p[e:e+21]=c; assert e+21<=0x8cb
        put(0x22b2,bytes.fromhex('66c705bd440000007d'),b'\xe9'+rel(0x22b7,0x7e0)+b'\x90'*4)
        put(0x307e,bytes.fromhex('66c70521370000b888'),b'\xe9'+rel(0x3083,0x860)+b'\x90'*4)
        put(0x3001,bytes.fromhex('253f0f0000'),b'\xe9'+rel(0x3006,e))                  # Extreme: leave MSR 194h alone
    return fn
def step(s): x,v=s.split(':'); x=int(x,0); v=None if v=='own' else int(v,0); assert 6<=x<=17 and (v is None or 0<v<=0x2f),'ratio 6..17, VID up to 2fh (1.30 V)'; return x,v
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('src'); a.add_argument('dst')
    a.add_argument('--x9000',type=step,default=(16,0x2b)); a.add_argument('--x7900',type=step,default=(15,0x2f)); a.add_argument('--half',action='store_true',help='for a chip rated at a half ratio, such as the QX9300'); a.add_argument('--only-fix',action='store_true'); a=a.parse_args()
    assert os.path.abspath(a.src)!=os.path.abspath(a.dst); r=bytearray(open(a.src,'rb').read()); assert check_volume(r,0),'input volume checksum is wrong'
    replace_module(r,G,cpu_patch(a)); fix_volume(r,0); assert check_volume(r,0); open(a.dst,'wb').write(r); print('written',a.dst)
