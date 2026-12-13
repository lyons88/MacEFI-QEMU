#!/usr/bin/env python3
"""boot.py <image> <secs> [--disk FILE] [--cd FILE] [--option] [--window] [--shots N] : boot with disks and a USB keyboard.
--option holds the Option key (boot picker). --window opens a QEMU window. Disks are opened read-only (writes go to a temporary overlay).
Pictures: logs/<image>-shot<N>.ppm. COM1: logs/<image>.com1"""
import sys,os,time,argparse
a=argparse.ArgumentParser(); a.add_argument('image'); a.add_argument('secs',type=float); a.add_argument('--disk'); a.add_argument('--cd'); a.add_argument('--usb'); a.add_argument('--cores',type=int,default=2,choices=(1,2,4),help='default 2, as in a real iMac7,1'); a.add_argument('--hd',help='hard disk that keeps its changes'); a.add_argument('--ram',type=int,default=6,choices=(2,4,6,8),help='GB, default 6'); a.add_argument('--option',action='store_true'); a.add_argument('--window',action='store_true'); a.add_argument('--shots',type=int,default=4); a,more=a.parse_known_args()
os.environ.setdefault('MACEFI_HDA','1'); R0=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def fmt(f): return {'dmg':'dmg','qcow2':'qcow2'}.get(f.rsplit('.',1)[-1].lower(),'raw')
def drv(i,f,ro): return ['-drive','if=none,id=%s,format=%s,%s,file=%s'%(i,fmt(f),'readonly=on' if ro else 'snapshot=on',f.replace(',',',,'))]
x=['-qmp','unix:/tmp/macefi-ctl-%s.sock,server,nowait'%a.image,'-no-reboot','-no-shutdown','-serial','file:%s/logs/%s.com1'%(R0,a.image),'-device','usb-kbd,bus=u1.0,port=1','-device','usb-mouse,bus=u1.0,port=2']
if a.disk: x+=drv('hd',a.disk,0)+['-device','ide-hd,bus=ide.0,drive=hd']
if a.cd: x+=drv('cd',a.cd,1)+['-device','ide-cd,bus=ide.1,drive=cd']
os.environ['MACEFI_RAM']=str(a.ram*1024)
if a.ram==8 and a.image=='IM71': os.environ.setdefault('MACEFI_ROM',R0+'/vm/IM71-8GB.fd')      # Apple's ROM stops at 6 GB
x+=['-smp','%d,sockets=1,cores=%d,threads=1'%(a.cores,a.cores)]
if a.ram>2: os.environ['MACEFI_LOWMEM']='0xc0000000'      # where Apple's firmware ends low memory with 4 GB or more
if a.hd:
    x+=['-drive','if=none,id=hd2,format=%s,file=%s'%(fmt(a.hd),a.hd.replace(',',',,')),'-device','ide-hd,bus=ide.3,drive=hd2','-netdev','user,id=net0','-device','e1000-82545em,netdev=net0,bus=pcie.0,addr=19.0']
    x.remove('-no-reboot'); x.remove('-no-shutdown')         # an installer restarts the Mac; Shut Down closes the window
if a.image.startswith('MM31'): x+=['-netdev','user,id=eth','-device','mcp79-eth,netdev=eth,bus=pcie.0,addr=0a.0']      # the Mini's own Ethernet
if a.usb: x+=drv('us',a.usb,0)+['-device','usb-storage,bus=u2.0,port=1,drive=us']
src=open(R0+'/tools/run.py').read().split("q('qmp_capabilities')")[0]
src=src.replace("'-machine','q35'","'-machine','q35,i8042=off,vmport=off'")      # USB keyboard and mouse only, as in the iMac
if not os.environ.get('MACEFI_DEBUG'): src=src.replace("'guest_errors,unimp,int,cpu_reset','-trace','pci_cfg_*'","'cpu_reset'")      # full CPU logging makes Mac OS X crawl
if a.window: src=src.replace("'-display','none'","'-display','cocoa,zoom-to-fit=on','-name',''+a.image+' firmware'")
sys.argv=['run.py',a.image,str(a.secs)]+x+more; A=a
exec(src.replace('os.path.abspath(__file__)',repr(os.path.abspath(__file__))))
q('qmp_capabilities'); t=time.time(); up=False; shot=1
def colours(f):
    try: x=open(f,'rb').read().split(b'\n',3)[3]; return len({x[i:i+3] for i in range(0,len(x),21)})
    except (OSError,IndexError): return 0
def key(d): return q('input-send-event',events=[{'type':'key','data':{'down':d,'key':{'type':'qcode','data':'alt'}}}])
while time.time()-t<A.secs and p.poll() is None:
    e=time.time()-t
    if A.option and not up and e>4 and int(e*2)%2==0:      # repeated: the keyboard appears only once USB is up
        key(True)
        if int(e)%3==0: h(f'screendump "{R}/logs/{n}-now.ppm"'); up=colours(f'{R}/logs/{n}-now.ppm')>40
        if up: key(False); print('picker up after %.0f s, Option released'%e,flush=True)
    if shot<=A.shots and e>=A.secs*shot/A.shots-1.5: h(f'screendump "{R}/logs/{n}-shot{shot}.ppm"'); shot+=1
    time.sleep(.25)
if p.poll() is None: print(next((x for x in h('info registers').split('\n') if 'IP=' in x),'').strip()); q('quit')
p.wait(); os.path.exists(sk) and os.unlink(sk)
