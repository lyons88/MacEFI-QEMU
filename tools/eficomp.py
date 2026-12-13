"""EFI 1.1 (pbit 4) / Tiano (pbit 5) compressor, with a cost-driven parse so a patched module fits where the original was."""
import struct,heapq,math
def lengths(freq,mx=16):
    h=[(f,i,(i,)) for i,f in enumerate(freq) if f]
    if not h: return [0]*len(freq)
    L=[0]*len(freq)
    if len(h)==1: L[h[0][1]]=1; return L
    f0=list(freq)
    while True:
        h=[(f,i,(i,)) for i,f in enumerate(f0) if f]; heapq.heapify(h); L=[0]*len(freq); k=len(freq)
        while len(h)>1:
            a=heapq.heappop(h); b=heapq.heappop(h)
            for s in a[2]+b[2]: L[s]+=1
            heapq.heappush(h,(a[0]+b[0],k,a[2]+b[2])); k+=1
        if max(L)<=mx: return L
        f0=[(f+1)//2 if f else 0 for f in f0]
def codes(L):
    c=0; r={}
    for l in range(1,17):
        for i,x in enumerate(L):
            if x==l: r[i]=(c,l); c+=1
        c<<=1
    return r
class W:
    def __init__(s): s.v=[]; 
    def put(s,v,n):
        if n: s.v.append(format(v,'0%db'%n))
    def done(s):
        b=''.join(s.v); b+='0'*(-len(b)%8); return bytes(int(b[i:i+8],2) for i in range(0,len(b),8))
def pslot(d):                      # d = distance-1
    return d if d<2 else d.bit_length()
def parse(d,M,cl,pl,win):
    n=len(d); INF=1e18; cost=[0.0]*(n+1); ch=[None]*(n+1)
    for i in range(n-1,-1,-1):
        best=cl[d[i]]+cost[i+1]; b=None
        for ln,dist in M[i]:
            s=pslot(dist-1); pc=pl[s]+(s-1 if s>1 else 0)
            for l in range(max(3,ln[0]),ln[1]+1):
                c=cl[l+253]+pc+cost[i+l]
                if c<best: best=c; b=(l,dist)
        cost[i]=best; ch[i]=b
    out=[]; i=0
    while i<n:
        if ch[i]: out.append(ch[i]); i+=ch[i][0]
        else: out.append(d[i]); i+=1
    return out
def matches(d,win):
    H={}; M=[]
    for i in range(len(d)):
        k=d[i:i+3]; best=2; r=[]
        if len(k)==3:
            for j in reversed(H.get(k,())):
                if i-j>win: break
                l=3; m=min(256,len(d)-i)
                while l<m and d[j+l]==d[i+l]: l+=1
                if l>best: r.append(((best+1,l),i-j)); best=l
                if l==m: break
            H.setdefault(k,[]).append(i)
        M.append(r)
    return M
def putT(w,L,nb,sp):
    n=len(L)
    while n and L[n-1]==0: n-=1
    if sum(1 for x in L if x)==1:
        w.put(0,nb); w.put(next(i for i,x in enumerate(L) if x),nb); return False
    if n==0: w.put(0,nb); w.put(0,nb); return False
    w.put(n,nb); i=0
    while i<n:
        k=L[i]; i+=1
        if k<=6: w.put(k,3)
        else: w.put((1<<(k-3))-2,k-3)
        if i==sp:
            z=0
            while i<6 and z<3 and L[i]==0: i+=1; z+=1
            w.put(z,2)
    return True
def rle(L):                        # code length list -> symbols for the T table
    n=len(L)
    while n and L[n-1]==0: n-=1
    r=[]; i=0
    while i<n:
        k=L[i]; i+=1
        if k: r.append((k+2,0,0)); continue
        c=1
        while i<n and L[i]==0 and c<531: i+=1; c+=1
        while c:
            if c<=2: r+= [(0,0,0)]*c; c=0
            elif c<=18: r.append((1,c-3,4)); c=0
            elif c==19: r+=[(0,0,0),(1,15,4)]; c=0
            else: r.append((2,c-20,9)); c=0
    return n,r
def encode(tok,pb,bsize):
    w=W()
    for o in range(0,len(tok),bsize):
        t=tok[o:o+bsize]; cf=[0]*510; pf=[0]*((1<<pb)-1)
        for x in t:
            if isinstance(x,int): cf[x]+=1
            else: cf[x[0]+253]+=1; pf[pslot(x[1]-1)]+=1
        w.put(len(t),16); C=lengths(cf); n,r=rle(C)
        if sum(1 for x in C if x)==1:
            w.put(0,5); w.put(0,5); w.put(0,9); w.put(C.index(1),9); cc={C.index(1):(0,0)}
        else:
            tf=[0]*19
            for a,_,_ in r: tf[a]+=1
            T=lengths(tf); tc=codes(T)
            if not putT(w,T,5,3): tc={a:(0,0) for a,_,_ in r}
            w.put(n,9)
            for a,v,b in r: w.put(*tc[a]); w.put(v,b)
            cc=codes(C)
        P=lengths(pf); pc=codes(P)
        if not putT(w,P,pb,-1): pc={i:(0,0) for i in range(len(pf))}
        for x in t:
            if isinstance(x,int): w.put(*cc[x])
            else:
                w.put(*cc[x[0]+253]); s=pslot(x[1]-1); w.put(*pc[s])
                if s>1: w.put(x[1]-1-(1<<(s-1)),s-1)
    return w.done()
def compress(d,pb=4,rounds=5):
    win=(1<<13)-1 if pb==4 else (1<<19)-1
    M=matches(d,win); cl=[9.0]*510; pl=[4.0]*((1<<pb)-1); best=None
    for _ in range(rounds):
        tok=parse(d,M,cl,pl,win); cf=[0]*510; pf=[0]*len(pl)
        for x in tok:
            if isinstance(x,int): cf[x]+=1
            else: cf[x[0]+253]+=1; pf[pslot(x[1]-1)]+=1
        for bs in (2000,3000,4000,6000,9000,16000,65000):
            e=encode(tok,pb,bs)
            if best is None or len(e)<len(best): best=e
        sc,sp=sum(cf),sum(pf) or 1
        cl=[-math.log2((f or .3)/sc) for f in cf]; pl=[-math.log2((f or .3)/sp) for f in pf]
    return struct.pack('<II',len(best),len(d))+best
