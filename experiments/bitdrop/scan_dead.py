"""流式扫描：找出「写完就被测、中间没被读」的 CCX。"""
import sys, re
path=sys.argv[1]
QW=re.compile(r'q(\d+)')
RO=re.compile(r'^\w+ ?([^#]*)')
NQ=1000
lastw=[None]*NQ      # 上次写它的 op 名与行号
read=False           # 这个 qubit 自上次写后是否被读过
readflag=[True]*NQ
dead=[]
tot_ccx=0
with open(path, encoding='utf-8', errors='replace') as f:
    for ln,line in enumerate(f):
        s=line.strip()
        if not s or s.startswith('#'): continue
        head=s.split(' ',1)[0]
        qs=[int(m.group(1)) for m in QW.finditer(s)]
        if not qs: continue
        if head=='CCX':
            if len(qs)>=3:
                t=qs[2]; tot_ccx+=1
                lastw[t]=('CCX',ln); readflag[t]=False
            for q in qs[:2]: readflag[q]=True
        elif head=='HMR':
            t=qs[0]
            if lastw[t] and lastw[t][0]=='CCX' and not readflag[t]:
                dead.append(lastw[t][1])
            readflag[t]=True; lastw[t]=('HMR',ln)
        else:
            # 任何其它门：最后一个 qubit 若被写则更新，其余视为读
            if head in ('CX','CZ','SWAP','CCZ','CRZ','RZ','X','Z','S','T','PUSH_CONDITION','POP_CONDITION'):
                if head in ('CX',) and len(qs)>=2:
                    readflag[qs[0]]=True; lastw[qs[1]]=('CX',ln); readflag[qs[1]]=False
                elif head=='X' and qs: lastw[qs[0]]=('X',ln); readflag[qs[0]]=False
                else:
                    for q in qs: readflag[q]=True
            else:
                for q in qs: readflag[q]=True
print(f'CCX 总数 {tot_ccx}；「写完即测、中间未读」的 {len(dead)}')
print('前 10 行号:', dead[:10])
