"""读 FCIDUMP，返回 oei/tei/ecore/nelec。"""
import numpy as np

def read_fcidump(path):
    with open(path) as f:
        header = f.readline()
        # FCIDUMP 头是 Fortran namelist: &FCI NORB=76, NELEC=113, ...
        import re
        norb = int(re.search(r'NORB\s*=\s*(\d+)', header, re.I).group(1))
        nelec = int(re.search(r'NELEC\s*=\s*(\d+)', header, re.I).group(1))
        # 读完 ORBSYM 等剩余头部
        line = f.readline()
        while line and line.strip().startswith(('ORBSYM','ISYM','&END','/')):
            if '/END' in line.upper() or line.strip()=='/':
                break
            line = f.readline()
            if line.strip()=='' : break
        rows=[]
        for line in f:
            p=line.split()
            if len(p)<5: continue
            v=float(p[0].replace('D','E').replace('d','e'))
            i,j,k,l=int(p[1]),int(p[2]),int(p[3]),int(p[4])
            rows.append((v,i,j,k,l))
    n=norb
    oei=np.zeros((n,n)); tei=np.zeros((n,n,n,n)); ecore=0.0
    for v,i,j,k,l in rows:
        if k==0 and l==0 and i>0 and j>0:
            oei[i-1,j-1]=v; oei[j-1,i-1]=v
        elif i==0 and j==0 and k==0 and l==0:
            ecore=v
        elif i>0 and j>0 and k>0 and l>0:
            # 8-fold 对称
            I,J,K,L=i-1,j-1,k-1,l-1
            tei[I,J,K,L]=v
            tei[J,I,K,L]=v; tei[I,J,L,K]=v; tei[J,I,L,K]=v
            tei[K,L,I,J]=v; tei[L,K,I,J]=v; tei[K,L,J,I]=v; tei[L,K,J,I]=v
    return dict(oei=oei, tei=tei, ecore=ecore, nelec=nelec, norb=n)
