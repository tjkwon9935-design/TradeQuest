from core.game_data import EVENTS, OPPORTUNITIES
from core.game_engine import evaluate_contract, select_random_event


def test_eighteen_unique_buyers_and_six_per_rank():
    assert len({o["id"] for o in OPPORTUNITIES}) == len({o["buyer"] for o in OPPORTUNITIES}) == 18
    assert {rank: sum(o["required_rank"] == rank for o in OPPORTUNITIES) for rank in (1, 2, 3)} == {
        1: 6, 2: 6, 3: 6
    }
    assert all(o.get("buyer_style") for o in OPPORTUNITIES)
    legacy_ids = {
        "JP_YUZU_01", "JP_COSMETICS_01", "JP_COMPONENTS_01", "JP_SEAWEED_01",
        "JP_RAMEN_01", "JP_KIMCHI_01", "JP_LIVING_01", "JP_STATIONERY_01", "JP_MACHINE_01",
    }
    assert legacy_ids.issubset({o["id"] for o in OPPORTUNITIES})


def test_every_offer_can_profit_on_time():
    import random

    for index, offer in enumerate(OPPORTUNITIES):
        event_id = select_random_event(offer["product_group"], rng=random.Random(17 + index))
        event_offer = {**offer, "event_id": event_id}
        results = [evaluate_contract(event_offer, offer["target_unit_price"], "premium", "express", choice)
                   for choice in EVENTS[event_id]["choices"]]
        assert any(r["profit"] > 0 and r["days_late"] == 0 for r in results), (offer["id"], event_id)


def test_icons_exist():
    from pathlib import Path
    folder = Path(__file__).resolve().parents[1] / "assets" / "icons"
    names = ["logo", "home", "market", "deal", "result", "growth", "history", "guide", "settings",
             "month", "cash", "reputation", "deals", "celebrate", "on_time", "late"]
    names += [f"supplier_{c}" for c in ("budget", "balanced", "premium")]
    names += [f"ship_{c}" for c in ("economy", "express")]
    names += [event["icon"] for event in EVENTS.values()]
    names += [choice["icon"] for event in EVENTS.values() for choice in event["choices"].values()]
    assert [n for n in names if not (folder / f"{n}.png").exists()] == []
    assert len(EVENTS) == 10


def test_buyer_and_notification_nav_icons_exist():
    from pathlib import Path
    folder = Path(__file__).resolve().parents[1] / "assets" / "icons"
    assert (folder / "buyers.png").exists()
    assert (folder / "bell.png").exists()
    for city in ("tokyo", "osaka", "nagoya", "fukuoka", "sapporo", "kyoto", "yokohama", "kobe", "sendai"):
        assert (folder / f"buyer_{city}.png").exists()


def test_all_buyer_ids_have_unique_art_slots_and_missing_art_falls_back(monkeypatch):
    import sys
    from types import ModuleType
    monkeypatch.setitem(sys.modules, "streamlit", ModuleType("streamlit"))
    from ui import icons
    from pathlib import Path
    folder = Path(__file__).resolve().parents[1] / "assets" / "icons"
    names = [icons.buyer(item["id"]) for item in OPPORTUNITIES]
    assert len(names) == len(set(names)) == 18
    assert icons.uri("buyer_tokyo_life").startswith("data:image/png;base64,")
    assert (folder / "buyers.png").exists()
