"""逐个删掉一个 CCX / Z_POW，用官方验证器（--max-x 300）判是否还过。

用法：python drop_one.py <起始下标> <个数>
"""
import sys, subprocess, json, tempfile, os
KMX = '/tmp/iv36.kmx'
VER = 'data/raw/verifiers/invsqrt/verify_submission_invsqrt.py'
PYTHON = os.path.expanduser('~/miniforge3/bin/python')

head = []
all_lines = open(KMX).read().splitlines()
regs = [l for l in all_lines if l.startswith(('APPEND_TO_REGISTER','REGISTER'))]
ops = [l for l in all_lines if not l.startswith(('APPEND_TO_REGISTER','REGISTER'))]

def run(lines):
    txt = '\n'.join(regs + lines) + '\n'
    with tempfile.NamedTemporaryFile('w', suffix='.kmx', delete=False) as f:
        f.write(txt); p = f.name
    try:
        r = subprocess.run([PYTHON, VER, p, '--max-x', '30000'],
                           capture_output=True, text=True, timeout=120)
        out = r.stdout
        i = out.find('{')
        if i < 0: return None
        d = json.loads(out[i:out.rfind('}')+1])
        return d.get('status') == 'PASS', d.get('worst_error_over_tolerance')
    except Exception:
        return None
    finally:
        os.unlink(p)

def main():
    s = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 100
    targets = [i for i, l in enumerate(ops) if l.startswith(('CCX','Z_POW'))]
    print(f'可删点共 {len(targets)} 个，本次试 {n} 个', flush=True)
    ok = 0
    for k, i in enumerate(targets[s:s+n]):
        cand = ops[:i] + ops[i+1:]
        res = run(cand)
        if res and res[0]:
            ok += 1
            print(f'  ✓ op {i} ({ops[i][:26]}) 删了还过，余量 {res[1]:.4f}', flush=True)
    print(f'试 {n} 个，通过 {ok} 个（通过率 {ok/max(n,1):.1%}）')

if __name__ == '__main__':
    main()
