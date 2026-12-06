"""把 36 线电路按 op 位置分段，统计每段的 CCX / Z_POW / HMR 与累计 T。"""
import sys, re
lines=[l for l in open('/tmp/iv36.kmx').read().splitlines()
       if l and not l.startswith(('APPEND_TO_REGISTER','REGISTER'))]
B=2000
tot=0
rows=[]
for s in range(0,len(lines),B):
    blk=lines[s:s+B]
    ccx=sum(1 for l in blk if l.startswith('CCX'))
    zp=sum(1 for l in blk if l.startswith('Z_POW'))
    hm=sum(1 for l in blk if l.startswith('HMR'))
    tot+=ccx
    rows.append((s,len(blk),ccx,zp,hm,tot))
print(f'总 op {len(lines)}，总 CCX {tot}')
print(f'{"起":>6} {"op":>5} {"CCX":>5} {"ZP":>4} {"HMR":>5} {"累计":>6}')
for r in rows:
    if r[2] or r[3]: print(f'{r[0]:6d} {r[1]:5d} {r[2]:5d} {r[3]:4d} {r[4]:5d} {r[5]:6d}')
