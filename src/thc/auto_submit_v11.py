"""后台任务：等 pending 清空后自动提交 v11。"""
import subprocess, time, re, sys, datetime

COMP = 'google-verifiable-quantum-circuit-compilation'
ZIP = '/Users/yurentao/Documents/分析/kaggle/QC/submissions/v11/v11_pack.zip'
LOG = '/Users/yurentao/Documents/分析/kaggle/QC/logs/auto_submit_v11.log'
MAX_WAIT_MIN = 90

def log(msg):
    ts = datetime.datetime.now().strftime('%H:%M:%S')
    line = f'[{ts}] {msg}'
    print(line, flush=True)
    with open(LOG, 'a') as f: f.write(line + '\n')

def count_pending():
    r = subprocess.run(['kaggle','competitions','submissions','-c',COMP],
                       capture_output=True, text=True, timeout=120)
    out = r.stdout
    return out.count('PENDING'), out

log('=' * 60)
log('后台任务启动：等 pending 清空后提交 v11')
log(f'目标: {ZIP}')

start = time.time()
while True:
    waited = (time.time() - start) / 60
    if waited > MAX_WAIT_MIN:
        log(f'等待超过 {MAX_WAIT_MIN} 分钟，放弃')
        break
    n, out = count_pending()
    log(f'当前 PENDING 数: {n}（已等 {waited:.0f} 分钟）')
    if n == 0:
        log('pending 已清空，开始提交 v11...')
        for attempt in range(3):
            r = subprocess.run(['kaggle','competitions','submit','-c',COMP,'-f',ZIP,
                                '-m','v11 syed three parts: invsqrt 21.03 + dqi 77.56 + chem 10.70'],
                               capture_output=True, text=True, timeout=600)
            combined = r.stdout + r.stderr
            if 'Successfully submitted' in combined:
                log('✓ 提交成功！')
                log(combined[-300:])
                break
            elif '400' in combined:
                log(f'第 {attempt+1} 次提交 400，等 2 分钟重试')
                time.sleep(120)
            else:
                log(f'第 {attempt+1} 次失败: {combined[-200:]}')
                time.sleep(120)
        break
    time.sleep(300)   # 每 5 分钟查一次
log('任务结束')
