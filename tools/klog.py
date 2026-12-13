#!/usr/bin/env python3 -I
"""klog.py <memory dump> : print the Mac OS X kernel's messages found in a guest memory dump"""
import re,sys
d=open(sys.argv[1],'rb').read(); seen=set()
for m in re.finditer(rb'panic\(cpu \d[^\0]{20,3000}',d): print('#### panic at',hex(m.start())); print(m.group().decode('latin1')); break
for m in re.finditer(rb'Darwin Kernel Version [^%\0]{10,}',d):
    a=d.rfind(b'\0',0,m.start())+1; b=d.find(b'\0',m.start()); t=d[a:b]
    if t.count(b'\n')>4 and t not in seen: seen.add(t); print('#### log at',hex(a)); print(t.decode('latin1')[-6000:])
