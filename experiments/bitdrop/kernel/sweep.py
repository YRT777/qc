"""在 Kaggle 上重建工作区布局，扫 sched2 与 cap，看能不能把峰值压到 36。"""
import os, sys, json, shutil, itertools
import glob as _g
_c=[d for d in _g.glob('/kaggle/input/qcc-gen-local/**/invsqrt', recursive=True) if os.path.isdir(d)]
BASE=_c[0] if _c else '/kaggle/input/vqcc-thembones-milestone-generators/invsqrt'
print('BASE =', BASE, flush=True)
print('glob 结果:', _g.glob('/kaggle/input/*/invsqrt')[:5], flush=True)
print('BASE 内容:', sorted(os.listdir(BASE))[:12], flush=True)
W='/kaggle/working/qcc/ws/invsqrt_fc'
os.makedirs(f'{W}/s18', exist_ok=True)
S18=f'{W}/s18'
# 源码目录 -> s18/srcR（cfg 里 h1c.cubprog / fc2_src 指向这里）
src=os.path.join(BASE,'src_s18_srcM')
if not os.path.exists(f'{S18}/srcR'):
    shutil.copytree(src, f'{S18}/srcR')
os.makedirs(f'{S18}/cub', exist_ok=True)
os.makedirs(f'{W}/fcsup', exist_ok=True)
sys.path.insert(0, os.path.join(BASE,'tools'))
sys.path.insert(0, os.path.join(BASE,'src_s18_srcM'))
import invsqrt_fw_fcpol as FP
FP.apply()
import invsqrt_fc_g8 as F8
base=json.load(open(os.path.join(BASE,'cfg','cfg_M.json')))
def fix(o):
    if isinstance(o,dict): return {k:fix(v) for k,v in o.items()}
    if isinstance(o,list): return [fix(v) for v in o]
    if isinstance(o,str): return o.replace('<HOME>', '/kaggle/working')
    return o
base=fix(base)
base['fc2_src']=f'{S18}/srcR'
base['h1c']=dict(base['h1c']); base['h1c']['cubprog']=f'{S18}/srcR/cub_rot2e6e_acc.json'
x=F8.sample_x(800)
def run(**kw):
    cfg=dict(F8.CFG); cfg.update(base); cfg.update(kw)
    try:
        o=F8.full_check(x,cfg); c=o['c']
        return dict(ok=True, tof=float(c.toffolis()), peak=int(c.peak), wires=int(c.next),
                    x=bool(o['x_ok']), anc=bool(o['anc_ok']), margin=float(o['margin']))
    except Exception as e:
        return dict(ok=False, err=str(e)[:90])
print('基线:', run(), flush=True)
# 扫 sched2
import random
seen=set(); res=[]; tries=0; MAXTRY=240
cands=[]
for perm in itertools.product(range(8), repeat=8):
    if perm[0]==0: cands.append(perm)
random.Random(7).shuffle(cands)
for perm in cands[:MAXTRY]:
    tries+=1
    r=run(sched2=list(perm))
    if r['ok']:
        res.append((r['peak'], r['tof'], list(perm)))
        print(f'  [{tries}] peak={r["peak"]} tof={r["tof"]:.1f} sched2={list(perm)}', flush=True)
print(f'试了 {tries} 个配置，成功 {len(res)} 个', flush=True)
res.sort()
print('\n峰值最低的 10 个:', res[:10], flush=True)
