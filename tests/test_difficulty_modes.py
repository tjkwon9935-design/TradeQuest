import sqlite3

from core import difficulty, game_engine, growth
from database import repository as repo


def _temp_db(monkeypatch, tmp_path):
    monkeypatch.setattr(repo, "DATA_DIR", tmp_path)
    monkeypatch.setattr(repo, "DB_PATH", tmp_path / "tradequest_test.db")


def test_easy_and_hard_profiles_restore_all_major_rules():
    try:
        difficulty.apply_mode("easy")
        assert growth.RANK_RULES == {
            2: (6, 58, 2_000_000),
            3: (18, 78, 18_000_000),
            4: (36, 90, 40_000_000),
        }
        assert game_engine.BASE_QUOTE_ACCEPTANCE == 72.0
        assert game_engine.QUOTE_MIN_PRICE_RATIO == 0.80
        assert game_engine.PROCUREMENT_COST_MULTIPLIER == 1.03
        assert game_engine.GRADE_THRESHOLDS == {"S": 85, "A": 75, "B": 60}

        difficulty.apply_mode("hard")
        assert growth.RANK_RULES == {
            2: (12, 52, 1_500_000),
            3: (54, 65, 16_000_000),
            4: (150, 88, 95_000_000),
        }
        assert game_engine.BASE_QUOTE_ACCEPTANCE == 60.0
        assert game_engine.QUOTE_MIN_PRICE_RATIO == 0.90
        assert game_engine.PROCUREMENT_COST_MULTIPLIER == 1.10
        assert game_engine.GRADE_THRESHOLDS == {"S": 92, "A": 84, "B": 72}
    finally:
        difficulty.apply_mode("hard")


def test_new_save_waits_for_one_time_mode_selection(monkeypatch, tmp_path):
    _temp_db(monkeypatch, tmp_path)
    repo.init_db()
    assert repo.get_company()["difficulty_mode"] == "pending"
    assert repo.set_difficulty_mode("easy") is True
    assert repo.set_difficulty_mode("hard") is False
    assert repo.get_company()["difficulty_mode"] == "easy"


def test_existing_save_without_mode_migrates_to_hard(monkeypatch, tmp_path):
    _temp_db(monkeypatch, tmp_path)
    tmp_path.mkdir(exist_ok=True)
    db = sqlite3.connect(repo.DB_PATH)
    db.execute(
        """CREATE TABLE company (
           id INTEGER PRIMARY KEY CHECK (id = 1), company_name TEXT NOT NULL,
           cash INTEGER NOT NULL, reputation INTEGER NOT NULL,
           current_month INTEGER NOT NULL DEFAULT 1, completed_deals INTEGER NOT NULL DEFAULT 0,
           sales_level INTEGER NOT NULL DEFAULT 0, logistics_level INTEGER NOT NULL DEFAULT 0,
           company_policy TEXT NOT NULL DEFAULT 'balanced', policy_changed_month INTEGER NOT NULL DEFAULT 0
        )"""
    )
    db.execute("INSERT INTO company(id, company_name, cash, reputation) VALUES (1, 'Existing Save', 123456, 67)")
    db.commit()
    db.close()

    repo.init_db()
    company = repo.get_company()
    assert company["difficulty_mode"] == "hard"
    assert company["cash"] == 123456
    assert company["reputation"] == 67


def test_express_shipping_icon_is_square_transparent_png():
    from pathlib import Path
    from PIL import Image

    path = Path(__file__).resolve().parents[1] / "assets" / "icons" / "ship_express.png"
    icon = Image.open(path).convert("RGBA")
    assert icon.size == (96, 96)
    assert icon.getchannel("A").getextrema()[0] == 0
    assert icon.getchannel("A").getbbox() is not None
