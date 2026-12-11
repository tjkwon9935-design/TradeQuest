"""홈 지도 에셋 생성. 사용자가 만든 도트 시트(ocean/cargo)를 지도 크기에 맞게 줄이고, 육지를 그린다."""
import random, sys
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("Downloads")
OUT = Path(__file__).resolve().parent.parent / "assets" / "map"
W, H = 480, 270
import json
LON0, LON1, LAT0, LAT1 = 110, 148, 20, 46
def proj(lon, lat):
    sx, sy = W / (LON1 - LON0), H / (LAT1 - LAT0)
    t = min(1, max(0, (lon - 129.45) / 0.35)); gap = -22 + 38 * t * t * (3 - 2 * t)  # 한국-일본 사이 해협(경도 129.45~129.8)에서 일본 전체를 오른쪽으로 민다
    return ((lon - LON0) * sx + gap, (LAT1 - lat) * sy)

# 일본 열도는 한국·중국 본토와 시각적으로 분리되도록 조금 더 크게, 아래쪽에 배치한다.
# 확대 중심을 동쪽에 두어 일본 동쪽 해안이 480px 지도 경계에서 잘리지 않게 한다.
JP_SCALE, JP_CENTER_X, JP_CENTER_Y = 1.14, 350.0, 82.0
JP_OFFSET_X, JP_OFFSET_Y = -8.0, 82.0  # 현재 지도에서 일본 열도를 추가로 54px 아래로 이동

def transform_japan_xy(x, y):
    return (JP_CENTER_X + (x - JP_CENTER_X) * JP_SCALE + JP_OFFSET_X,
            JP_CENTER_Y + (y - JP_CENTER_Y) * JP_SCALE + JP_OFFSET_Y)

def proj_japan(lon, lat):
    return transform_japan_xy(*proj(lon, lat))

def proj_route(lon, lat):
    # 한국 출발지 쪽의 첫 해상 접근점은 유지하고 일본 측 경유점만 새 해안선에 맞춘다.
    x, y = proj(lon, lat)
    return transform_japan_xy(x, y) if x >= 250 else (x, y)
MAINLAND = [(104,50),(136,50),(135,46),(132,43),(130.5,42.3),(129.7,41),(128,39.5),(127.5,39.2),(128.4,38.6),(129.3,37),(129.4,36),(129.4,35.3),(129.05,35.05),(128,34.7),(126.5,34.3),(126.4,35.5),(126.6,37),(125.2,37.7),(124.7,38.2),(125.3,39.4),(124.4,40),(123,39.6),(121.5,38.9),(121.2,38.8),(122,40.3),(121,40.8),(119,39.2),(118,38.9),(117.7,38.3),(118.9,37.5),(119,37.2),(120.5,37.4),(122.5,37.4),(121.4,36.5),(120.3,36),(119.2,35),(120.3,34.3),(121.2,32.5),(121.9,31.3),(122,29.9),(121.5,28.5),(120.5,27),(119.6,25.8),(118.2,24.5),(116.5,22.9),(114.2,22.3),(112,21.7),(110,20),(106,16)]
ISLANDS = {
 "honshu": [(140.3,41.4),(141.5,40.5),(141.9,39.5),(141.0,38.2),(141.0,37),(140.85,35.7),(139.9,34.9),(139.8,35.6),(139.6,35.1),(138.8,34.6),(138.2,34.6),(137.0,34.6),(136.9,35.0),(136.8,34.3),(135.75,33.45),(135.1,34.2),(135.4,34.6),(134.6,34.7),(133.5,34.45),(132.2,34.25),(130.95,34.0),(131.4,34.4),(132.7,35.4),(134.2,35.5),(135.3,35.7),(136.0,36.0),(136.8,36.8),(137.3,37.5),(138.2,37.2),(139.0,37.9),(139.9,39.0),(140.0,40.0),(139.9,40.6)],
 "kyushu": [(130.95,33.9),(131.8,33.6),(131.9,32.6),(131.5,31.4),(130.7,31.0),(130.2,31.4),(130.2,32.6),(129.7,32.8),(129.8,33.4),(130.4,33.6)],
 "shikoku": [(132.0,33.4),(132.5,33.95),(133.5,34.0),(134.6,34.2),(134.4,33.5),(133.6,33.3),(133.0,32.8),(132.5,32.8)],
 "hokkaido": [(140.0,41.4),(140.5,42.3),(141.0,43.2),(141.5,45.4),(141.9,45.5),(142.6,44.5),(143.9,44.2),(145.3,43.3),(143.9,42.0),(142.5,42.4),(141.2,42.5),(140.7,41.8)],
 "taiwan": [(121.0,25.3),(121.9,25.1),(121.5,23.5),(120.9,21.9),(120.2,22.8),(120.1,23.9)],
 "jeju": [(126.2,33.4),(126.9,33.5),(126.9,33.2),(126.3,33.2)],
 "tsushima": [(129.2,34.7),(129.5,34.7),(129.4,34.1),(129.1,34.3)],
}
rng = np.random.default_rng(7)
def wiggle(pts, amp=1.4):  # 해안선을 자연스럽게 울퉁불퉁하게
    out = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        n = max(1, int(np.hypot(x1 - x0, y1 - y0) / 3))
        for i in range(n):
            f = i / n; out.append((x0 + (x1 - x0) * f + rng.normal(0, amp), y0 + (y1 - y0) * f + rng.normal(0, amp)))
    return out
def mask_of(poly, japan=False):
    project = proj_japan if japan else proj
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).polygon(wiggle([project(*q) for q in poly]), fill=255); return np.array(m) > 0
def smooth(n):  # 부드러운 값 잡음
    big = Image.fromarray((rng.random((n + 2, (n + 2) * W // H + 1)) * 255).astype(np.uint8)).resize((W + W // n * 2, H + H // n * 2), Image.BICUBIC)
    return np.array(big)[H // n:H // n + H, W // n:W // n + W] / 255  # 가장자리 무늬를 피해 가운데만 쓴다
noise = sum(smooth(n) * w for n, w in ((4, .45), (9, .3), (20, .17), (45, .08)))
noise = (noise - noise.min()) / (noise.max() - noise.min())
land = mask_of(MAINLAND); jp = np.zeros((H, W), bool)
for k, v in ISLANDS.items():
    is_japan = k in ("honshu", "kyushu", "shikoku", "hokkaido")
    mk = mask_of(v, japan=is_japan); land |= mk
    if is_japan: jp |= mk
yy, xx = np.mgrid[0:H, 0:W]
kor = land & (xx > proj(125.6, 0)[0]) & (xx < proj(129.8, 0)[0]) & (yy > proj(0, 38.3)[1]) & (yy < proj(0, 33.9)[1])
def depth(m, steps):
    im = Image.fromarray((m * 255).astype(np.uint8)); d = np.zeros(m.shape); cur = im
    for i in range(steps):
        cur = cur.filter(ImageFilter.MinFilter(3)); d += np.array(cur) > 0
    return d
def grow(m, steps):
    cur = Image.fromarray((m * 255).astype(np.uint8)); d = np.zeros((H, W), int)
    for i in range(steps):
        cur = cur.filter(ImageFilter.MaxFilter(3)); d[(np.array(cur) > 0) & (d == 0)] = i + 1
    return d
inner = depth(np.pad(land, 20, 'edge'), 16)[20:-20, 20:-20] / 16  # 가장자리 육지가 해안처럼 깎이지 않게
h = np.where(jp, 1.0, .88) * (0.45 * noise + 0.55 * np.clip(inner * 1.4, 0, 1) + np.where(jp, 0.12 * inner, 0))
bayer = np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]]) / 16
BANDS = [(242,223,160),(190,228,140),(150,210,126),(115,189,112),(82,163,100),(60,136,92),(150,130,92),(140,150,158),(242,250,252)]
EDGE = [.14,.28,.42,.56,.68,.78,.86,.94]
idx = np.digitize(h + (bayer[yy % 4, xx % 4] - .5) * .07, EDGE)
img = np.zeros((H, W, 4), np.uint8)
col = np.array(BANDS)[idx].astype(float)
hp = np.pad(h, 1, 'edge'); shade = np.clip((h - hp[2:, 2:]) * 7, -.12, .12)[..., None]
col = np.clip(col * (1 + shade), 0, 255)
locked = land & ~jp & ~kor
col[locked] = col[locked] * .62 + np.array([158, 178, 172]) * .38
col[kor] = np.clip(col[kor] * .72 + np.array([36, 184, 165]) * .28 + 10, 0, 255)
img[land] = np.dstack([col, np.full((H, W), 255)])[land].astype(np.uint8)
d = grow(land, 9)
for lo, hi, c in ((1, 1, (29, 73, 99, 255)), (2, 3, (190, 240, 240, 215)), (4, 6, (140, 222, 238, 150)), (7, 9, (120, 206, 234, 80))):
    ring = (d >= lo) & (d <= hi) & (~land)
    if lo >= 4: ring &= (bayer[yy % 4, xx % 4] < (.9 if lo == 4 else .5))
    img[ring] = c
foam = (d == 2) & (rng.random((H, W)) > .6); img[foam] = (255, 255, 255, 255)
Image.fromarray(img).save(OUT / "land.png")
def P(lon, lat): x, y = proj(lon, lat); return [round(x), round(y)]
INLAND = [(130.6,34.35),(130.95,33.97),(132.0,34.08),(133.6,34.2),(134.7,34.45)]
PAC = [(129.6,34.3),(129.2,33.0),(129.8,31.2),(131.5,30.6),(133,31.8),(135,32.9),(137.5,34.0),(139.2,34.5)]
CITY = {  # 도시: (이름, 경도, 위도, 항로, 항구, 라벨 dx, dy)  — 같은 도시의 거래처는 한 핀을 함께 쓴다
 "tokyo": ("도쿄", 139.7, 35.7, PAC, (139.8,35.3), 5, -13),
 "osaka": ("오사카", 135.5, 34.7, INLAND, (135.2,34.5), -12, 8),
 "nagoya": ("나고야", 136.9, 35.2, PAC[:-2] + [(137.0,33.9)], (136.9,34.7), 8, -15),
 "fukuoka": ("후쿠오카", 130.4, 33.6, [(130.0,34.1)], (130.3,33.85), -34, -3),
 "sapporo": ("삿포로", 141.35, 43.06, PAC + [(140.8,35.2),(141.6,36.8),(142.3,39.5),(142.6,41.0)], (141.6,42.5), 6, -4),
 "kyoto": ("교토", 135.77, 35.0, INLAND, (135.2,34.5), -26, -15),
 "yokohama": ("요코하마", 139.64, 35.45, PAC, (139.7,35.2), 4, 4),
 "kobe": ("고베", 135.2, 34.7, INLAND, (135.1,34.58), -28, -4),
 "sendai": ("센다이", 140.9, 38.27, PAC + [(140.8,35.2),(141.6,36.8)], (141.3,38.0), 6, 2),
 "chiba": ("치바", 140.12, 35.6, PAC, (140.0,35.3), 7, -5),
 "saitama": ("사이타마", 139.45, 36.15, PAC, (139.8,35.3), -14, -20),
 "shizuoka": ("시즈오카", 138.38, 34.98, PAC[:-1] + [(138.3,34.4)], (138.45,34.7), -34, 3),
}
BUYER_CITY = {  # 거래처 ID: 도시. 새 거래처를 추가하면 여기에 한 줄만 더하면 된다
 "JP_YUZU_01": "tokyo", "JP_TOKYO_LIFE_01": "tokyo", "JP_TOKYO_GRAND_01": "tokyo",
 "JP_COSMETICS_01": "osaka", "JP_OSAKA_PREMIUM_01": "osaka",
 "JP_COMPONENTS_01": "nagoya", "JP_NAGOYA_ADVANCED_01": "nagoya",
 "JP_SEAWEED_01": "fukuoka", "JP_FUKUOKA_PREMIUM_01": "fukuoka",
 "JP_RAMEN_01": "sapporo", "JP_KIMCHI_01": "kyoto", "JP_LIVING_01": "yokohama",
 "JP_STATIONERY_01": "kobe", "JP_KOBE_DAILY_01": "kobe", "JP_MACHINE_01": "sendai",
 "JP_CHIBA_FOOD_01": "chiba", "JP_SAITAMA_BEAUTY_01": "saitama", "JP_SHIZUOKA_TECH_01": "shizuoka",
}
def P_JP(lon, lat): x, y = proj_japan(lon, lat); return [round(x), round(y)]
def P_ROUTE(lon, lat): x, y = proj_route(lon, lat); return [round(x), round(y)]
geo = {"port": P(129.9, 34.4), "hq": [166, 82],
       "cities": {k: {"name": v[0], "pos": P_JP(v[1], v[2]), "route": [P_ROUTE(*q) for q in v[3]] + [P_JP(*v[4])], "dx": v[5], "dy": v[6]} for k, v in CITY.items()},
       "buyers": BUYER_CITY}
(OUT / "geo.json").write_text(json.dumps(geo, ensure_ascii=False))
def frames(sheet, n, size, scale):
    s = Image.open(SRC / sheet).convert("RGBA"); out = []
    for i in range(n):
        f = s.crop((i * size[0], 0, (i + 1) * size[0], size[1]))
        out.append(f.resize((size[0] * scale // 100, size[1] * scale // 100), Image.NEAREST))
    return out
def pack(fr, name):
    box = None
    for f in fr:
        b = f.getbbox(); box = b if box is None else (min(box[0],b[0]),min(box[1],b[1]),max(box[2],b[2]),max(box[3],b[3]))
    fr = [f.crop(box) for f in fr]; w, h = fr[0].size
    sheet = Image.new("RGBA", (w * len(fr), h))
    for i, f in enumerate(fr): sheet.paste(f, (i * w, 0))
    sheet.save(OUT / name); return w, h
print("ship", pack(frames("the_cargo_animation_sheet.png", 8, (254, 127), 29), "ship.png"))
def soften(f):  # 검은 외곽선은 짙은 청록으로, 오른쪽 끝 2칸은 잘라 이어 붙이기 좋게 만든다
    f = f.copy(); px = f.load()
    for y in range(f.height):
        for x in range(f.width):
            r, g, b_, a_ = px[x, y]
            if a_ and max(r, g, b_) < 70: px[x, y] = (22, 112, 165, 255)
    return f.crop((0, 0, f.width - 2, f.height))
print("sea", pack([soften(f) for f in frames("the_ocean_animation_sheet.png", 8, (92, 46), 50)], "sea.png"))

def cloud(seed):
    r = random.Random(seed); im = Image.new("L", (64, 24), 0); d = ImageDraw.Draw(im)
    for _ in range(7):
        x, y, rad = r.randint(10, 46), r.randint(11, 15), r.randint(5, 9); d.ellipse((x-rad, y-rad//1.3, x+rad, y+rad//1.3), fill=255)
    a = np.array(im) > 0; out = np.zeros((24, 64, 4), np.uint8)
    out[a] = (255, 255, 255, 235); low = a & ~np.roll(a, -2, 0); out[low] = (205, 232, 246, 235)
    sh_ = np.zeros_like(out); sh_[a] = (29, 73, 99, 60)
    return Image.fromarray(out), Image.fromarray(sh_)
c1, s1 = cloud(3); c2, s2 = cloud(11)
for n, a, b in (("clouds.png", c1, c2), ("shadows.png", s1, s2)):
    s = Image.new("RGBA", (128, 24)); s.paste(a, (0, 0)); s.paste(b, (64, 0)); s.save(OUT / n)
