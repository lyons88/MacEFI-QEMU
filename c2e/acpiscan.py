import sys,os,struct,glob
def scan(name,b,out):
    for sig in (b'SSDT',b'DSDT'):
        o=b.find(sig)
        while o>=0:
            if o+36<=len(b):
                l=struct.unpack_from('<I',b,o+4)[0]
                if 36<l<0x10000 and o+l<=len(b) and sum(b[o:o+l])&255==0 or (36<l<0x10000 and b[o+10:o+16].strip(b'\0 ').isalnum()):
                    t=b[o:o+l]; nm=t[16:24].strip(b'\0 ').decode('latin1')
                    out.append((name,hex(o),sig.decode(),t[10:16].strip(b'\0 ').decode('latin1'),nm,l,sum(t)&255==0,t))
            o=b.find(sig,o+1)
if __name__=='__main__':
    out=[]
    for f in sys.argv[1:]: scan(os.path.basename(f),open(f,'rb').read(),out)
    for r in out: print(*r[:7])
