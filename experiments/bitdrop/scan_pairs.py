"""流式找「算完又算回来」的 CCX 对：同操作数、目标位中间未被读。"""
import sys, re
path=sys.argv[1]
QW=re.compile(r'q(\d+)')
NQ=1200
open_stack=[[] for _ in range(NQ)]   # 每根线：未被读的 CCX 写（按顺序）
pairs=0; tot=0
with open(path, encoding='utf-8', errors='replace') as f:
    for ln,line in enumerate(f):
        s=line.strip()
        if not s or s.startswith('#'): continue
        head=s.split(' ',1)[0]
        qs=[int(m.group(1)) for m in QW.finditer(s)]
        if not qs or head in ('APPEND_TO_REGISTER','INIT_REGISTER','RESET_REGISTER','BIT_STORE0','BIT_INVERT','PUSH_CONDITION','POP_CONDITION'):
            # 这些不动量子态或只动经典位，跳过
            continue
        if head=='CCX' and len(qs)>=3:
            a,b,t=qs[0],qs[1],qs[2]; tot+=1
            st=open_stack[t]
            if st and st[-1]==(a,b):
                st.pop(); pairs+=1          # 同一组操作数又算一次 ⇒ 相消
            else:
                st.append((a,b))
            open_stack[a]=[]; open_stack[b]=[]
        elif head=='HMR':
            for q in qs: open_stack[q]=[]
        else:
            # 其它门：除了被写的目标，其余都算读
            if head in ('CX','CZ','SWAP','CCZ') and len(qs)>=2:
                open_stack[qs[-1]]=[] if head!='SWAP' else open_stack[qs[-1]]
                for q in qs[:-1]: open_stack[q]=[]
            else:
                for q in qs: open_stack[q]=[]
print(f'CCX {tot}；可整对相消的 {pairs}（省 {pairs} 个 Toffoli）')
