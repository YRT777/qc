"""数塔式 GF(2^12) 乘法的 AND 数：GF(((2^2)^3)^2) 与 GF(((2^3)^2)^2) 两种拆法。"""

def t2():  return 3          # GF(2^2) 乘：Karatsuba 3 个 AND
def t3_from_2(): return 6    # GF((2^2)^3) 三次扩张：教科书 6 次基乘
def t3_from_2_toom(): return 5  # 同上，Toom-3 型 5 次
def t6_from_3(): return 3    # GF((2^3)^2) 二次扩张：3 次基乘
def t12_from_6(): return 3   # 二次扩张：3 次基乘

print('拆法 A：GF(((2^2)^3)^2)  教科书三次扩张')
print(f'  GF(2^2) 乘     {t2()} AND')
print(f'  GF(2^6) 乘     6 × {t2()} = {6*t2()}')
print(f'  GF(2^12) 乘    3 × {6*t2()} = {3*6*t2()}')
print()
print('拆法 B：同上，三次扩张用 Toom-3（5 次基乘）')
print(f'  GF(2^6) 乘     5 × {t2()} = {5*t2()}')
print(f'  GF(2^12) 乘    3 × {5*t2()} = {3*5*t2()}')
print()
print('拆法 C：GF(((2^3)^2)^2)  三次底用 GF(2^3)=9 AND')
print(f'  GF(2^6) 乘     3 × 9 = 27')
print(f'  GF(2^12) 乘    3 × 27 = {3*27}')
print()
print('拆法 D：同上，GF(2^3) 用 Karatsuba=6')
print(f'  GF(2^6) 乘     3 × 6 = 18')
print(f'  GF(2^12) 乘    3 × 18 = {3*18}')
