"""最小 kmx 解析/回写，不依赖外部工具。"""
import re
def parse(path):
    lines=open(path,encoding='utf-8').read().split('\n')
    header=[]; ops=[]
    for l in lines:
        s=l.strip()
        if not s or s.startswith('#'): header.append(l); continue
        p=s.split()
        head=p[0]
        if head.isupper() and head.replace('_','').isalpha():
            qs=tuple(int(t[1:]) for t in p[1:] if re.fullmatch(r'q\d+',t))
            bit=[int(t[1:]) for t in p[1:] if re.fullmatch(r'b\d+',t)]
            cond=None
            if 'if' in p:
                i=p.index('if'); cond=int(p[i+1][1:])
            ang=None
            floats=[t for t in p[1:] if re.fullmatch(r'[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?',t)]
            if floats: ang=float(floats[-1])
            ops.append(dict(op=head,q=qs,bit=(bit[0] if bit else None),cond=cond,ang=ang,raw=s))
        else:
            header.append(l)
    return header, ops
def write(path, header, ops):
    with open(path,'w',encoding='utf-8') as f:
        for l in header: f.write(l+'\n')
        for o in ops: f.write(o['raw']+'\n')
