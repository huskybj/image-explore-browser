# -*- coding: utf-8 -*-
"""24点求解引擎原型：验证穷举、乘方/开方约束、去重、难度分级。"""
import math, random

EPS = 1e-6
MAXV = 1e5       # 中间值上限
POWMAX = 1e4     # 乘方结果上限

def nearly_int(x):
    return abs(x - round(x)) < 1e-6 and not math.isnan(x) and not math.isinf(x)

# ---------- 极简表达式解析（输入均为全括号式） ----------
def parse(s, i=0):
    # 返回 (tree, next_i)；tree 为 str(叶子) 或 (op, left, right)
    if s[i] != '(':
        j = i
        while j < len(s) and s[j] not in '()+-*/^√':
            j += 1
        return s[i:j], j
    i += 1
    left, i = parse(s, i)
    op = s[i]
    if op == '√':
        # n√x 形式：n 是根指数叶子，x 是被开方数
        i += 1
        right, i = parse(s, i)
        assert s[i] == ')'
        return ('√', left, right), i + 1
    i += 1
    right, i = parse(s, i)
    assert s[i] == ')'
    return (op, left, right), i + 1

def flatten(op, t):
    if isinstance(t, str) or t[0] != op:
        return [t]
    return flatten(op, t[1]) + flatten(op, t[2])

def norm(t):
    # 统一返回字符串规范式，避免 str/tuple 混合无法排序
    if isinstance(t, str):
        return 'L' + t
    op, l, r = t
    if op in ('+', '*'):
        items = sorted(norm(x) for x in flatten(op, t))
        return '(' + op + ','.join(items) + ')'
    return '(' + op + norm(l) + norm(r) + ')'

def canon(expr):
    tree, _ = parse(expr)
    return norm(tree)

# ---------- 求值（供判题复用，逻辑与生成一致） ----------
def evaluate(op, a, b):
    if op == '+': return a + b
    if op == '-': return a - b
    if op == '*': return a * b
    if op == '/':
        if abs(b) < EPS: raise ZeroDivisionError
        return a / b
    if op == '^':
        if not nearly_int(b) or b < 0 or b > 10: raise ValueError('bad exponent')
        return math.pow(a, int(round(b)))
    if op == '√':
        if not nearly_int(a) or a < 2 or a > 10: raise ValueError('bad root')
        if b <= 0: raise ValueError('bad radicand')
        v = b ** (1.0 / int(round(a)))
        if not nearly_int(v): raise ValueError('irrational root')
        return float(round(v))
    raise ValueError('bad op ' + op)

class Solver:
    def __init__(self, cards, allow_pow):
        self.cards = cards
        self.allow_pow = allow_pow

    def solutions(self):
        vals = [dict(v=float(c), expr=str(c), mask=1 << i, leaf=True, leafval=c)
                for i, c in enumerate(self.cards)]
        out = {}
        self._rec(vals, out)
        return sorted(out.values())

    def _rec(self, vals, out):
        if len(vals) == 1:
            if abs(vals[0]['v'] - 24) < EPS:
                e = vals[0]['expr']
                out.setdefault(canon(e), e)
            return
        n = len(vals)
        for i in range(n):
            for j in range(i + 1, n):
                a, b = vals[i], vals[j]
                rest = [vals[k] for k in range(n) if k != i and k != j]
                for v, ex in self._ops(a, b):
                    if math.isnan(v) or math.isinf(v) or abs(v) > MAXV:
                        continue
                    nv = dict(v=v, expr=ex, mask=a['mask'] | b['mask'], leaf=False, leafval=None)
                    self._rec(rest + [nv], out)

    def _ops(self, a, b):
        av, bv = a['v'], b['v']
        e1, e2 = a['expr'], b['expr']
        res = []
        lo, hi = sorted([e1, e2])
        res.append((av + bv, f"({lo}+{hi})"))
        res.append((av - bv, f"({e1}-{e2})"))
        res.append((bv - av, f"({e2}-{e1})"))
        res.append((av * bv, f"({lo}*{hi})"))
        if abs(bv) > EPS: res.append((av / bv, f"({e1}/{e2})"))
        if abs(av) > EPS: res.append((bv / av, f"({e2}/{e1})"))
        if self.allow_pow:
            # 乘方：指数必须是叶子牌面数字
            if b['leaf'] and 0 <= bv <= 10 and nearly_int(bv):
                e = int(round(bv))
                v = math.pow(av, e)
                if abs(v) <= POWMAX and not math.isnan(v) and not math.isinf(v):
                    res.append((v, f"({e1}^{e2})"))
            if a['leaf'] and 0 <= av <= 10 and nearly_int(av):
                e = int(round(av))
                v = math.pow(bv, e)
                if abs(v) <= POWMAX and not math.isnan(v) and not math.isinf(v):
                    res.append((v, f"({e2}^{e1})"))
            # 开方：根指数必须是叶子牌面数字 2..10，被开方>0，结果整数
            if b['leaf'] and 2 <= bv <= 10 and nearly_int(bv) and av > 0:
                n = int(round(bv))
                v = av ** (1.0 / n)
                if nearly_int(v) and abs(v) <= POWMAX:
                    res.append((float(round(v)), f"({n}√{e1})"))
            if a['leaf'] and 2 <= av <= 10 and nearly_int(av) and bv > 0:
                n = int(round(av))
                v = bv ** (1.0 / n)
                if nearly_int(v) and abs(v) <= POWMAX:
                    res.append((float(round(v)), f"({n}√{e2})"))
        return res

def pretty(expr):
    return (expr.replace('*', '×').replace('/', '÷'))

# ---------- 难度配置 ----------
# (是否允许乘方开方, 解法数下限, 解法数上限, 是否必须含乘方开方)
DIFF = {
    1: (False, 12, 999, False),
    2: (False, 8, 999, False),
    3: (False, 5, 999, False),
    4: (False, 2, 4, False),
    5: (False, 1, 1, False),
    6: (True, 2, 999, False),
    7: (True, 1, 3, False),
    8: (True, 1, 3, True),
    9: (True, 1, 1, True),
}

def gen_puzzle(diff, deck):
    allow, lo, hi, must_pow = DIFF[diff]
    while True:
        cards = random.sample(deck, 4)
        sols = Solver(cards, allow).solutions()
        n = len(sols)
        if not (lo <= n <= hi):
            continue
        if must_pow and not any(('^' in s or '√' in s) for s in sols):
            continue
        return cards, sols

if __name__ == '__main__':
    deck = [v for _ in range(4) for v in range(1, 11)]
    for d in range(1, 10):
        cards, sols = gen_puzzle(d, deck)
        print(f"难度{d}: 牌={cards} 解法数={len(sols)} 例: {pretty(sols[0])}")

    print("\n--- 关键验证 ---")
    # 5^2-4+3=24
    s = Solver([5, 2, 4, 3], True).solutions()
    hit = [x for x in s if '^' in x]
    print(f"[5,2,4,3] 含乘方解法 {len(hit)} 条:")
    for x in hit[:5]: print('   ', pretty(x))
    # 2√9 = 3, 3*(9-5)... 验证开方被使用
    s2 = Solver([2, 9, 5, 8], True).solutions()
    hit2 = [x for x in s2 if '√' in x]
    print(f"[2,9,5,8] 含开方解法 {len(hit2)} 条:")
    for x in hit2[:5]: print('   ', pretty(x))
    # 去重验证: (a+b) 与 (b+a) 只算一种
    s3 = Solver([1, 2, 3, 4], False).solutions()
    print(f"[1,2,3,4] 四则解法数={len(s3)}")
    print("   全部:", [pretty(x) for x in s3])
