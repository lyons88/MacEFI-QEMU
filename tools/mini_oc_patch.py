#!/usr/bin/env python3
"""mini_oc_patch.py IN.fd OUT.fd [--vid N]
Mac mini 3,1 firmware (patched with quad_patch.py or not) with a Core 2 Extreme QX9300: adds speed steps above the rated 2.53 GHz.
  new      3.60 3.47 3.20 2.93 2.67 GHz (13.5, 13, 12, 11 and 10 x 266 MHz)
  Apple's  2.53 2.40 2.13 1.86 1.60 GHz, speeds and voltages unchanged
Only if the CPU's name says "Extreme" and its rated ratio is 9.5; other Penryn CPUs keep Apple's steps. An Extreme also no longer gets
Apple's write to MSR 194h (its rated ratio as the limit).
--vid: voltage asked for at 3.6 GHz, 0.7125 V + N x 12.5 mV, at most 2fh (1.30 V). Default 2bh (1.25 V). The steps in between rise
evenly from the chip's own voltage at 2.53 GHz. THESE VOLTAGES ARE GUESSES: 3.6 GHz is 42% over the rating, never tried on a real chip.
The code takes the place of the setup for Merom CPUs (family 6Fx), which the Mini 3,1 never had: one of those would not boot.
IN.fd is never changed."""
import sys,os,struct,uuid,zlib,argparse
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import ffs,eficomp
from c2e_patch import fix_volume,check_volume
G=uuid.UUID('f7731b4c-58a2-4df4-8980-5645d39ece58').bytes_le          # the CPU power driver
AT,FLEX,STEPS,VID=0x2598,0x12,0x23,0xc8
CODE=bytes.fromhex('''
31c0c353b8030000800fa23d293220455bc35152e8eaffffff5a597405e9641b0000c3524883ec20e86ff9ffff4883c4204158e8cbffffff0f85ad0000006641
837814490f85a1000000450fb7480841ba0c0000004529ca0f8e8d0000004183fa05760641ba05000000450fb7581266450150084489c9c1e1044489d2c1e204
4c01c2f3410f6f0408f30f7f040a664401140a83e91075eb31c94983c01066418908488d15450000000fb6044a66418940040fb6544a0169c29406000005007d
00006641894006b82b0000004429d8790231c00fafc283c007c1e8034401d86641894002ffc14439d172af31c0c34d080d070c050b030a01''')
SOURCE=r'''
.intel_syntax noprefix
.text
# replaces 2598..2697, the Merom setup
start:  xor eax, eax
        ret
isx:    push rbx
        mov eax, 0x80000003
        cpuid
        cmp eax, 0x45203229
        pop rbx
        ret
# in place of the write to MSR 194h
flex:   push rcx
        push rdx
        call isx
        pop rdx
        pop rcx
        je 1f
        jmp start+(0x411e-0x2598)
1:      ret
# in place of the function that finishes the step list (rdx = list)
steps:  push rdx
        sub rsp, 0x20
        call start+(0x1f34-0x2598)
        add rsp, 0x20
        pop r8
        call isx
        jne 9f
        cmp word ptr [r8+0x14], 0x49
        jne 9f
        movzx r9d, word ptr [r8+8]
        mov r10d, 12
        sub r10d, r9d
        jle 9f
        cmp r10d, 5
        jbe 2f
        mov r10d, 5
2:      movzx r11d, word ptr [r8+0x12]
        add word ptr [r8+8], r10w
        mov ecx, r9d
        shl ecx, 4
        mov edx, r10d
        shl edx, 4
        add rdx, r8
3:      movdqu xmm0, [r8+rcx]
        movdqu [rdx+rcx], xmm0
        add word ptr [rdx+rcx], r10w
        sub ecx, 16
        jnz 3b
        xor ecx, ecx
4:      add r8, 16
        mov word ptr [r8], cx
        lea rdx, [rip+list]
        movzx eax, byte ptr [rdx+2*rcx]
        mov word ptr [r8+4], ax
        movzx edx, byte ptr [rdx+2*rcx+1]
        imul eax, edx, 1684
        add eax, 32000
        mov word ptr [r8+6], ax
        mov eax, 0x2b
        sub eax, r11d
        jns 5f
        xor eax, eax
5:      imul eax, edx
        add eax, 7
        shr eax, 3
        add eax, r11d
        mov word ptr [r8+2], ax
        inc ecx
        cmp ecx, r10d
        jb 4b
9:      xor eax, eax
        ret
list:   .byte 0x4d,8, 0x0d,7, 0x0c,5, 0x0b,3, 0x0a,1
end:
.globl flex, steps, end
'''
def patch(p,vid):
    def put(at,old,new):
        assert len(old)==len(new) and bytes(p[at:at+len(old)])==old,'unexpected bytes at %#x'%at; p[at:at+len(new)]=new
    c=bytearray(CODE); assert c[VID]==0x2b; c[VID]=vid
    old=bytes.fromhex('4883ec28488d15c5160000'); assert bytes(p[AT:AT+len(old)])==old,'not the driver I know'
    p[AT:AT+0x100]=c+bytes(0x100-len(c))
    put(0x153c,b'\xe8'+struct.pack('<i',0x411e-0x1541),b'\xe8'+struct.pack('<i',AT+FLEX-0x1541))
    put(0x39f0,struct.pack('<Q',0x10001f34),struct.pack('<Q',0x10000000+AT+STEPS))
def run(r,vid):
    o=r.find(G); assert o>0 and r.find(G,o+1)<0; z=int.from_bytes(r[o+20:o+23],'little'); S=o+24; sz=int.from_bytes(r[S:S+3],'little'); assert r[S+3]==1 and r[S+8]==1 and sz==z-24
    d=bytearray(ffs.tiano(bytes(r[S+9:S+sz]),5)); assert len(d)==struct.unpack_from('<I',r,S+4)[0]
    assert d[3]==2 and d[4:8]==b'\xb0\xcd\x1b\xfc'; h=struct.unpack_from('<H',d,20)[0]; assert struct.unpack_from('<I',d,24)[0]==zlib.crc32(bytes(d[h:]))
    i=d.find(b'MZ'); p=d[i:]; n=len(p); patch(p,vid); assert len(p)==n; d[i:]=p; struct.pack_into('<I',d,24,zlib.crc32(bytes(d[h:])))
    c=eficomp.compress(bytes(d),5); assert ffs.tiano(c,5)==bytes(d); room=sz-9; assert len(c)<=room,'does not fit: %d > %d'%(len(c),room); print('compressed %d of %d bytes'%(len(c),room))
    r[S+9:S+sz]=c+bytes(room-len(c)); assert r[o+19]&0x40; r[o+17]=-(sum(r[o:o+17])+sum(r[o+18:o+23])+sum(r[S:o+z]))&0xff
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('src'); a.add_argument('dst'); a.add_argument('--vid',type=lambda s:int(s,0),default=0x2b)
    a=a.parse_args(); assert 0<a.vid<=0x2f,'at most 2fh (1.30 V)'; assert os.path.abspath(a.src)!=os.path.abspath(a.dst)
    r=bytearray(open(a.src,'rb').read()); o=r.find(G); v=r.rfind(b'_FVH',0,o)-40; assert v>=0 and v+struct.unpack_from('<Q',r,v+32)[0]>o and check_volume(r,v)
    run(r,a.vid); fix_volume(r,v); assert check_volume(r,v); open(a.dst,'wb').write(r); print('written',a.dst)
