"""홈 도트 지도(map_scene)의 데이터·에셋·HTML 생성 검증. Streamlit 없이 실행된다."""
import json
import struct
from pathlib import Path

from core.game_data import OPPORTUNITIES
from ui import map_scene

ROOT = Path(__file__).resolve().parents[1]
MAP = ROOT / "assets" / "map"


def _offers(reorder_ids=()):
    return [{**o, "buyer_id": o["id"], "source_offer_id": o["id"],
             "repeat_number": 1 if o["id"] in reorder_ids else 0} for o in OPPORTUNITIES]


def _data(html):
    start = html.index("const D=") + len("const D=")
    return json.loads(html[start:html.index(", IMG=", start)])


def test_map_assets_are_valid_png():
    for name in ("land", "ship", "sea", "clouds", "shadows"):
        data = (MAP / f"{name}.png").read_bytes()
        assert data[:8] == b"\x89PNG\r\n\x1a\n", name
    assert struct.unpack(">II", (MAP / "land.png").read_bytes()[16:24]) == (480, 270)
    for name in ("ship", "sea"):  # 8프레임 가로 시트
        assert struct.unpack(">I", (MAP / f"{name}.png").read_bytes()[16:20])[0] % 8 == 0, name


def test_every_game_buyer_has_a_city_with_route():
    geo = map_scene.GEO
    for opportunity in OPPORTUNITIES:
        city = geo["buyers"].get(opportunity["id"])
        assert city in geo["cities"], f"지도에 없는 거래처: {opportunity['id']}"
    for key, city in geo["cities"].items():
        assert len(city["route"]) >= 2 and len(city["pos"]) == 2, key


def test_city_pin_state_and_tooltip_merge_buyers_of_same_city():
    html = map_scene.build_html(_offers(reorder_ids=("JP_TOKYO_GRAND_01",)))
    cities = {c["id"]: c for c in _data(html)["cities"]}
    assert cities["tokyo"]["state"] == "reorder"  # 도쿄 거래처 중 하나만 재주문이어도 강조
    assert cities["osaka"]["state"] == "new"
    assert map_scene.build_html([]).count('"state": "none"') == len(map_scene.GEO["cities"])


def test_phase_and_destination_handling():
    data = _data(map_scene.build_html(_offers(), "JP_SHIZUOKA_TECH_01", "sail", "운송 중"))
    assert (data["dest"], data["phase"], data["label"]) == ("shizuoka", "sail", "운송 중")
    unknown = _data(map_scene.build_html(_offers(), "JP_NOT_ON_MAP", "sail"))
    assert unknown["dest"] is None and unknown["phase"] == "idle"  # 지도에 없는 거래처는 항구 대기
    assert _data(map_scene.build_html(_offers(), None, "bogus"))["phase"] == "idle"


def test_unknown_buyer_offer_does_not_break_the_map():
    offers = _offers() + [{"id": "JP_FUTURE_01", "buyer_id": "JP_FUTURE_01", "product": "미래 상품", "repeat_number": 0}]
    assert map_scene.build_html(offers)


def test_html_embeds_data_safely():
    offers = _offers()
    offers[0]["product"] = "</script><b>x"
    html = map_scene.build_html(offers, label="</script>")
    assert html.count("</script>") == 1  # 데이터 안의 </script>가 스크립트를 닫지 못한다


def test_headquarters_is_spaced_away_from_japan():
    geo = map_scene.GEO
    hq = geo["hq"]
    fukuoka = geo["cities"]["fukuoka"]["pos"]
    distance = ((hq[0] - fukuoka[0]) ** 2 + (hq[1] - fukuoka[1]) ** 2) ** 0.5
    assert hq == [166, 82]
    assert distance >= 115  # 본사와 일본 서부의 시각적 간격 확보


def test_cloud_layer_has_more_varied_clouds_and_wave_motion():
    import re

    match = re.search(r"const CLOUDS=\[(.*?)\];", map_scene.TEMPLATE, re.S)
    assert match, "구름 설정이 없습니다."
    cloud_count = len(re.findall(r"^\s*\[\d", match.group(1), re.M))
    assert cloud_count >= 14
    assert "const WAVE_SPACING=" in map_scene.TEMPLATE
    assert "const WAVE_SPEEDS=" in map_scene.TEMPLATE
    assert "const FOAM_GLINTS=" in map_scene.TEMPLATE


def test_map_uses_uploaded_animated_wave_asset():
    html = map_scene.build_html([])
    assert '"wave":' in html
    assert "const WAVE_PATCHES=" in html
    assert "const waveFrame=" in html or "const waveFrame" in html


def test_japan_territory_is_enlarged_and_shifted_down():
    geo = map_scene.GEO
    # 지도 좌표 기준: 일본 열도와 거래처 핀이 함께 아래쪽으로 이동·확대되었다.
    fx, fy = geo["cities"]["fukuoka"]["pos"]
    tx, ty = geo["cities"]["tokyo"]["pos"]
    sx, sy = geo["cities"]["sapporo"]["pos"]
    assert 254 <= fx <= 256 and 216 <= fy <= 219
    assert 388 <= tx <= 390 and 191 <= ty <= 194
    assert 412 <= sx <= 414 and 104 <= sy <= 107
    # 일본 도시 핀 전체가 본사보다 충분히 아래에 있고 지도 안에 남아 있다.
    for city in geo["cities"].values():
        x, y = city["pos"]
        assert 225 <= x < 480
        assert 48 <= y < 230
    # 일본은 직전 v2보다 추가 54px 하향 이동했고, 확대 비율은 유지한다.
    script = (ROOT / "tools" / "make_map_assets.py").read_text(encoding="utf-8")
    assert "JP_OFFSET_X, JP_OFFSET_Y = -8.0, 82.0" in script
    # 한국에서 일본으로 향하는 출발 항구와 본사는 기존 위치를 유지한다.
    assert geo["port"] == [267, 120]
    assert geo["hq"] == [166, 82]
