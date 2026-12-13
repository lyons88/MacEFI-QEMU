import sys,os
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0]=[R+'/tools',R+'/c2e']; os.makedirs(R+'/c2e/acpi',exist_ok=True)
import ffs,acpiscan
d=open(R+'/vm/IM71.fd','rb').read()
def rec(x,g,depth=0):
    for s,o,g2,t,b in ffs.vols(x): yield g2,t,b,o
seen=set(); out=[]
for g,t,b,o in rec(d,''):
    for st,x in ffs.sections(b):
        r=[]; acpiscan.scan(g[:8],x,r)
        for q in r: out.append(q+(hex(o),st))
for i,q in enumerate(out):
    print(q[0],'ffs@'+q[8],'sec',q[9],'off',q[1],q[2],q[3],q[4],'len',q[5],'sum',q[6]); open(R+'/c2e/acpi/%02d-%s-%s.aml'%(i,q[2],q[4] or 'x'),'wb').write(q[7])
