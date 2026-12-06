PARAMS = {'bits': 8, 'method': 'table'}

def build():
    lines = []
    for x in range(256):
        v = 1.0 / (x ** 0.5) if x > 0 else 0.0
        frac = v - int(v)
        if frac < 0:
            frac += 1.0
        lines.append(f'Z_POW q11 {frac:.12f}')
    return lines