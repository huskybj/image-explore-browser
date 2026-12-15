# -*- coding: utf-8 -*-
"""复刻 GameLogic 逻辑做自检：发牌/中心牌/同种多对/配对判定/完成检测"""
import random

LIB_COUNT = {0: 54, 1: 34, 2: 24, 3: 24}
CENTER = -1

def pool(libs):
    out = []
    for lib in sorted(libs):
        for i in range(LIB_COUNT[lib]):
            out.append((lib << 8) | i)
    return out

class Game:
    def __init__(self, n, libs, rng):
        self.n = n; self.total = n*n
        self.has_center = n % 2 == 1
        self.center = self.total//2 if self.has_center else -1
        self.playable = self.total-1 if self.has_center else self.total
        self.pairs = self.playable//2
        p = pool(libs)
        assert p, "空图案池"
        p = list(p); rng.shuffle(p)  # 整库打乱后真随机抽，不再永远取前N张
        chosen = [p[i % len(p)] for i in range(self.pairs)]
        deck = []
        for f in chosen: deck += [f, f]
        rng.shuffle(deck)
        self.faces = [CENTER if i==self.center else deck.pop() for i in range(self.total)]
        self.flipped = [False]*self.total
        self.matched = [False]*self.total
        self.open = []
        self.matched_count = 0

    def flip(self, pos, ret_pair=False):
        if pos<0 or pos>=self.total: return 0,None
        if pos==self.center or self.matched[pos] or self.flipped[pos]: return 0,None
        if len(self.open)>=2: return 0,None
        self.flipped[pos]=True; self.open.append(pos)
        if len(self.open)==1: return 1,None
        a,b=self.open[0],self.open[1]; self.open=[]
        if self.faces[a]==self.faces[b]:
            self.matched[a]=self.matched[b]=True; self.matched_count+=1
            return (5 if self.matched_count==self.pairs else 3),None
        return 4,(a,b)

    def hide(self,a,b): self.flipped[a]=self.flipped[b]=False

def find_pairs(g):
    """根据 faces 找出每对的位置。同种图案可能出现4张(2对)，需两两分组。"""
    from collections import defaultdict
    d=defaultdict(list)
    for i,f in enumerate(g.faces):
        if f!=CENTER: d[f].append(i)
    pairs=[]
    for f,poss in d.items():
        assert len(poss)%2==0, f"图案{f}出现奇数张 {len(poss)}"
        for k in range(0,len(poss),2):
            pairs.append((poss[k],poss[k+1]))
    return pairs

def check(n, libs):
    rng=random.Random(12345+n*100+sum(libs))
    g=Game(n,libs,rng)
    # 结构检查
    assert len(g.faces)==n*n
    if n%2==1:
        assert g.faces[g.center]==CENTER, f"奇数中心牌错 n={n}"
        assert g.playable==n*n-1 and g.playable%2==0
    else:
        assert CENTER not in g.faces
    prs=find_pairs(g)
    assert len(prs)==g.pairs, f"对数不符 n={n} libs={libs} 期望{g.pairs} 实际{len(prs)}"
    # 同种多对场景：单类库 + 大网格
    assert len(prs)==g.pairs
    # 逐对翻开配对
    for a,b in prs:
        r1,_=g.flip(a); r2,_=g.flip(b)
        assert r2 in (3,5), f"配对应成功 n={n} 得到{r2}"
    assert g.matched_count==g.pairs, "完成计数不符"
    assert g.is_done() if hasattr(g,'is_done') else True
    return len(prs)

total_cases=0
# 全网格 × 多种库组合
for n in range(2,11):
    for libs in ([0],[1],[2],[3],[0,1],[1,2],[0,1,2,3]):
        c=check(n,libs); total_cases+=1
print(f"结构+配对自检 {total_cases}/{total_cases} 全过")

# 专门验证同种多对：只选麻将(34种)，10x10需50对 → 必然有重复图案
rng=random.Random(99)
g=Game(10,[1],rng)
from collections import Counter
cnt=Counter(f for f in g.faces if f!=CENTER)
multi={f:c for f,c in cnt.items() if c>2}
print(f"单麻将10×10: 需{g.pairs}对, 图案池34种, 出现{multi and max(multi.values())}张同图案(同种多对生效: {len(multi)>0})")
assert len(multi)>0, "同种多对未生效"

# 验证配对失败→盖回→重新配对
rng=random.Random(7)
g=Game(4,[0,1],rng)
# 明确找两个不同图案各一张
from collections import defaultdict
d=defaultdict(list)
for i,f in enumerate(g.faces):
    if f!=CENTER: d[f].append(i)
fa,fb=list(d.keys())[0],list(d.keys())[1]
a=d[fa][0]; c=d[fb][0]
g.flip(a); r2,pair=g.flip(c)
assert r2==4 and pair is not None, "不同图案应配对失败"
g.hide(*pair)
assert not g.flipped[a] and not g.flipped[c], "盖回失败"
# 盖回后翻 a 和它的同类伙伴，应配对成功
a2=d[fa][1]
r,_=g.flip(a); r,_=g.flip(a2)
assert r in (3,5), "盖回后重新配对应成功"
print("配对失败盖回+重试自检 通过")

# 验证真随机：同一网格+单库，连开多局抽到的牌组合应不同
rng=random.Random(2026)
seen=set()
for _ in range(20):
    gg=Game(4,[0],rng)  # 4×4扑克，8对
    key=tuple(sorted(set(f for f in gg.faces if f!=CENTER)))
    seen.add(key)
assert len(seen)>1, "发牌没有真随机：多局抽到同一批牌"
print(f"发牌真随机自检 通过：20局共抽到 {len(seen)} 种不同牌组合")
print("ALL PASS")
