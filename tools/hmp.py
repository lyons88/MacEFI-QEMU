"""hmp.py <image> <secs> <monitor command>... : boot, stop, run monitor commands"""
import sys,os,subprocess,time,json,socket,re
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'run.py')).read().split("q('qmp_capabilities')")[0]
n,secs,cmds=sys.argv[1],float(sys.argv[2]),sys.argv[3:]; sys.argv=['run.py',n,str(secs),'-no-reboot','-no-shutdown']+[a for a in os.environ.get('EXTRA','').split() ]
exec(src.replace('os.path.abspath(__file__)',repr(os.path.abspath(__file__))))
q('qmp_capabilities'); time.sleep(secs); q('stop')
for c in cmds: print('##',c); print(h(c).replace('\r',''))
q('quit'); p.wait(); os.path.exists(sk) and os.unlink(sk)
