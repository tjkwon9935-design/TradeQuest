"""홈 화면 도트 지도: 파도·구름·화물선이 움직이고, 진행 중인 거래가 있으면 해당 거래처로 항해한다.

게임 규칙·저장 데이터는 읽기만 하고 바꾸지 않는다. 입력은 거래 제안 목록(offers)과 목적지 거래처 ID뿐이다.
같은 도시의 거래처(예: 도쿄 3곳)는 지도에서 핀 하나를 함께 쓴다. 도시·항로는 assets/map/geo.json에 있다.

phase
  idle  : 항구에서 대기 (진행 중 거래 없음 / 정산 직후)
  ready : 항구에서 출항 대기, 목적지 항로를 노란 점선으로 표시 (공급업체·운송 선택 단계)
  sail  : 항로를 따라 항해 (돌발 상황 대응 단계)
"""

import base64
import json
from functools import lru_cache
from pathlib import Path

MAP = Path(__file__).resolve().parent.parent / "assets" / "map"
GEO = json.loads((MAP / "geo.json").read_text(encoding="utf-8"))
PHASES = ("idle", "ready", "sail")


@lru_cache(maxsize=None)
def _b64(name):
    return base64.b64encode((MAP / name).read_bytes()).decode()


@lru_cache(maxsize=None)
def _animation_b64(name):
    asset = MAP.parent / "animations" / name
    return base64.b64encode(asset.read_bytes()).decode()


def city_of(buyer_id):
    """거래처 ID가 속한 도시 키. 지도에 없는 거래처면 None."""
    return GEO["buyers"].get(buyer_id)


def build_html(offers, destination=None, phase="idle", label="", demo=False):
    """destination: 목적지 거래처 ID (없으면 None). 지도에 없는 ID는 무시한다."""
    if phase not in PHASES:
        phase = "idle"
    by_city = {}
    for offer in offers:
        city = city_of(offer.get("buyer_id") or offer.get("source_offer_id") or offer.get("id"))
        if city:
            by_city.setdefault(city, []).append(offer)
    cities = []
    for key, c in GEO["cities"].items():
        items = by_city.get(key, [])
        state = "reorder" if any(o.get("repeat_number") or o.get("is_recontract") or o.get("is_recontract_recovery") for o in items) else ("new" if items else "none")
        products = " · ".join(dict.fromkeys(o["product"] for o in items if o.get("product")))
        cities.append({
            "id": key, "name": c["name"], "x": c["pos"][0], "y": c["pos"][1], "route": c["route"],
            "dx": c["dx"], "dy": c["dy"], "state": state, "tip": " · ".join(filter(None, (c["name"], products))),
        })
    dest = city_of(destination)
    if dest is None:
        phase = "idle"  # 목적지를 알 수 없으면 항구에 머문다
    data = json.dumps(
        {"cities": cities, "dest": dest, "phase": phase, "label": label, "demo": demo,
         "port": GEO["port"], "hq": GEO["hq"]},
        ensure_ascii=False,
    ).replace("</", "<\\/")
    images = {n: _b64(f"{n}.png") for n in ("land", "ship", "sea", "clouds", "shadows")}
    # 사용자가 제작한 8프레임 대형 파도 자산을 지도 위의 개별 물결로 재사용한다.
    images["wave"] = _animation_b64("ocean_wave_sheet.png")
    return TEMPLATE.replace("__DATA__", data).replace("__IMAGES__", json.dumps(images))


def render(offers, destination=None, phase="idle", label="", height=520):
    import streamlit.components.v1 as components
    components.html(build_html(offers, destination, phase, label), height=height)


TEMPLATE = r"""<!doctype html><html lang="ko"><head><meta charset="utf-8">
<style>
html,body{margin:0;height:100%;background:#A9DDF2;overflow:hidden;font-family:'Noto Sans KR',sans-serif}
#stage{position:absolute;left:0;top:0;width:480px;height:270px;transform-origin:0 0}
canvas{position:absolute;inset:0;width:480px;height:270px;image-rendering:pixelated}
.tag{position:absolute;white-space:nowrap;font-size:6.5px;font-weight:900;color:#1D4963;background:#fff;border-radius:3px;padding:1px 3px;box-shadow:0 1px 0 rgba(29,73,99,.35)}
.hq{background:#1D4963;color:#fff;font-size:8px;padding:2px 5px}
.lock{background:rgba(255,255,255,.75);font-weight:700}
.pin{position:absolute;width:5px;height:5px;margin:-3px 0 0 -3px;background:#1D4963;border:1px solid #fff}
.pin.new{background:#FFC857}.pin.reorder{background:#24B8A5}
.pin.new::after,.pin.reorder::after{content:"";position:absolute;inset:-1px;border:1px solid currentColor;animation:p 1.6s steps(6) infinite}
.pin.new{color:#FFC857}.pin.reorder{color:#24B8A5}
@keyframes p{from{transform:scale(1);opacity:1}to{transform:scale(2.4);opacity:0}}
#chip{position:absolute;left:10px;top:10px;z-index:9;display:inline-flex;align-items:center;gap:7px;padding:5px 11px;border:1px solid rgba(29,73,99,.12);border-radius:999px;background:rgba(242,250,252,.92);color:#1D4963;font-size:13px;font-weight:800;box-shadow:0 2px 8px rgba(29,73,99,.12)}
#chip i{width:8px;height:8px;border-radius:50%;background:#24B8A5;box-shadow:0 0 0 3px rgba(36,184,165,.18)}#chip.sail i{background:#FFC857;box-shadow:0 0 0 3px rgba(255,200,87,.25)}
#demo{position:absolute;right:8px;top:8px;z-index:9}#demo button{margin-left:4px;font:700 12px sans-serif}
</style></head><body><div id="stage"><canvas id="c" width="480" height="270"></canvas><div id="ui"></div></div>
<div id="chip" hidden><i></i><span></span></div>
<div id="demo" hidden></div>
<script>
const D=__DATA__, IMG=__IMAGES__, W=480, H=270, PORT=D.port;
const load=n=>new Promise(r=>{const i=new Image();i.onload=()=>r(i);i.src='data:image/png;base64,'+IMG[n]});
const stage=document.getElementById('stage'), ui=document.getElementById('ui');
function fit(){const k=Math.min(innerWidth/W,innerHeight/H);stage.style.transform=`translate(${(innerWidth-W*k)/2}px,${(innerHeight-H*k)/2}px) scale(${k})`}
addEventListener('resize',fit);fit();
const tag=(t,x,y,c)=>{const e=document.createElement('div');e.className='tag '+(c||'');e.textContent=t;e.style.left=x+'px';e.style.top=y+'px';ui.appendChild(e)};
tag('우리 회사 본사',D.hq[0]-43,D.hq[1]-21,'hq');tag('중국 · 추후',70,70,'lock');tag('미국 방향 → 추후',384,246,'lock');tag('← 베트남 · 추후',4,252,'lock');
const hq=document.createElement('div');hq.className='pin';hq.style.cssText=`left:${D.hq[0]}px;top:${D.hq[1]}px;background:#FF8978`;ui.appendChild(hq);
for(const c of D.cities){const p=document.createElement('div');p.className='pin '+c.state;p.style.left=c.x+'px';p.style.top=c.y+'px';p.title=c.tip;ui.appendChild(p);
  tag(c.name,c.x+c.dx,c.y+c.dy,c.state=='none'?'lock':'')}
// 구름: [모양, y, 속도(px/ms), 좌우반전, 시작 위치, 투명도]
// 구름은 크기·높이·속도를 조금씩 달리해 같은 간격으로 흘러가는 느낌을 줄인다.
const CLOUDS=[
  [0,16,.0068,0,0,.94,1.00],
  [1,48,.0082,1,170,.86,.90],
  [0,92,.0058,1,310,.78,.92],
  [1,150,.0070,0,60,.88,.94],
  [0,196,.0088,0,240,.90,.92],
  [1,236,.0061,1,400,.82,.88],
  [0,124,.0075,0,120,.76,.78],
  [1,28,.0054,0,330,.82,.76],
  [0,174,.0064,1,20,.84,.82],
  [1,70,.0062,0,245,.73,.72],
  [0,108,.0080,1,430,.70,.74],
  [1,210,.0056,0,150,.72,.78],
  [0,252,.0072,1,280,.62,.70],
  [1,8,.0050,1,92,.68,.66]
];
let dest=D.dest, phase=D.phase, t0=performance.now();
const RM=matchMedia('(prefers-reduced-motion: reduce)').matches;
if(D.label){const c=document.getElementById('chip');c.hidden=false;c.className=phase;c.lastChild.textContent=D.label}
if(D.demo){const d=document.getElementById('demo');d.hidden=false;[['대기',null],['도쿄','JP_YUZU_01'],['삿포로','JP_RAMEN_01'],['후쿠오카','JP_SEAWEED_01']].forEach(([n,id])=>{const b=document.createElement('button');b.textContent=n;b.onclick=()=>{dest=id;phase=id?'sail':'idle';t0=performance.now()};d.appendChild(b)})}
function route(){const c=D.cities.find(x=>x.id==dest);return c?[PORT,...c.route]:null}
function at(pts,u){let L=[],tot=0;for(let i=1;i<pts.length;i++){const l=Math.hypot(pts[i][0]-pts[i-1][0],pts[i][1]-pts[i-1][1]);L.push(l);tot+=l}
  let d=u*tot;for(let i=0;i<L.length;i++){if(d<=L[i]){const f=d/L[i];return[pts[i][0]+(pts[i+1][0]-pts[i][0])*f,pts[i][1]+(pts[i+1][1]-pts[i][1])*f]}d-=L[i]}return pts[pts.length-1]}
Promise.all(['land','ship','sea','clouds','shadows','wave'].map(load)).then(([land,ship,sea,clouds,shadows,wave])=>{
const g=document.getElementById('c').getContext('2d');g.imageSmoothingEnabled=false;
const sw=ship.width/8, sh=ship.height, wv=sea.width/8, wh=sea.height, ww=wave.width/8, waveH=wave.height;
// 파도 레이어는 따로 그린 뒤, 천천히 움직이는 부드러운 얼룩(바람 무늬)으로 가려서 군데군데 일렁이게 한다
const mk=()=>{const c=document.createElement('canvas');c.width=W;c.height=H;const x=c.getContext('2d');x.imageSmoothingEnabled=false;return[c,x]};
const [wc,wx]=mk();
// 일정한 수평 줄무늬를 피하기 위해 파도 줄마다 간격·속도·방향·프레임을 다르게 준다.
const WAVE_SPACING=[9,11,8,10,9,12,8,11];
const WAVE_SPEEDS=[.0010,.00145,.00092,.00135,.00108,.00158];
const FOAM_GLINTS=[
  [18,18,.010,5,.23,0],[92,42,.007,4,.18,1.1],[174,29,.009,6,.20,2.4],
  [252,58,.006,5,.18,3.2],[330,34,.011,4,.22,4.3],[420,73,.007,6,.18,5.1],
  [52,112,.008,5,.17,2.0],[145,142,.010,4,.20,3.7],[224,126,.006,6,.18,1.4],
  [305,166,.009,5,.20,4.9],[386,138,.007,4,.17,.7],[115,214,.008,6,.18,5.7],
  [275,232,.006,5,.19,2.8],[446,198,.009,4,.17,1.8]
];
// SpriteLab에서 만든 넓은 파도 6개를 서로 다른 위치·크기·위상으로 배치한다.
const WAVE_PATCHES=[
  [208,8,.00028,0,.78,.25],
  [292,42,.00034,1,.70,.22],
  [216,174,.00025,2,.82,.24],
  [300,220,.00031,3,.72,.22],
  [382,162,.00027,4,.68,.19],
  [255,104,.00036,5,.58,.17]
];
function cloudX(c,T){
  const scale=c[6]||1, cw=64*scale;
  return ((T*c[2]+c[4])%(W+cw))-cw;
}
function cloudY(c,i,T){
  return c[1]+Math.round(Math.sin(T*.00055+i*1.63)*1.2);
}
const water=g.createLinearGradient(0,0,0,H);
water.addColorStop(0,'#80C9E6');water.addColorStop(.52,'#8AD0EE');water.addColorStop(1,'#9BD9EB');
function frame(now){
  const T=RM?0:now-t0, f=Math.floor(T/120)%8;
  // 수면 바탕에 아주 약한 세로 색 농담을 줘 깊이감을 만든다.
  g.fillStyle=water;g.fillRect(0,0,W,H);

  // 서로 다른 속도와 높이로 움직이는 파도 띠. 8프레임 스프라이트를 행마다 어긋나게 재생한다.
  wx.clearRect(0,0,W,H);
  let y=-8,row=0;
  while(y<H+10){
    const frameDuration=310+(row%4)*73;
    const waveFrame=((Math.floor(T/frameDuration)+row*3)%8+8)%8;
    const dir=row%2===0?1:-1;
    const speed=WAVE_SPEEDS[row%WAVE_SPEEDS.length];
    const drift=Math.floor(T*speed)*dir+(row*13)%wv;
    const offset=((drift%wv)+wv)%wv;
    const verticalDrift=Math.round(Math.sin(T*.00042+row*1.37)*.65);
    for(let x=-wv;x<W+wv;x+=wv){
      const localWobble=Math.round(Math.sin(T*.00058+x*.035+row*1.9)*1.15);
      const variation=Math.abs(Math.sin((row+2)*8.733+(Math.floor(x/wv)+5)*27.119));
      wx.globalAlpha=.16+variation*.06;
      wx.drawImage(sea,waveFrame*wv,0,wv,wh,
        Math.round(x+offset),Math.round(y+verticalDrift+localWobble),wv,wh);
    }
    y+=WAVE_SPACING[row%WAVE_SPACING.length];
    row++;
  }

  // 작은 흰색·민트색 물결 반사광을 불규칙한 위치에 흘려 반복 타일 느낌을 완화한다.
  wx.globalAlpha=1;
  for(const [baseX,baseY,speed,width,alpha,phase] of FOAM_GLINTS){
    const x=Math.round(((baseX+T*speed+phase*19)%(W+20))-10);
    const y=Math.round(baseY+Math.sin(T*.0011+phase)*1.5);
    wx.globalAlpha=alpha;
    wx.fillStyle='#F2FAFC';wx.fillRect(x,y,width,1);
    wx.fillStyle='#24B8A5';wx.fillRect(x+2,y+1,Math.max(2,width-3),1);
  }
  wx.globalAlpha=1;
  g.globalAlpha=.68;g.drawImage(wc,0,0);g.globalAlpha=1;
  // 넓은 물결은 바다 위에만 먼저 그려 지형이 자연스럽게 위를 덮도록 한다.
  WAVE_PATCHES.forEach(([baseX,baseY,speed,phase,scale,alpha],i)=>{
    const waveFrame=((Math.floor(T/(210+(i%3)*55))+i*2)%8+8)%8;
    const x=Math.round(baseX+Math.sin(T*speed+phase)*5);
    const y=Math.round(baseY+Math.sin(T*speed*.72+phase*1.4)*1.5);
    g.save();g.globalAlpha=alpha;
    // 스프라이트 프레임의 가장자리 2px를 제외해 프레임 구분선이 보이지 않게 한다.
    g.drawImage(wave,waveFrame*ww+2,0,ww-4,waveH,x,y,(ww-4)*scale,waveH*scale);
    g.restore();
  });

  // 구름 그림자는 육지 아래에 깔아 해안선 위로 뜨지 않도록 한다.
  CLOUDS.forEach((c,i)=>{
    const scale=c[6]||1,cw=64*scale,ch=24*scale,x=Math.round(cloudX(c,T)),y=Math.round(cloudY(c,i,T));
    g.save();g.globalAlpha=c[5]*.46;
    g.drawImage(shadows,c[0]*64,0,64,24,x+Math.round(9*scale),y+Math.round(20*scale),cw,ch);
    g.restore();
  });
  g.drawImage(land,0,0);
  // 항로
  const R=route(),ox=-(T/60|0)%8;
  const pts=R||[PORT,...D.cities[0].route];g.save();g.strokeStyle=R?'#FFC857':'rgba(29,73,99,.55)';g.lineWidth=1.5;g.setLineDash([2,4]);g.lineDashOffset=R&&!RM?ox:0;
  g.beginPath();pts.forEach((p,i)=>i?g.lineTo(p[0],p[1]):g.moveTo(p[0],p[1]));g.stroke();g.restore();
  // 구름은 크기와 높이에 미세한 차이를 주고, 천천히 위아래로 흔들리게 한다.
  CLOUDS.forEach((c,i)=>{
    const scale=c[6]||1,cw=64*scale,ch=24*scale,x=Math.round(cloudX(c,T)),y=Math.round(cloudY(c,i,T));
    g.save();g.globalAlpha=c[5];
    if(c[3]){
      g.translate(x+cw,y);g.scale(-1,1);
      g.drawImage(clouds,c[0]*64,0,64,24,0,0,cw,ch);
    }else{
      g.drawImage(clouds,c[0]*64,0,64,24,x,y,cw,ch);
    }
    g.restore();
  });
  // 배
  let pos=PORT,a=1,sail=false;
  if(R&&phase=='sail'){const c=RM?9000:T%20000;a=c<1000?c/1000:c>17500?Math.max(0,1-(c-17500)/1000):1;
    const u=c<1500?0:c>14500?1:(c-1500)/13000;const e=u<.5?2*u*u:1-Math.pow(-2*u+2,2)/2;pos=at(R,e);sail=u>0&&u<1}
  const bob=Math.round(Math.sin(T/700)*0.8);
  g.globalAlpha=a;
  if(sail)for(let i=1;i<=5;i++){g.fillStyle=`rgba(255,255,255,${.8-i*.14})`;g.fillRect(Math.round(pos[0]-sw/2+4-i*6),Math.round(pos[1]-1+(i%2)),5-(i>3?2:0),1)}
  g.drawImage(ship,f*sw,0,sw,sh,Math.round(pos[0]-sw/2),Math.round(pos[1]-sh+bob),sw,sh);
  g.globalAlpha=1;
  if(!RM)requestAnimationFrame(frame)}
requestAnimationFrame(frame)});
</script></body></html>"""
