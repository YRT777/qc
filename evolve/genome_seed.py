"""种子基因组：直表 + 条件相位。参数由 LLM 改写。"""
PARAMS = {'bits': 8, 'method': 'table'}

def build():
    P = PARAMS
    n = 1 << P['bits']
    lines = []
    anc = P['bits']
    for x in range(1, n):
        lines.append(f'X q0')          # 占位：真实实现由进化改写
        lines.append(f'Z_POW q{anc} 0.0')
    return lines
