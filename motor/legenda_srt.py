import json,re,sys
rot,tj,cut,dur,out=sys.argv[1],sys.argv[2],float(sys.argv[3]),float(sys.argv[4]),sys.argv[5]
d=json.load(open(tj));sr=d['sr'];am=d['amostras']
lines=[re.sub(r'\[broll:[^\]]*\]','',l).strip() for l in open(rot) if l.strip()]
assert len(lines)==len(am),(len(lines),len(am))
chamada=open('roteiros/kaien/chamada-fala.txt').read().strip()
def chunks(text):
    sents=re.split(r'(?<=[.!?])\s+',text)
    res=[]
    for s in sents:
        w=s.split();cur=[]
        for x in w:
            if cur and len(' '.join(cur+[x]))>84: res.append(' '.join(cur));cur=[]
            cur.append(x)
        if cur: res.append(' '.join(cur))
    return [r for r in res if r]
def wrap(t):
    if len(t)<=42: return t
    w=t.split();best=None
    for i in range(1,len(w)):
        a,b=' '.join(w[:i]),' '.join(w[i:]);m=max(len(a),len(b))
        if best is None or m<best[0]: best=(m,a+'\n'+b)
    return best[1]
def cues(text,t0,t1):
    cs=chunks(text);tot=sum(len(c) for c in cs) or 1;t=t0;r=[]
    for c in cs:
        e=t+(t1-t0)*len(c)/tot;r.append([t,e,c]);t=e
    return r
allc=[];t=0
for txt,n in zip(lines,am):
    L=n/sr
    if txt: allc+=cues(txt,t+0.1,t+max(L-0.7,L*0.8))
    t+=L
CH=dur-t
fin=[]
for a,b,c in allc:
    if a>=cut: fin.append([a+CH,b+CH,c])
    else: fin.append([a,min(b,cut),c])
fin+=cues(chamada,cut+0.3,cut+CH-0.5)
fin.sort()
def ts(x):
    ms=int(round(x*1000));h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"
with open(out,'w') as f:
    for i,(a,b,c) in enumerate(fin,1): f.write(f"{i}\n{ts(a)} --> {ts(b)}\n{wrap(c)}\n\n")
print('cues',len(fin),'speech_total',round(t,3),'chamada',round(CH,3),'last',ts(fin[-1][1]))
