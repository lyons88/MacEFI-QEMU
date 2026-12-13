"""Look for UART code and debug strings inside every FFS module (decompressed)."""
import sys,re,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from ffs import vols,sections,pe
G={'bb25cf6f-f1d4-11d2-9a0c-0090273fc1fd':'SerialIo protocol','a3979e64-ace8-4ddc-bc07-4d66b8fd0977':'?','269450a5-b9a0-4e5c-a1d4-f3b7a1f3b0c0':''}
import uuid; SIO=uuid.UUID('bb25cf6f-f1d4-11d2-9a0c-0090273fc1fd').bytes_le; SC=uuid.UUID('d3b36f2b-d551-11d4-9a46-0090273fc14d').bytes_le
for fn in sys.argv[1:]:
    d=open(fn,'rb').read(); b=2**32-len(d); print('=====',fn)
    for s,o,g,t,x in vols(d):
        nm=''; body=b''
        for st,y in sections(x):
            if st in(0x10,0x12): body+=y
            elif st==0x15: nm=y.decode('utf-16le','ignore').strip('\0')
        if not body: continue
        hit=[]
        for p in (0x3f8,0x2f8,0x3fd,0x2fd,0x3fb,0x402,0xe9):
            le=p.to_bytes(4,'little'); 
            for op in (b'\xba',b'\x68',b'\xb9',b'\xb8'):
                c=body.count(op+le)
                if c: hit.append(f'{op.hex()}:{p:#x}x{c}')
            c=body.count(b'\x66\xba'+le[:2])
            if c: hit.append(f'66ba:{p:#x}x{c}')
        if SIO in body: hit.append('SerialIo-GUID')
        ss=[m.decode() for m in re.findall(rb'[\x20-\x7e]{6,}',body) if re.search(rb'(?i)serial|debug|assert|uart|%[0-9]*[xds]|error|baud|console',m)]
        if hit or len(ss)>3 or re.search('(?i)serial|debug|console|status',nm): print(f'{b+o:#x} t{t} {nm or g} {hit} {ss[:8]}')
