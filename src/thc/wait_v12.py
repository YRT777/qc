import subprocess, time, datetime
COMP='google-verifiable-quantum-circuit-compilation'
LOG='/Users/yurentao/Documents/分析/kaggle/QC/logs/wait_v12.log'
def log(m):
    ts=datetime.datetime.now().strftime('%H:%M:%S')
    line=f'[{ts}] {m}'; print(line,flush=True)
    open(LOG,'a').write(line+'\n')
log('='*50); log('等 v12 出分')
t0=time.time()
while time.time()-t0 < 120*60:
    r=subprocess.run(['kaggle','competitions','submissions','-c',COMP],capture_output=True,text=True,timeout=120)
    lines=[l for l in r.stdout.split('\n') if 'v12 best public' in l]
    if lines:
        ln=lines[0]
        if 'COMPLETE' in ln:
            log(f'✓ 出分: {ln.strip()[:120]}')
            log(f'==> 分数: {ln.strip().split()[-1]}')
            break
        elif 'ERROR' in ln:
            log(f'✗ 失败: {ln.strip()[:200]}'); break
        else:
            log(f'评测中（{(time.time()-t0)/60:.0f} 分钟）')
    else:
        log('找不到 v12 记录')
    time.sleep(300)
log('结束')
