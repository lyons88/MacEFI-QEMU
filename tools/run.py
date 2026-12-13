#!/usr/bin/env python3
"""run.py <image> [secs] [extra qemu args...]: boot, sample EIP, dump registers/stack/code at the end (gdbstub-free, via QMP)."""
import sys,os,subprocess,time,json,socket,collections,re
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); n=sys.argv[1]; secs=float(sys.argv[2]) if len(sys.argv)>2 else 6; extra=sys.argv[3:]
Q=os.environ.get('MACEFI_QEMU',R+'/qemu/qemu-system-x86_64'); sk='/tmp/macefi-%d.sock'%os.getpid(); os.makedirs(R+'/nvram',exist_ok=True)
B={'IM71':'m72','MBP31':'m75','MM31':'k88'}   # SMC board code name; the firmware makes the board ID from it: first 4 bytes XOR 99 14 be c8 -> Mac-F22C86C8
if n.startswith('MM31'): os.environ['MACEFI_MCP79']='1'     # Mac mini 3,1: Nvidia MCP79
log=f'{R}/logs/{n}.trace'
# MACEFI_GPU=vga: plain VGA card. Default: Radeon HD 5770 (68b8) with gpu/5770-apple.rom, which Apple's AMD drivers run on.
# The older test card: MACEFI_GPUID=0x68ba MACEFI_GPUROM=gpu/juniper-efi.rom
GPU='VGA,bus=peg' if os.environ.get('MACEFI_GPU')=='vga' else 'radeon-juniper,bus=peg,x-device-id='+os.environ.get('MACEFI_GPUID','0x68b8')+',romfile='+os.environ.get('MACEFI_GPUROM',R+'/gpu/5770-apple.rom')+',bar64=on,bar_mb=256,vram_mb=1024'
if os.environ.get('MACEFI_GPU',('nvac' if n.startswith('MM31') else ''))=='nvac': GPU='nv-mcp79-gpu,bus=peg'      # the Mini's own 9400M
if os.path.exists(log): os.unlink(log)
# The CPU's speed registers: 3 T7700 2.4 GHz (stock iMac7,1), 1 X7900, 2 X9000, 4 QX9300. MACEFI_XE='' turns them off.
if n in B or os.environ.get('MACEFI_BOARD'): os.environ.setdefault('MACEFI_XE','3')
if os.environ.get('MACEFI_XE')=='': del os.environ['MACEFI_XE']
# The SMC key Mac OS X asks for: one line, 64 characters, in osk.txt next to the tools folder. You supply it; it is never logged.
try: OSK=open(R+'/osk.txt').read().strip('\r\n')
except OSError: OSK=''
if OSK and len(OSK)!=64: sys.exit('osk.txt must hold exactly 64 characters, found %d'%len(OSK))
OSK=',osk='+OSK.replace(',',',,') if OSK else ''
MINI=n.startswith('MM31')
USB=['-device','ich9-usb-ehci1,id=u1,addr=04.1,multifunction=on','-device','pci-ohci,masterbus=u1.0,firstport=0,num-ports=5,addr=04.0,multifunction=on','-device','ich9-usb-ehci2,id=u2,addr=06.1,multifunction=on','-device','pci-ohci,masterbus=u2.0,firstport=0,num-ports=6,addr=06.0,multifunction=on'] if MINI else [
 '-device','ich9-usb-ehci1,id=u1,addr=1d.7,multifunction=on','-device','ich9-usb-uhci1,masterbus=u1.0,firstport=0,addr=1d.0,multifunction=on','-device','ich9-usb-uhci2,masterbus=u1.0,firstport=2,addr=1d.1,multifunction=on','-device','ich9-usb-uhci3,masterbus=u1.0,firstport=4,addr=1d.2,multifunction=on','-device','ich9-usb-ehci2,id=u2,addr=1a.7,multifunction=on','-device','ich9-usb-uhci4,masterbus=u2.0,firstport=0,addr=1a.0,multifunction=on','-device','ich9-usb-uhci5,masterbus=u2.0,firstport=2,addr=1a.1,multifunction=on']
p=subprocess.Popen([Q,'-L','/opt/homebrew/opt/qemu/share/qemu','-accel','tcg','-machine','q35','-cpu',os.environ.get('MACEFI_CPU','core2duo,-hypervisor'),'-m',os.environ.get('MACEFI_RAM','2048'),'-bios',os.environ.get('MACEFI_ROM',f'{R}/vm/{n}.fd'),'-display','none','-vga','none','-device','ioh3420,id=peg,bus=pcie.0,addr=%s,slot=1,chassis=1'%('10.0' if n.startswith('MM31') else '1.0'),'-device',GPU,'-device','ich9-intel-hda,addr='+('08.0' if MINI else '1b.0'),'-audiodev',os.environ.get('MACEFI_AUDIO','none')+',id=snd','-device','hda-alc885,audiodev=snd',*USB,'-net','none',
  '-device','isa-applesmc'+OSK,'-qmp',f'unix:{sk},server,nowait','-d','guest_errors,unimp,int,cpu_reset','-trace','pci_cfg_*','-D',log]+extra,stderr=open(f'{R}/logs/{n}.post','w'),env=dict(os.environ,MACEFI_POST='1',**({'MACEFI_BOARD':B[n]} if n in B else {}),MACEFI_SPI='1',MACEFI_NVRAM=os.environ.get('MACEFI_NVRAM',f'{R}/nvram/{n}.nvram'),MACEFI_SMC='1',**({'MACEFI_MMIO':'1'} if os.environ.get('MMIO') else {})))
for _ in range(50):
    try: s=socket.socket(socket.AF_UNIX); s.connect(sk); break
    except OSError: time.sleep(.1)
f=s.makefile('rw')
f.readline()
def q(c,**a):
    f.write(json.dumps({'execute':c,'arguments':a})+'\n'); f.flush()
    while True:
        r=json.loads(f.readline())
        if 'return' in r or 'error' in r: return r.get('return',r.get('error'))
def h(c): return q('human-monitor-command',**{'command-line':c})
q('qmp_capabilities'); time.sleep(secs); C=collections.Counter()
for _ in range(60):
    r=h('info registers'); m=re.search(r'[RE]IP=(\w+)',r); C[m.group(1) if m else '?']+=1; time.sleep(.01)
q('stop')
if os.environ.get('MEMDUMP'): h('pmemsave 0x7e000000 0x2000000 "%s"'%os.environ['MEMDUMP'])
print('APS',re.findall(r'(CPU#\d+|[RE]IP=\w+|SMM=\d HLT=\d)',h('info registers -a')),flush=True); r=h('info registers'); print('\n'.join(r.split('\n')[:9]))
g=lambda x:int(re.search(x+r'=(\w+)',r).group(1),16)
ip,sp=g('[RE]IP'),g('[RE]SP'); print('hot EIPs',C.most_common(8))
print(h(f'x/12i {ip:#x}')); st=h(f'x/96wx {sp:#x}')
w=[int(x,16) for l in st.split('\n') if ':' in l for x in l.split(':')[1].split()]
print('possible return addresses:',[hex(x) for x in w if 0xfff90000<=x<0xffffffff or 0x70000000<=x<0x80000000][:24])
print(st[:900]); h(f'screendump {R}/logs/{n}.ppm'); q('quit'); p.wait(); os.path.exists(sk) and os.unlink(sk)
print('POST:',' '.join(l.split()[1] for l in open(f'{R}/logs/{n}.post') if l.startswith('POST')))
print('log:'); print(''.join(open(f'{R}/logs/{n}.post').readlines()[-60:])); print('trace lines',sum(1 for _ in open(log)))
