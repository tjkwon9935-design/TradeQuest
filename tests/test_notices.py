from core.growth import achievements
from database import repository as repo


def test_thresholds():
    assert achievements(1, 59, 19_999_999, [("a", "A", 54)]) == []
    keys = [k for _, k, _ in achievements(2, 60, 20_000_000, [("a", "A", 65)])]
    assert keys == ["rank:2", "rep:60", "cash:20000000", "tier:a:55", "tier:a:65"]


def test_shown_until_confirmed(monkeypatch, tmp_path):
    monkeypatch.setattr(repo, "DATA_DIR", tmp_path)
    monkeypatch.setattr(repo, "DB_PATH", tmp_path / "n.db")
    repo.init_db()
    with repo._connect() as conn:
        conn.execute("UPDATE company SET reputation = 60")
    keys, messages = repo.get_new_achievements()
    assert keys == ["rep:60"] and len(messages) == 1
    assert repo.get_new_achievements()[0] == keys
    repo.mark_achievements_seen(keys)
    assert repo.get_new_achievements() == ([], [])
