"""后台任务：等 v11 出分。"""
import subprocess, time, datetime, re

COMP = 'google-verifiable-quantum-circuit-compilation'
LOG = '/Users/yurentao/Documents/分析/kaggle/QC/logs/wait_v11_score.log'
MAX_WAIT_MIN = 120

def log(msg):
    ts = datetime.datetime.now().strftime('%H:%M:%S')
    line = f'[{ts}] {msg}'
    print(line, flush=True)
    with open(LOG, 'a') as f: f.write(line + '\n')

log('=' * 60)
log('后台任务：等 v11 出分')
start = time.time()
while True:
    waited = (time.time() - start) / 60
    if waited > MAX_WAIT_MIN:
        log(f'等待超时（{MAX_WAIT_MIN} 分钟），放弃'); break
    r = subprocess.run(['kaggle','competitions','submissions','-c',COMP],
                       capture_output=True, text=True, timeout=120)
    lines = [l for l in r.stdout.split('\n') if 'v11 syed' in l]
    if lines:
        line = lines[0]
        if 'COMPLETE' in line:
            m = re.search(r'(\d+\.\d+)\s+\d*$', line.strip())
            score = line.strip().split()[-1] if line.strip() else '?'
            log(f'✓ 出分！{line.strip()[:160]}')
            log(f'==> 最终分数: {score}')
            break
        elif 'ERROR' in line or 'FAILED' in line:
            log(f'✗ 失败: {line.strip()[:200]}'); break
        else:
            log(f'仍在评测（已等 {waited:.0f} 分钟）: {line.split()[-1]}')
    else:
        log(f'找不到 v11 记录（已等 {waited:.0f} 分钟）')
    time.sleep(300)
log('任务结束')
