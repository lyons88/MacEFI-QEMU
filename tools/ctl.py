#!/usr/bin/env python3
"""ctl.py <image> <command>... : drive a boot.py machine. key:right  move:DX,DY  click  wait:SECS  shot:FILE  hmp:COMMAND"""
import sys,json,socket,time
s=socket.socket(socket.AF_UNIX); s.connect('/tmp/macefi-ctl-%s.sock'%sys.argv[1]); f=s.makefile('rw'); f.readline()
def q(c,**a):
    f.write(json.dumps({'execute':c,'arguments':a})+'\n'); f.flush()
    while True:
        r=json.loads(f.readline())
        if 'return' in r or 'error' in r: return r.get('return',r)
ev=lambda *e:q('input-send-event',events=list(e)); q('qmp_capabilities')
for c in sys.argv[2:]:
    k,_,v=c.partition(':')
    if k=='key': [(ev({'type':'key','data':{'down':d,'key':{'type':'qcode','data':v}}}),time.sleep(.15)) for d in(True,False)]
    elif k=='move':
        x,y=map(int,v.split(',')); n=max(abs(x),abs(y))//8+1
        for i in range(n): ev(*[{'type':'rel','data':{'axis':a,'value':(t*(i+1))//n-(t*i)//n}} for a,t in(('x',x),('y',y))]); time.sleep(.03)
    elif k=='click': [(ev({'type':'btn','data':{'down':d,'button':'left'}}),time.sleep(.15)) for d in(True,False)]
    elif k=='wait': time.sleep(float(v))
    elif k=='shot': q('screendump',filename=v)
    elif k=='hmp': print(q('human-monitor-command',**{'command-line':v}))
