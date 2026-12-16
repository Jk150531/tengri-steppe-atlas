# -*- coding: utf-8 -*-
"""地形底图 v5：策略游戏战役图（高清、清晰海岸线、分层设色带、强立体感、海深渐变）。"""
import io, os, math, json
import numpy as np
from PIL import Image, ImageFilter, ImageEnhance

B = os.path.dirname(os.path.abspath(__file__)); AST = os.path.join(B, 'assets')
D = math.pi/180; PHI0, LAM0 = 51*D, 78*D
WIN = (14, 24, 140, 70); VW = 900

def proj(lon, lat):
    phi = np.clip(lat, -84, 89)*D; lam = lon*D; dl = lam-LAM0
    cosc = math.sin(PHI0)*np.sin(phi)+math.cos(PHI0)*np.cos(phi)*np.cos(dl)
    k = np.sqrt(2/np.maximum(0.12, 1+cosc))
    return k*np.cos(phi)*np.sin(dl), k*(math.cos(PHI0)*np.sin(phi)-math.sin(PHI0)*np.cos(phi)*np.cos(dl))

xs, ys = [], []
for l in np.arange(WIN[0], WIN[2]+1e-9, 0.4):
    for la in (WIN[1], WIN[3]):
        x, y = proj(np.array([l]), np.array([la])); xs.append(x[0]); ys.append(y[0])
for la in np.arange(WIN[1], WIN[3]+1e-9, 0.4):
    for l in (WIN[0], WIN[2]):
        x, y = proj(np.array([l]), np.array([la])); xs.append(x[0]); ys.append(y[0])
minX, maxX, minY, maxY = min(xs), max(xs), min(ys), max(ys)
S = VW/(maxX-minX); VH = (maxY-minY)*S

dem = np.load(os.path.join(AST, 'dem.npy'))
meta = json.loads(io.open(os.path.join(AST, 'dem.json')).read())
tx0, ty0 = meta['tx0'], meta['ty0']; Z = 6

OW = 2400; OH = int(round(OW*VH/VW))
jx = (np.arange(OW)+0.5)/OW; jy = (np.arange(OH)+0.5)/OH
X = np.broadcast_to((minX + jx*(maxX-minX))[None, :], (OH, OW))
Y = np.broadcast_to((maxY - jy*(maxY-minY))[:, None], (OH, OW))
rho = np.sqrt(X**2+Y**2)
c = 2*np.arcsin(np.clip(rho/2, 0, 1)); sinc, cosc = np.sin(c), np.cos(c)
sp, cp = math.sin(PHI0), math.cos(PHI0)
phi = np.arcsin(np.clip(cosc*sp + Y*sinc*cp/np.maximum(rho, 1e-9), -1, 1))
lam = LAM0 + np.arctan2(X*sinc, rho*cp*cosc - Y*sp*sinc)
lon, lat = lam/D, phi/D

n = 2**Z; cl = np.clip(lat, -84, 88)
mx = (lon+180)/360*n*256 - tx0*256
my = (1-np.log(np.tan(cl*D)+1/np.cos(cl*D))/np.pi)/2*n*256 - ty0*256

def sample(mode='bilinear'):
    x0 = np.clip(np.floor(mx).astype(int), 0, dem.shape[1]-2)
    y0 = np.clip(np.floor(my).astype(int), 0, dem.shape[0]-2)
    if mode == 'near':
        xi = np.clip(np.round(mx).astype(int), 0, dem.shape[1]-1)
        yi = np.clip(np.round(my).astype(int), 0, dem.shape[0]-1)
        return dem[yi, xi].astype(np.float32)
    fx = np.clip(mx-x0, 0, 1); fy = np.clip(my-y0, 0, 1)
    return (dem[y0, x0]*(1-fx)*(1-fy) + dem[y0, x0+1]*fx*(1-fy) +
            dem[y0+1, x0]*(1-fx)*fy + dem[y0+1, x0+1]*fx*fy).astype(np.float32)

inside = rho <= 1.985          # 兰勃特投影有效圆域
valid = (mx >= 0) & (mx < dem.shape[1]-1) & (my >= 0) & (my < dem.shape[0]-1) & inside

def sample_clamped(mode):
    xx = np.clip(mx, 0, dem.shape[1]-1.001); yy = np.clip(my, 0, dem.shape[0]-1.001)
    x0 = np.floor(xx).astype(int); y0 = np.floor(yy).astype(int)
    if mode == 'near':
        return dem[np.round(yy).astype(int), np.round(xx).astype(int)].astype(np.float32)
    fx = (xx-x0).astype(np.float32); fy = (yy-y0).astype(np.float32)
    return (dem[y0, x0]*(1-fx)*(1-fy) + dem[y0, x0+1]*fx*(1-fy) +
            dem[y0+1, x0]*(1-fx)*fy + dem[y0+1, x0+1]*fx*fy).astype(np.float32)

eB = sample('bilinear'); eNn = sample('near')
e = np.where(valid, eB, sample_clamped('bilinear') - 1400.0)
eN = np.where(valid, eNn, sample_clamped('near') - 1400.0)

ker = np.array([1, 4, 6, 4, 1], np.float32); ker /= ker.sum()
def blur2(a, times=1):
    for _ in range(times):
        a = np.apply_along_axis(lambda m: np.convolve(m, ker, mode='same'), 1, a)
        a = np.apply_along_axis(lambda m: np.convolve(m, ker, mode='same'), 0, a)
    return a.astype(np.float32)
e2 = blur2(e, 3)

# ---------- 晕渲：游戏式立体 ----------
px = (maxX-minX)*111000/OW; py = (maxY-minY)*111000/OH
gy, gx = np.gradient(e2, py, px)
az, alt = 320*D, 38*D
slope = np.arctan(np.hypot(gx, gy)); aspect = np.arctan2(-gx, gy)
hs = np.sin(alt)*np.cos(slope) + np.cos(alt)*np.sin(slope)*np.cos(az-aspect)
hs = np.clip(hs, 0, 1)
relief = np.clip(np.hypot(gx, gy)*260, 0, 1)
hs = 1 + (hs-0.66)*0.50*relief          # 只在起伏处打光，平原保持平
shade = np.clip(hs, 0.70, 1.22)

def g(cx, cy, sx, sy, w=1.0):
    return w*np.exp(-(((lon-cx)/sx)**2 + ((lat-cy)/sy)**2))

rng0 = np.random.default_rng(5)
n0 = blur2(blur2(rng0.normal(0, 1, e.shape), 3), 3)
n0 /= max(np.abs(n0).max(), 1e-6)
n1 = blur2(blur2(rng0.normal(0, 1, e.shape), 1), 1)   # 细节斑驳
n1 /= max(np.abs(n1).max(), 1e-6)

forest  = np.clip(g(75, 58, 30, 8) + g(40, 56, 16, 6, .7), 0, 1)
taiga   = np.clip(g(98, 62, 40, 7, 1.1) + g(45, 64, 15, 5), 0, 1)
steppe  = np.clip(g(70, 49, 32, 4.4) + g(108, 47.5, 22, 5), 0, 1)
desert  = np.clip(g(62, 40, 16, 5.6) + g(86, 39.5, 10, 3.2, 1.1) + g(57, 24, 18, 8) + g(104, 42.5, 11, 3.4, .9), 0, 1)
tundra  = np.clip((lat-64)/8, 0, 1)
medit   = np.clip(g(24, 39, 15, 5) + g(46, 39, 10, 4, .7), 0, 1)
monsoon = np.clip(g(106, 24, 15, 7) + g(124, 34, 12, 8, .9), 0, 1)

land_h = np.maximum(e2, 0)
base = np.zeros((OH, OW, 3), np.float32)
base[..., 0] = 214; base[..., 1] = 202; base[..., 2] = 158

def tint(img, w, rgb, k=1.0):
    w = np.clip(w*(0.80 + 0.40*(n0*0.5+0.5))*(0.90+0.20*(n1*0.5+0.5)), 0, 1)*k
    w = w[..., None]
    return img*(1-w) + np.array(rgb, np.float32)*w

# 生物群区（提饱和、拉开色相）
base = tint(base, forest,  (96, 138, 74), 1.05)
base = tint(base, taiga,   (86, 118, 78), 1.00)
base = tint(base, steppe,  (196, 182, 104), 0.90)
base = tint(base, desert,  (228, 202, 146), 1.00)
base = tint(base, medit,   (180, 166, 106), 0.66)
base = tint(base, monsoon, (128, 158, 86), 0.62)
base = tint(base, tundra,  (188, 194, 184), 0.78)

# 高程分层带（游戏式色阶）
bands = [(0, 0.00), (200, 0.05), (600, 0.16), (1200, 0.34), (2200, 0.52), (3400, 0.70), (4600, 0.86)]
bandcol = [(196, 188, 132), (188, 178, 120), (176, 160, 108), (160, 140, 98), (150, 126, 96), (172, 158, 148), (216, 214, 212)]
h = land_h
band = np.zeros((OH, OW), np.float32)
for (hh, v) in bands:
    band = np.where(h >= hh, v, band)
band = blur2(band, 1)
strength = np.where(h > 200, 1.0, h/200*1.0)*0.55
for i, v in enumerate([b[1] for b in bands]):
    pass
bimg = np.zeros((OH, OW, 3), np.float32)
edges = [0, 200, 600, 1200, 2200, 3400, 4600, 9000]
for i in range(len(edges)-1):
    lo, hi = edges[i], edges[i+1]
    m = ((h >= lo) & (h < hi)).astype(np.float32)
    m = blur2(m, 1)
    bimg = bimg*(1-m[..., None]) + np.array(bandcol[i], np.float32)*m[..., None]
base = base*(1-strength[..., None]) + bimg*strength[..., None]

# ---------- 海 ----------
water = eN <= 0
deep = np.clip((-e)/5600, 0, 1)**0.85
seaShallow = np.array([104, 156, 168], np.float32)
seaMid     = np.array([46,  96, 116], np.float32)
seaDeep    = np.array([18,  46, 62],  np.float32)
sea = seaShallow*(1-deep[..., None]) + seaMid*deep[..., None]
deep2 = np.clip((deep-0.45)/0.55, 0, 1)[..., None]
sea = sea*(1-deep2) + seaDeep*deep2

landm = (eN > 0).astype(np.float32)
edge = blur2(blur2(blur2(landm, 2), 2), 2)
shelf = np.clip((edge-0.02)/0.30, 0, 1)*water
sea = sea*(1-shelf[..., None]) + np.array([146, 190, 196], np.float32)*(0.55*shelf[..., None])

# 海底纹理（低频）
rng = np.random.default_rng(31)
tn = blur2(blur2(rng.normal(0, 1, e.shape), 3), 3)
sea = sea*(1 + (tn*0.04)[..., None])

col = np.where(water[..., None], np.clip(sea, 0, 255), base)
sh = np.where(water, 1.0 + (tn*0.02), shade)[..., None]
img = np.clip(col*sh, 0, 255)

# ---------- 海岸线：描边 + 内高光（游戏地图最关键的一笔） ----------
soft = blur2(landm, 1)
coast_glow = np.clip((soft-landm)*1.6, 0, 1)[..., None]      # 陆地外侧一圈
img = img*(1-0.55*coast_glow) + np.array([236, 232, 208], np.float32)*(0.55*coast_glow)

inner = np.clip((landm - blur2(landm, 3))*2.4, 0, 1)[..., None]  # 陆内侧
img = img*(1-0.18*inner) + np.array([255, 250, 232], np.float32)*(0.18*inner)

# 硬线：海侧一像素深色
hard = np.clip((np.clip(blur2(landm, 1)-landm, 0, 1))*3.0, 0, 1)
hard = np.clip(hard - np.clip((landm-soft)*0.0, 0, 1), 0, 1)[..., None]
img = img*(1-0.30*hard) + np.array([32, 62, 74], np.float32)*(0.30*hard)

# ---------- 纸纹 + 侧压暗 ----------
grain = (blur2(rng.normal(0, 1, e.shape), 0)*0 + rng.normal(0, 1, e.shape))
grain = 1 + grain*0.012
img = np.clip(img*grain[..., None], 0, 255)

yy, xx = np.mgrid[0:OH, 0:OW]
vx = (xx/OW-0.5)*2; vy = (yy/OH-0.5)*2
vig = 1 - 0.10*np.clip((vx**2*0.9 + vy**2*1.1)-0.35, 0, 1)
img = np.clip(img*vig[..., None], 0, 255)

od = (~inside)[..., None]
img = np.where(od, np.array([22, 52, 68], np.float32), img)

out = Image.fromarray(img.astype(np.uint8), 'RGB')
out = out.filter(ImageFilter.UnsharpMask(radius=1.6, percent=55, threshold=2))
out = ImageEnhance.Color(out).enhance(1.22)
out = ImageEnhance.Contrast(out).enhance(1.05)
out.save(os.path.join(AST, 'terrain.jpg'), quality=76, optimize=True, progressive=True)
print('terrain v5', out.size, round(os.path.getsize(os.path.join(AST,'terrain.jpg'))/1024), 'KB')
