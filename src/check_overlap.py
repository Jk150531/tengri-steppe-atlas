# -*- coding: utf-8 -*-
"""纯 python 栅格法检查政权色块重叠（0.5° 网格）"""
import io, os, re, json
from collections import defaultdict

B = os.path.dirname(os.path.abspath(__file__))
d = io.open(os.path.join(B, 'data.js'), encoding='utf-8').read()

pols = []
for m in re.finditer(r"id:\s*'([^']+)'", d):
    pid = m.group(1)
    si = d.find('shapes:', m.end())
    if si < 0: continue
    i = d.find('[', si)
    depth, j = 0, i
    while j < len(d):
        if d[j] == '[': depth += 1
        elif d[j] == ']':
            depth -= 1
            if depth == 0: break
        j += 1
    block = d[i:j+1]
    shapes = []
    for sm in re.finditer(r"\[\s*(-?\d+)\s*,\s*(-?\d+)\s*,\s*(\[\[.*?\]\])", block):
        f, t = int(sm.group(1)), int(sm.group(2))
        shapes.append((f, t, json.loads(sm.group(3))))
    nm = re.search(r"name:\s*'([^']+)'", d[m.end():m.end()+120])
    isctx = re.search(r"ctx:\s*true", d[max(0,m.start()-140):m.end()]) is not None
    pols.append((pid, nm.group(1) if nm else pid, shapes, isctx))

print('政权数 %d，形状段 %d' % (len(pols), sum(len(p[2]) for p in pols)))

def inside(pt, ring):
    x, y = pt; c = False; n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]; x2, y2 = ring[(i+1) % n]
        if (y1 > y) != (y2 > y):
            xin = x1 + (y-y1)*(x2-x1)/(y2-y1)
            if x < xin: c = not c
    return c

G = 0.5
def cells(ring):
    xs = [p[0] for p in ring]; ys = [p[1] for p in ring]
    out = set()
    gx = int((min(xs))/G)-1; gx2 = int((max(xs))/G)+2
    gy = int((min(ys))/G)-1; gy2 = int((max(ys))/G)+2
    for a in range(gx, gx2):
        for b in range(gy, gy2):
            cx = (a+0.5)*G; cy = (b+0.5)*G
            if min(xs)-G <= cx <= max(xs)+G and min(ys)-G <= cy <= max(ys)+G:
                if inside((cx, cy), ring): out.add((a, b))
    return out

cache = {}
for pid, name, sh, _c in pols:
    for idx, (f, t, ring) in enumerate(sh):
        cache[(pid, idx)] = (cells(ring), len(ring))

for pid, name, sh, _c in pols:
    for idx, (f, t, ring) in enumerate(sh):
        c, n = cache[(pid, idx)]
        if len(c) < 2:
            print('小色块(可能异常): %s %d-%d 网格数=%d' % (name, f, t, len(c)))

bad = defaultdict(list)
y = -700
while y <= 1755:
    act = []
    for pid, name, sh, isctx in pols:
        for idx, (f, t, ring) in enumerate(sh):
            if f <= y < t:
                act.append((name, cache[(pid, idx)][0], isctx))
    for i in range(len(act)):
        for k in range(i+1, len(act)):
            n1, c1, x1 = act[i]; n2, c2, x2 = act[k]
            if x1 or x2: continue
            ov = len(c1 & c2)
            if ov >= 2:
                bad[tuple(sorted([n1, n2]))].append((y, ov*G*G))
    y += 4

for key, v in sorted(bad.items(), key=lambda x: -max(i[1] for i in x[1])):
    ys = [i[0] for i in v]
    print('重叠 %-10s × %-10s  %d–%d  次数%d  最大%0.2f°²' % (key[0], key[1], min(ys), max(ys), len(v), max(i[1] for i in v)))
print('冲突对 %d' % len(bad))
