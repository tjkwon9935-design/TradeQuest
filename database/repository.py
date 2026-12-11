"""SQLite persistence for company progress and trade contracts."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from core import growth, game_engine
from core.game_data import COMPANY_POLICIES, OPPORTUNITIES

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "tradequest_v6.db"


def _connect() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db() -> None:
    _backup_before_migration()
    with _connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS company (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                company_name TEXT NOT NULL,
                cash INTEGER NOT NULL,
                reputation INTEGER NOT NULL,
                current_month INTEGER NOT NULL DEFAULT 1,
                completed_deals INTEGER NOT NULL DEFAULT 0,
                sales_level INTEGER NOT NULL DEFAULT 0,
                logistics_level INTEGER NOT NULL DEFAULT 0,
                company_policy TEXT NOT NULL DEFAULT 'balanced',
                policy_changed_month INTEGER NOT NULL DEFAULT 0,
                difficulty_mode TEXT NOT NULL DEFAULT 'pending'
            );

            CREATE TABLE IF NOT EXISTS contracts (
                contract_id TEXT PRIMARY KEY,
                opportunity_id TEXT NOT NULL,
                buyer_name TEXT NOT NULL,
                product_name TEXT NOT NULL,
                market_name TEXT NOT NULL,
                status TEXT NOT NULL,
                state_json TEXT NOT NULL,
                profit INTEGER NOT NULL DEFAULT 0,
                score INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                completed_at TEXT
            );

            CREATE TABLE IF NOT EXISTS seen_achievements (key TEXT PRIMARY KEY);

            CREATE TABLE IF NOT EXISTS ledger (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                contract_id TEXT NOT NULL,
                entry_type TEXT NOT NULL,
                amount INTEGER NOT NULL,
                description TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(contract_id) REFERENCES contracts(contract_id)
            );
            """
        )
        row = conn.execute("SELECT id FROM company WHERE id = 1").fetchone()
        if row is None:
            conn.execute(
                """INSERT INTO company
                   (id, company_name, cash, reputation, current_month, completed_deals)
                   VALUES (1, ?, ?, ?, 1, 0)""",
                ("TradeQuest Trading", 15_000_000, 50),
            )
    _migrate()


def _columns(conn, table):
    return {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}


def _backup_before_migration() -> None:
    """새 컬럼·테이블을 추가하기 전에 기존 DB를 한 번 백업한다."""
    if not DB_PATH.exists():
        return
    conn = _connect()
    try:
        columns = _columns(conn, "company")
        tables = {row[0] for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()}
        needs_backup = (
            (columns and "rank_level" not in columns)
            or "buyer_relationships" not in tables
            or "notifications" not in tables
            or "product_mastery" not in tables
            or "company_policy" not in columns
            or "difficulty_mode" not in columns
            or ("buyer_relationships" in tables and not {"cycle_reorders_completed", "recontract_count", "next_recontract_month"}.issubset(_columns(conn, "buyer_relationships")))
        )
        if needs_backup:
            folder = DB_PATH.parent / "backups"
            folder.mkdir(exist_ok=True)
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            copy = sqlite3.connect(folder / f"save_pre_migration_{stamp}.db")
            conn.backup(copy)
            copy.close()
    finally:
        conn.close()


def _buyer_id(offer) -> str:
    """모든 거래 변형(최초·재주문·관계 회복)에서 원본 바이어 ID를 반환한다."""
    buyer_id = offer.get("buyer_id") or offer.get("source_offer_id") or offer.get("id")
    if not buyer_id:
        raise ValueError("거래 제안에 buyer_id, source_offer_id 또는 id가 없습니다.")
    return str(buyer_id)


def _add_deal(conn, offer, result) -> tuple[int, int, int]:
    """정산 1건을 관계도·재주문 사이클·재계약 진행도에 반영한다."""
    key = _buyer_id(offer)
    row = conn.execute("SELECT * FROM buyer_relationships WHERE buyer_id = ?", (key,)).fetchone()
    if row is None:
        return 50, 50, 0

    before = int(row["relationship_score"])
    after = growth.relationship_after(before, result["grade"], result["days_late"] > 0)
    after = min(100, after + int(result.get("relationship_bonus", 0)))
    if offer.get("is_recovery"):
        after = min(100, after + growth.RECOVERY_RELATIONSHIP_BONUS)

    count = int(row["settled_deals"]) + 1
    lifetime_repeats = int(row["repeat_deals_completed"])
    cycle_repeats = int(row["cycle_reorders_completed"])
    recontract_count = int(row["recontract_count"])
    next_recontract_month = row["next_recontract_month"]
    company_month = conn.execute("SELECT current_month FROM company WHERE id = 1").fetchone()[0]

    if offer.get("is_recontract"):
        # 재계약 자체는 새 사이클의 기준 거래이며, 재주문 횟수에는 포함하지 않는다.
        recontract_count = max(recontract_count, int(offer.get("recontract_number", recontract_count + 1)))
        cycle_repeats = 0
        next_recontract_month = None
    elif int(offer.get("repeat_number", 0) or 0) > 0 and not offer.get("is_recovery"):
        lifetime_repeats += 1
        cycle_repeats = min(growth.REORDERS_PER_CYCLE, cycle_repeats + 1)
        if cycle_repeats >= growth.REORDERS_PER_CYCLE:
            # 회사 월차는 정산 시 이미 1 증가한 상태. 다음 2개월이 지난 뒤 재계약 가능.
            next_recontract_month = int(company_month) + growth.RECONTRACT_COOLDOWN_MONTHS

    conn.execute(
        """UPDATE buyer_relationships SET relationship_score = ?, settled_deals = ?,
           repeat_deals_completed = ?, cycle_reorders_completed = ?, recontract_count = ?,
           next_recontract_month = ?, updated_at = ? WHERE buyer_id = ?""",
        (after, count, lifetime_repeats, cycle_repeats, recontract_count,
         next_recontract_month, _now(), key),
    )
    return before, after, count


def _update_rank(conn) -> tuple[int, int]:
    company = conn.execute("SELECT rank_level, reputation FROM company WHERE id = 1").fetchone()
    count, trade_profit = conn.execute(
        "SELECT COUNT(*), COALESCE(SUM(profit), 0) FROM contracts WHERE status = 'settled'"
    ).fetchone()
    fixed_costs = conn.execute(
        "SELECT COALESCE(SUM(-amount), 0) FROM ledger WHERE entry_type = 'monthly_expense'"
    ).fetchone()[0]
    cumulative_profit = int(trade_profit) - int(fixed_costs)
    level = growth.next_rank_level(company["rank_level"], count, company["reputation"], cumulative_profit)
    conn.execute("UPDATE company SET rank_level = ? WHERE id = 1", (level,))
    return company["rank_level"], level


def _migrate() -> None:
    """기존 데이터를 보존하면서 회사 성장·관계도·알림 테이블을 점진 적용한다."""
    with _connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        conn.execute("CREATE TABLE IF NOT EXISTS schema_migrations (version INTEGER PRIMARY KEY)")
        company_columns = _columns(conn, "company")
        if "rank_level" not in company_columns:
            conn.execute("ALTER TABLE company ADD COLUMN rank_level INTEGER NOT NULL DEFAULT 1")
        if "company_policy" not in company_columns:
            conn.execute("ALTER TABLE company ADD COLUMN company_policy TEXT NOT NULL DEFAULT 'balanced'")
        if "policy_changed_month" not in company_columns:
            conn.execute("ALTER TABLE company ADD COLUMN policy_changed_month INTEGER NOT NULL DEFAULT 0")
        # Existing saves are assigned the current Hard Mode profile; genuinely new saves
        # are created as pending and must choose a mode once before gameplay starts.
        if "difficulty_mode" not in company_columns:
            conn.execute("ALTER TABLE company ADD COLUMN difficulty_mode TEXT NOT NULL DEFAULT 'hard'")
        conn.execute(
            """CREATE TABLE IF NOT EXISTS buyer_relationships (
               buyer_id TEXT PRIMARY KEY, buyer_name TEXT NOT NULL, market_name TEXT NOT NULL,
               relationship_score INTEGER NOT NULL, settled_deals INTEGER NOT NULL DEFAULT 0,
               repeat_deals_completed INTEGER NOT NULL DEFAULT 0,
               created_at TEXT NOT NULL, updated_at TEXT NOT NULL)"""
        )
        relationship_columns = _columns(conn, "buyer_relationships")
        if "cycle_reorders_completed" not in relationship_columns:
            conn.execute("ALTER TABLE buyer_relationships ADD COLUMN cycle_reorders_completed INTEGER NOT NULL DEFAULT 0")
        if "recontract_count" not in relationship_columns:
            conn.execute("ALTER TABLE buyer_relationships ADD COLUMN recontract_count INTEGER NOT NULL DEFAULT 0")
        if "next_recontract_month" not in relationship_columns:
            conn.execute("ALTER TABLE buyer_relationships ADD COLUMN next_recontract_month INTEGER")

        conn.execute(
            """CREATE TABLE IF NOT EXISTS notifications (
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               event_key TEXT NOT NULL UNIQUE,
               category TEXT NOT NULL,
               title TEXT NOT NULL,
               message TEXT NOT NULL,
               target_page TEXT NOT NULL DEFAULT '알림',
               is_read INTEGER NOT NULL DEFAULT 0,
               created_at TEXT NOT NULL,
               read_at TEXT
            )"""
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_notifications_created ON notifications(created_at DESC)")
        conn.execute(
            """CREATE TABLE IF NOT EXISTS product_mastery (
               product_group TEXT PRIMARY KEY, experience INTEGER NOT NULL DEFAULT 0,
               level INTEGER NOT NULL DEFAULT 1, updated_at TEXT NOT NULL)"""
        )
        for group in game_engine.MASTERY_GROUPS:
            conn.execute(
                "INSERT OR IGNORE INTO product_mastery(product_group, experience, level, updated_at) VALUES (?, 0, 1, ?)",
                (group, _now()),
            )

        for offer in OPPORTUNITIES:
            conn.execute(
                """INSERT OR IGNORE INTO buyer_relationships
                   (buyer_id, buyer_name, market_name, relationship_score, settled_deals,
                    repeat_deals_completed, created_at, updated_at)
                   VALUES (?, ?, ?, ?, 0, 0, ?, ?)""",
                (offer["id"], offer["buyer"], offer["market"], growth.INITIAL_RELATIONSHIP, _now(), _now()),
            )

        # v1: 기존 정산 내역을 관계도와 회사 등급에 한 번만 반영한다.
        if not conn.execute("SELECT 1 FROM schema_migrations WHERE version = 1").fetchone():
            for row in conn.execute(
                "SELECT state_json FROM contracts WHERE status = 'settled' ORDER BY completed_at"
            ).fetchall():
                state = json.loads(row["state_json"])
                if state.get("offer") and state.get("result"):
                    _add_deal(conn, state["offer"], state["result"])
            _update_rank(conn)
            conn.execute("INSERT INTO schema_migrations VALUES (1)")

        # v2: 알림 센터. 첫 실행 안내는 한 번만 생성한다.
        if not conn.execute("SELECT 1 FROM schema_migrations WHERE version = 2").fetchone():
            _insert_notification(
                conn,
                "system:welcome:v1",
                "system",
                "TradeQuest에 오신 것을 환영합니다!",
                f"일본 시장에서 {len(OPPORTUNITIES)}개의 거래 기회를 확인할 수 있습니다. 거래를 완료하면 회사 평판과 거래처 관계도가 변하고, 좋은 실적은 재주문으로 이어집니다.",
                "시장 탐색",
            )
            conn.execute("INSERT INTO schema_migrations VALUES (2)")

        # v3: 회사 운영 방침·상품 숙련도. 과거 정산 기록은 한 번만 경험치로 환산한다.
        if not conn.execute("SELECT 1 FROM schema_migrations WHERE version = 3").fetchone():
            templates = {item["id"]: item for item in OPPORTUNITIES}
            old_rows = conn.execute(
                "SELECT state_json FROM contracts WHERE status = 'settled' ORDER BY completed_at"
            ).fetchall()
            for old_row in old_rows:
                old_state = json.loads(old_row["state_json"])
                old_offer = old_state.get("offer") or {}
                old_result = old_state.get("result") or {}
                template_id = old_offer.get("source_offer_id", old_offer.get("id"))
                group = templates.get(template_id, {}).get("product_group")
                if group:
                    _add_mastery_experience(conn, group, game_engine.mastery_experience_gain(old_result.get("grade", "C")))
            conn.execute("INSERT INTO schema_migrations VALUES (3)")

        # v4: 반복 거래 3회 완료 후 2개월 휴지기를 거쳐 무제한 재계약을 지원한다.
        # 기존 저장 데이터에서 이미 3회 재주문을 마친 거래처는 업데이트 직후 재계약 가능 상태로 이관한다.
        if not conn.execute("SELECT 1 FROM schema_migrations WHERE version = 4").fetchone():
            current_month_row = conn.execute("SELECT current_month FROM company WHERE id = 1").fetchone()
            current_month = int(current_month_row[0]) if current_month_row else 1
            conn.execute(
                """UPDATE buyer_relationships
                   SET cycle_reorders_completed = MIN(repeat_deals_completed, ?),
                       next_recontract_month = CASE WHEN repeat_deals_completed >= ? THEN ? ELSE NULL END""",
                (growth.REORDERS_PER_CYCLE, growth.REORDERS_PER_CYCLE, current_month),
            )
            conn.execute("INSERT INTO schema_migrations VALUES (4)")


def get_relationships() -> list[dict[str, Any]]:
    init_db()
    company = get_company()
    with _connect() as conn:
        rows = {r["buyer_id"]: dict(r) for r in conn.execute("SELECT * FROM buyer_relationships")}
    output = []
    for offer in OPPORTUNITIES:
        row = rows[offer["id"]]
        row["required_rank"] = int(offer.get("required_rank", 1))
        row["unlocked"] = row["required_rank"] <= int(company["rank_level"])
        # UI에서 불리언 값이 그대로 노출되지 않도록 별도의 표시용 문자열을 제공한다.
        row["unlock_status_label"] = "해금" if row["unlocked"] else f"회사 Lv.{row['required_rank']}에서 해금"
        row["relationship_status_label"] = growth.relationship_label(int(row["relationship_score"]))
        row["cycle_reorders_completed"] = int(row.get("cycle_reorders_completed", 0) or 0)
        row["recontract_count"] = int(row.get("recontract_count", 0) or 0)
        next_month = row.get("next_recontract_month")
        current_month = int(company["current_month"])
        row["recontract_wait_months"] = max(0, int(next_month) - current_month) if next_month is not None else 0
        row["recontract_available"] = (
            row["unlocked"] and row["cycle_reorders_completed"] >= growth.REORDERS_PER_CYCLE
            and row["recontract_wait_months"] == 0
            and int(row["relationship_score"]) >= growth.RECONTRACT_MIN_SCORE
        )
        row["product"] = offer["product"]
        row["product_group"] = offer.get("product_group", "food")
        output.append(row)
    return output


def get_relationship(offer) -> dict[str, Any]:
    buyer_id = _buyer_id(offer)
    return next(r for r in get_relationships() if r["buyer_id"] == buyer_id)


def get_offers() -> list[dict[str, Any]]:
    """해금된 신규·재주문·관계회복·재계약 제안을 현재 월차 기준으로 반환한다."""
    company = get_company()
    current_month = int(company["current_month"])
    relationships = {r["buyer_id"]: r for r in get_relationships()}
    trend = game_engine.monthly_market_trend(current_month)
    offers = []
    for template in OPPORTUNITIES:
        buyer = relationships[template["id"]]
        if int(template.get("required_rank", 1)) > int(company["rank_level"]):
            continue
        score = int(buyer["relationship_score"])
        settled = int(buyer["settled_deals"])
        cycle_repeats = int(buyer.get("cycle_reorders_completed", 0))
        recontract_count = int(buyer.get("recontract_count", 0))

        if settled == 0:
            if score < growth.REORDER_MIN_SCORE[1]:
                offer = growth.build_recovery_offer(template, score, settled, next_repeat_number=1)
            else:
                offer = {**template, "source_offer_id": template["id"], "repeat_number": 0,
                         "buyer_id": template["id"], "is_recovery": False, "is_recontract": False,
                         "offer_type": "new"}
        elif cycle_repeats >= growth.REORDERS_PER_CYCLE:
            next_month = buyer.get("next_recontract_month")
            if next_month is not None and current_month < int(next_month):
                offer = None
            elif score < growth.RECONTRACT_MIN_SCORE:
                # 재계약 가능 시점에 관계도가 부족하면 작은 회복 거래를 제공한다.
                offer = growth.build_recovery_offer(
                    template, score, settled, next_repeat_number=0
                )
            else:
                offer = growth.build_recontract_offer(template, recontract_count + 1, score)
        else:
            next_repeat = cycle_repeats + 1
            required_score = growth.REORDER_MIN_SCORE.get(next_repeat)
            if required_score is None:
                offer = None
            elif score < required_score:
                offer = growth.build_recovery_offer(
                    template, score, settled, next_repeat_number=next_repeat
                )
            else:
                offer = growth.build_reorder(template, next_repeat, score, recontract_count=recontract_count)

        if offer:
            item = dict(offer)
            item["buyer_id"] = _buyer_id(item)
            item["market_trend"] = trend
            item["market_modifier"] = game_engine.market_trend_modifier(trend, item.get("product_group", "food"))
            offers.append(item)
    return offers


def get_locked_offers() -> list[dict[str, Any]]:
    company = get_company()
    return [dict(item) for item in OPPORTUNITIES if int(item.get("required_rank", 1)) > int(company["rank_level"])]


def get_last_event_id() -> str | None:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT state_json FROM contracts WHERE status = 'settled' ORDER BY completed_at DESC LIMIT 1"
        ).fetchone()
    if not rows:
        return None
    try:
        return (json.loads(rows["state_json"]).get("offer") or {}).get("event_id")
    except (TypeError, ValueError):
        return None


def get_product_mastery() -> list[dict[str, Any]]:
    init_db()
    labels = {"food": "식품", "beauty": "뷰티", "components": "전자부품", "lifestyle": "생활·문구"}
    with _connect() as conn:
        rows = conn.execute("SELECT * FROM product_mastery ORDER BY product_group").fetchall()
    return [{**dict(row), "label": labels.get(row["product_group"], row["product_group"])} for row in rows]


def get_product_mastery_level(product_group: str) -> int:
    with _connect() as conn:
        row = conn.execute("SELECT level FROM product_mastery WHERE product_group = ?", (product_group,)).fetchone()
    return int(row["level"]) if row else 1


def _add_mastery_experience(conn, product_group: str, amount: int) -> tuple[int, int, int]:
    row = conn.execute("SELECT experience, level FROM product_mastery WHERE product_group = ?", (product_group,)).fetchone()
    if row is None:
        conn.execute("INSERT INTO product_mastery(product_group, experience, level, updated_at) VALUES (?, 0, 1, ?)",
                     (product_group, _now()))
        current_exp, current_level = 0, 1
    else:
        current_exp, current_level = int(row["experience"]), int(row["level"])
    new_exp = current_exp + max(0, int(amount))
    new_level = game_engine.mastery_level_from_experience(new_exp)
    conn.execute("UPDATE product_mastery SET experience = ?, level = ?, updated_at = ? WHERE product_group = ?",
                 (new_exp, new_level, _now(), product_group))
    return current_exp, new_exp, new_level


def set_company_policy(policy_code: str) -> tuple[bool, str]:
    if policy_code not in COMPANY_POLICIES:
        return False, "선택할 수 없는 경영 방침입니다."
    with _connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT current_month, company_policy, policy_changed_month FROM company WHERE id = 1").fetchone()
        if int(row["policy_changed_month"]) == int(row["current_month"]):
            return False, "이번 달 경영 방침은 이미 변경했습니다. 다음 달에 다시 선택할 수 있습니다."
        conn.execute("UPDATE company SET company_policy = ?, policy_changed_month = ? WHERE id = 1",
                     (policy_code, int(row["current_month"])))
        _insert_notification(conn, f"policy:{row['current_month']}:{policy_code}", "company", "이번 달 경영 방침 변경",
                             f"{COMPANY_POLICIES[policy_code]['name']} 방침이 이번 달 거래에 적용됩니다.", "회사 현황")
    return True, f"이번 달 경영 방침을 '{COMPANY_POLICIES[policy_code]['name']}'으로 변경했습니다."

def get_growth_summary() -> dict[str, Any]:
    company = get_company()
    with _connect() as conn:
        count, trade_profit = conn.execute(
            "SELECT COUNT(*), COALESCE(SUM(profit), 0) FROM contracts WHERE status = 'settled'"
        ).fetchone()
        fixed_costs = conn.execute(
            "SELECT COALESCE(SUM(-amount), 0) FROM ledger WHERE entry_type = 'monthly_expense'"
        ).fetchone()[0]
    profit = int(trade_profit) - int(fixed_costs)
    return {"rank_level": company["rank_level"], "reputation": company["reputation"],
            "settled": count, "profit": profit, "current_month": company["current_month"],
            "company_policy": company.get("company_policy", "balanced")}


def get_company() -> dict[str, Any]:
    init_db()
    with _connect() as conn:
        row = conn.execute("SELECT * FROM company WHERE id = 1").fetchone()
        return dict(row)


def set_difficulty_mode(mode: str) -> bool:
    """Set the difficulty exactly once for a newly created save."""
    if mode not in {"easy", "hard"}:
        raise ValueError("난이도는 easy 또는 hard여야 합니다.")
    init_db()
    with _connect() as conn:
        cursor = conn.execute(
            "UPDATE company SET difficulty_mode = ? WHERE id = 1 AND difficulty_mode = 'pending'",
            (mode,),
        )
        return cursor.rowcount == 1


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _insert_notification(
    conn: sqlite3.Connection,
    event_key: str,
    category: str,
    title: str,
    message: str,
    target_page: str = "알림",
) -> None:
    """중복 이벤트가 발생해도 알림은 한 번만 저장한다."""
    conn.execute(
        """INSERT OR IGNORE INTO notifications
           (event_key, category, title, message, target_page, is_read, created_at)
           VALUES (?, ?, ?, ?, ?, 0, ?)""",
        (event_key, category, title, message, target_page, _now()),
    )


def add_notification(event_key: str, category: str, title: str, message: str,
                     target_page: str = "알림") -> None:
    """화면 또는 게임 로직에서 호출하는 멱등 알림 생성 함수."""
    with _connect() as conn:
        _insert_notification(conn, event_key, category, title, message, target_page)


def get_notifications(limit: int = 100) -> list[dict[str, Any]]:
    init_db()
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM notifications ORDER BY created_at DESC, id DESC LIMIT ?",
            (max(1, min(int(limit), 300)),),
        ).fetchall()
    return [dict(row) for row in rows]


def get_unread_notification_count() -> int:
    init_db()
    with _connect() as conn:
        row = conn.execute("SELECT COUNT(*) FROM notifications WHERE is_read = 0").fetchone()
        return int(row[0])


def mark_notification_read(notification_id: int) -> None:
    with _connect() as conn:
        conn.execute(
            "UPDATE notifications SET is_read = 1, read_at = COALESCE(read_at, ?) WHERE id = ?",
            (_now(), int(notification_id)),
        )


def mark_all_notifications_read() -> None:
    with _connect() as conn:
        conn.execute(
            "UPDATE notifications SET is_read = 1, read_at = COALESCE(read_at, ?) WHERE is_read = 0",
            (_now(),),
        )


def _insert_contract(conn: sqlite3.Connection, state: dict[str, Any], status: str) -> None:
    offer = state["offer"]
    conn.execute(
        """INSERT INTO contracts
           (contract_id, opportunity_id, buyer_name, product_name, market_name,
            status, state_json, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            state["contract_id"], offer["id"], offer["buyer"], offer["product"],
            offer["market"], status, json.dumps(state, ensure_ascii=False), _now(),
        ),
    )


def create_active_contract(state: dict[str, Any]) -> bool:
    """진행 중 거래가 있거나 이미 정산한 동일 제안이면 만들지 않는다."""
    with _connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        offer = state["offer"]
        taken = conn.execute(
            """SELECT 1 FROM contracts WHERE status = 'active'
               OR (status = 'settled' AND opportunity_id = ?)""",
            (offer["id"],),
        ).fetchone()
        if taken:
            return False
        _insert_contract(conn, state, "active")
        _insert_notification(
            conn,
            f"contract-accepted:{state['contract_id']}",
            "trade",
            "거래 제안이 수락되었습니다",
            f"{offer['buyer']}가 {offer['product']} 거래 제안을 수락했습니다. 공급업체와 운송 방법을 선택해 거래를 진행하세요.",
            "진행 중 거래",
        )
    return True


def record_lost_quote(state: dict[str, Any]) -> dict[str, int]:
    """가격 제안 거절을 기록하고 회사 평판과 해당 바이어 관계도를 소폭 낮춘다.

    동일 contract_id가 이미 기록되어 있다면 감점을 다시 적용하지 않는다.
    반환값은 화면에 표시할 이전/이후 신뢰도다.
    """
    lost_state = dict(state)
    lost_state["status"] = "lost"
    lost_state["step"] = "closed"
    offer = lost_state["offer"]
    buyer_key = _buyer_id(offer)

    with _connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        existing = conn.execute(
            "SELECT state_json FROM contracts WHERE contract_id = ?", (state["contract_id"],)
        ).fetchone()
        if existing:
            stored = json.loads(existing["state_json"])
            return stored.get("failure_effects", {
                "company_reputation_before": 0, "company_reputation_after": 0,
                "buyer_relationship_before": 0, "buyer_relationship_after": 0,
            })

        company = conn.execute("SELECT reputation FROM company WHERE id = 1").fetchone()
        if company is None:
            raise RuntimeError("회사 데이터가 없습니다.")
        reputation_before = int(company["reputation"])
        reputation_after = max(0, reputation_before - growth.LOST_QUOTE_REPUTATION_PENALTY)
        conn.execute("UPDATE company SET reputation = ? WHERE id = 1", (reputation_after,))

        buyer = conn.execute(
            "SELECT relationship_score FROM buyer_relationships WHERE buyer_id = ?", (buyer_key,)
        ).fetchone()
        relationship_before = int(buyer["relationship_score"]) if buyer else growth.INITIAL_RELATIONSHIP
        relationship_after = max(0, relationship_before - growth.LOST_QUOTE_RELATIONSHIP_PENALTY)
        if buyer:
            conn.execute(
                "UPDATE buyer_relationships SET relationship_score = ?, updated_at = ? WHERE buyer_id = ?",
                (relationship_after, _now(), buyer_key),
            )

        effects = {
            "company_reputation_before": reputation_before,
            "company_reputation_after": reputation_after,
            "company_reputation_delta": reputation_after - reputation_before,
            "buyer_relationship_before": relationship_before,
            "buyer_relationship_after": relationship_after,
            "buyer_relationship_delta": relationship_after - relationship_before,
        }
        lost_state["failure_effects"] = effects
        _insert_contract(conn, lost_state, "lost")
        _insert_notification(
            conn,
            f"quote-rejected:{state['contract_id']}",
            "trade",
            "거래 제안이 거절되었습니다",
            f"{offer['buyer']}가 {offer['product']}의 가격 제안을 수락하지 않았습니다. 회사 평판 {reputation_before}→{reputation_after}, 거래처 관계도 {relationship_before}→{relationship_after}점으로 조정되었습니다. 다음 제안에서는 가격과 조건을 다시 검토해 보세요.",
            "거래처 보기",
        )
    return effects


def load_active_contract() -> dict[str, Any] | None:
    init_db()
    with _connect() as conn:
        row = conn.execute(
            "SELECT state_json FROM contracts WHERE status = 'active' ORDER BY created_at DESC LIMIT 1"
        ).fetchone()
        return json.loads(row["state_json"]) if row else None


def save_active_contract(state: dict[str, Any]) -> None:
    with _connect() as conn:
        conn.execute(
            "UPDATE contracts SET state_json = ? WHERE contract_id = ? AND status = 'active'",
            (json.dumps(state, ensure_ascii=False), state["contract_id"]),
        )


def settle_contract(state: dict[str, Any], result: dict[str, Any]) -> dict[str, Any] | None:
    """Atomically settle one trade, charge one month's overhead and apply progression."""
    completed_state = dict(state)
    completed_state["status"] = "settled"
    completed_state["step"] = "result"
    result = dict(result)
    now = _now()

    with _connect() as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT * FROM company WHERE id = 1").fetchone()
        if row is None:
            raise RuntimeError("회사 데이터가 없습니다. 데이터베이스를 초기화해 주세요.")
        active = conn.execute(
            "SELECT 1 FROM contracts WHERE contract_id = ? AND status = 'active'",
            (state["contract_id"],),
        ).fetchone()
        if active is None:
            return None

        month_paid = int(row["current_month"])
        fixed_costs = game_engine.monthly_fixed_costs(dict(row))
        objective_result = game_engine.evaluate_bonus_objective(state.get("bonus_objective"), result)
        bonus_cash = int(objective_result["reward_cash"])
        bonus_reputation = int(objective_result["reward_reputation"])
        overhead = int(fixed_costs["total"])
        cash_before = int(row["cash"])
        cash_delta = int(result["profit"]) + bonus_cash - overhead
        new_cash = cash_before + cash_delta
        reputation_delta_before_balance = int(result.get("reputation_delta", 0)) + bonus_reputation
        reputation_delta = growth.scale_reputation_delta(reputation_delta_before_balance)
        new_reputation = max(0, min(100, int(row["reputation"]) + reputation_delta))

        result.update({
            "settlement_month": month_paid,
            "monthly_expense_breakdown": fixed_costs,
            "monthly_expenses": overhead,
            "bonus_objective_completed": bool(objective_result["completed"]),
            "bonus_reward_cash": bonus_cash,
            "bonus_reward_reputation": bonus_reputation,
            "cash_before_settlement": cash_before,
            "cash_after_settlement": new_cash,
            "cash_delta_after_overhead": cash_delta,
            "reputation_delta_before_balance": reputation_delta_before_balance,
            "reputation_delta": reputation_delta,
            "reputation_delta_total": reputation_delta,
        })
        completed_state["result"] = result

        conn.execute(
            """UPDATE company SET cash = ?, reputation = ?, current_month = current_month + 1,
               completed_deals = completed_deals + 1 WHERE id = 1""",
            (new_cash, new_reputation),
        )
        conn.execute(
            """UPDATE contracts SET status = 'settled', state_json = ?, profit = ?, score = ?, completed_at = ?
               WHERE contract_id = ? AND status = 'active'""",
            (json.dumps(completed_state, ensure_ascii=False), int(result["profit"]),
             int(result["total_score"]), now, state["contract_id"]),
        )
        offer = state["offer"]
        conn.execute(
            "INSERT INTO ledger (contract_id, entry_type, amount, description, created_at) VALUES (?, 'trade_profit', ?, ?, ?)",
            (state["contract_id"], int(result["profit"]), f"{offer['product']} 거래 정산", now),
        )
        if bonus_cash:
            conn.execute(
                "INSERT INTO ledger (contract_id, entry_type, amount, description, created_at) VALUES (?, 'objective_reward', ?, ?, ?)",
                (state["contract_id"], bonus_cash, f"보너스 목표 달성: {state.get('bonus_objective', {}).get('title', '추가 보상')}", now),
            )
        if overhead:
            conn.execute(
                "INSERT INTO ledger (contract_id, entry_type, amount, description, created_at) VALUES (?, 'monthly_expense', ?, ?, ?)",
                (state["contract_id"], -overhead, f"{month_paid}개월 차 월 고정비 정산", now),
            )

        before, after, count = _add_deal(conn, offer, result)
        buyer_row = conn.execute(
            "SELECT repeat_deals_completed, cycle_reorders_completed, recontract_count, next_recontract_month FROM buyer_relationships WHERE buyer_id = ?",
            (_buyer_id(offer),),
        ).fetchone()
        cycle_repeats = int(buyer_row["cycle_reorders_completed"]) if buyer_row else 0
        next_repeat = cycle_repeats + 1
        repeat_requirement = growth.REORDER_MIN_SCORE.get(next_repeat, 101)
        unlocked = next_repeat if cycle_repeats < growth.REORDERS_PER_CYCLE and after >= repeat_requirement else 0
        recontract_started = (
            cycle_repeats >= growth.REORDERS_PER_CYCLE
            and buyer_row["next_recontract_month"] is not None
        )
        mastery_group = offer.get("product_group", "food")
        mastery_gain = game_engine.mastery_experience_gain(result.get("grade", "C"))
        mastery_before, mastery_after, mastery_level = _add_mastery_experience(conn, mastery_group, mastery_gain)
        rank_before, rank_after = _update_rank(conn)
        change = {
            "score_before": before, "score_after": after, "reorder_unlocked": unlocked,
            "recontract_started": bool(recontract_started),
            "recontract_available_month": int(buyer_row["next_recontract_month"]) if recontract_started else None,
            "recontract_count": int(buyer_row["recontract_count"]) if buyer_row else 0,
            "cycle_reorders_completed": cycle_repeats,
            "rank_before": rank_before, "rank_after": rank_after,
            "cash_before": cash_before, "cash_after": new_cash,
            "cash_before_settlement": cash_before, "cash_after_settlement": new_cash,
            "monthly_expenses": overhead, "monthly_expense_breakdown": fixed_costs,
            "cash_delta_after_overhead": cash_delta,
            "bonus_objective_completed": bool(objective_result["completed"]),
            "bonus_reward_cash": bonus_cash,
            "bonus_reward_reputation": bonus_reputation,
            "reputation_delta_before_balance": reputation_delta_before_balance,
            "reputation_delta": reputation_delta, "reputation_delta_total": reputation_delta,
            "mastery_group": mastery_group, "mastery_exp_before": mastery_before,
            "mastery_exp_after": mastery_after, "mastery_level": mastery_level,
        }
        completed_state["growth"] = change

        _insert_notification(
            conn, f"trade-settled:{state['contract_id']}", "trade", "거래 정산이 완료되었습니다",
            f"{offer['buyer']}와 {offer['product']} 거래가 정산되었습니다. 거래 순이익 {int(result['profit']):,}원, 월 고정비 {overhead:,}원, 최종 등급 {result['grade']}입니다.",
            "거래 결과",
        )
        _insert_notification(
            conn, f"monthly-cost:{state['contract_id']}", "company", "월 고정비가 정산되었습니다",
            f"{month_paid}개월 차 사무실 운영비와 직원 급여 {overhead:,}원이 차감되었습니다.", "회사 현황",
        )
        if objective_result["completed"]:
            _insert_notification(
                conn, f"bonus-objective:{state['contract_id']}", "achievement", "거래 보너스 목표 달성!",
                f"'{state.get('bonus_objective', {}).get('title', '추가 목표')}' 목표를 달성해 {bonus_cash:,}원 보상을 획득했습니다.",
                "거래 결과",
            )
        if reputation_delta != 0:
            _insert_notification(
                conn, f"company-reputation:{state['contract_id']}", "company", "회사 평판이 변경되었습니다",
                f"거래 결과와 보너스에 따라 회사 평판이 {row['reputation']}에서 {new_reputation}으로 변경되었습니다.",
                "회사 현황",
            )
        if after != before:
            relation_message = f"{offer['buyer']}와의 관계도가 {before}에서 {after}점으로 변경되었습니다."
            if offer.get("is_recovery"):
                relation_message += " 관계 회복 거래 보너스가 적용되었습니다."
            _insert_notification(conn, f"buyer-relationship:{state['contract_id']}", "buyer",
                                 "거래처 관계도가 변경되었습니다", relation_message, "거래처 보기")
        if unlocked:
            _insert_notification(conn, f"reorder-unlocked:{state['contract_id']}", "buyer",
                                 "새로운 재주문이 도착했습니다",
                                 f"{offer['buyer']}가 다시 거래를 제안했습니다. 시장 탐색에서 {unlocked}차 재주문 조건을 확인하세요.",
                                 "시장 탐색")
        if recontract_started:
            _insert_notification(
                conn, f"recontract-cooldown:{_buyer_id(offer)}:{int(buyer_row['recontract_count'])}",
                "buyer", "재계약 준비 기간이 시작되었습니다",
                f"{offer['buyer']}와 3차 재주문을 완료했습니다. {growth.RECONTRACT_COOLDOWN_MONTHS}개월 후 관계도 조건을 충족하면 새 조건으로 재계약할 수 있습니다.",
                "거래처 보기",
            )
        if offer.get("is_recontract"):
            _insert_notification(
                conn, f"recontract-completed:{_buyer_id(offer)}:{int(offer.get('recontract_number', 1))}",
                "buyer", "새로운 재계약이 체결되었습니다",
                f"{offer['buyer']}와 {int(offer.get('recontract_number', 1))}차 재계약을 완료했습니다. 새로운 거래 조건으로 다시 시작합니다.",
                "거래처 보기",
            )

        # 이번 정산으로 월차가 갱신되어 재계약 대기 기간이 끝난 파트너에게 한 번만 알린다.
        current_month_after_settlement = int(conn.execute("SELECT current_month FROM company WHERE id = 1").fetchone()[0])
        ready_buyers = conn.execute(
            """SELECT buyer_id, buyer_name, recontract_count FROM buyer_relationships
               WHERE cycle_reorders_completed >= ? AND next_recontract_month IS NOT NULL
                 AND next_recontract_month <= ? AND relationship_score >= ?""",
            (growth.REORDERS_PER_CYCLE, current_month_after_settlement, growth.RECONTRACT_MIN_SCORE),
        ).fetchall()
        for ready in ready_buyers:
            cycle = int(ready["recontract_count"]) + 1
            _insert_notification(
                conn, f"recontract-ready:{ready['buyer_id']}:{cycle}", "buyer",
                "새로운 재계약 제안이 도착했습니다",
                f"{ready['buyer_name']}와의 재계약 준비 기간이 끝났습니다. 시장 탐색의 재계약 탭에서 새로운 조건을 확인하세요.",
                "시장 탐색",
            )

        if rank_after > rank_before:
            _insert_notification(conn, f"company-rank:{state['contract_id']}", "company", "회사 등급이 상승했습니다!",
                                 f"축하합니다. 회사가 {growth.RANK_NAMES[rank_before]}에서 {growth.RANK_NAMES[rank_after]}(으)로 승급했습니다. 새로운 거래처가 해금되었습니다.",
                                 "시장 탐색")
        if mastery_level > 1 and mastery_level > game_engine.mastery_level_from_experience(mastery_before):
            _insert_notification(conn, f"mastery:{state['contract_id']}", "company", "상품 전문성이 성장했습니다",
                                 f"{mastery_group} 상품 전문성이 Lv.{mastery_level}로 상승했습니다.", "회사 현황")
        if new_cash < 0:
            _insert_notification(conn, f"cash-warning:{state['contract_id']}", "warning", "운영 자금이 부족합니다",
                                 f"월 고정비 정산 후 보유 자금이 {new_cash:,}원이 되었습니다. 다음 거래의 수익성과 지출을 신중하게 관리하세요.",
                                 "회사 현황")
        conn.execute("UPDATE contracts SET state_json = ? WHERE contract_id = ?",
                     (json.dumps(completed_state, ensure_ascii=False), state["contract_id"]))
    return change

def purchase_upgrade(upgrade_code: str) -> tuple[bool, str]:
    from core.game_data import UPGRADES

    if upgrade_code not in UPGRADES:
        return False, "알 수 없는 업그레이드입니다."
    upgrade = UPGRADES[upgrade_code]
    column = upgrade["column"]
    # Column names come only from the fixed UPGRADES whitelist above.
    with _connect() as conn:
        row = conn.execute("SELECT cash, sales_level, logistics_level FROM company WHERE id = 1").fetchone()
        current_level = int(row[column])
        if current_level >= int(upgrade["max_level"]):
            return False, "이미 최대 레벨입니다."
        if int(row["cash"]) < int(upgrade["cost"]):
            return False, "보유 자금이 부족합니다."
        new_level = current_level + 1
        conn.execute(
            f"UPDATE company SET cash = cash - ?, {column} = {column} + 1 WHERE id = 1",
            (int(upgrade["cost"]),),
        )
        _insert_notification(
            conn,
            f"upgrade:{upgrade_code}:level:{new_level}",
            "company",
            "회사 업그레이드를 완료했습니다",
            f"{upgrade['name']}이(가) 레벨 {new_level}이 되었습니다. 업그레이드 효과가 거래에 반영됩니다.",
            "회사 현황",
        )
    return True, f"{upgrade['name']} 업그레이드를 완료했습니다."


def get_history(limit: int = 20) -> list[dict[str, Any]]:
    init_db()
    with _connect() as conn:
        rows = conn.execute(
            """SELECT state_json, status, profit, score, created_at, completed_at
               FROM contracts ORDER BY created_at DESC LIMIT ?""",
            (max(1, min(int(limit), 100)),),
        ).fetchall()
    history = []
    for row in rows:
        state = json.loads(row["state_json"])
        history.append({
            "state": state,
            "status": row["status"],
            "profit": int(row["profit"]),
            "score": int(row["score"]),
            "created_at": row["created_at"],
            "completed_at": row["completed_at"],
        })
    return history


def get_ledger(limit: int = 20) -> list[dict[str, Any]]:
    init_db()
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM ledger ORDER BY id DESC LIMIT ?",
            (max(1, min(int(limit), 100)),),
        ).fetchall()
        return [dict(row) for row in rows]


def get_new_achievements() -> tuple[list[str], list[str]]:
    """아직 확인하지 않은 달성 항목의 (키 목록, 묶음별 최고 단계 문구)."""
    company = get_company()
    buyers = [(r["buyer_id"], r["buyer_name"], r["relationship_score"]) for r in get_relationships()]
    with _connect() as conn:
        seen = {row[0] for row in conn.execute("SELECT key FROM seen_achievements")}
    new = [item for item in growth.achievements(
        company["rank_level"], company["reputation"], company["cash"], buyers) if item[1] not in seen]
    return [key for _, key, _ in new], list({group: text for group, _, text in new}.values())


def mark_achievements_seen(keys: list[str]) -> None:
    with _connect() as conn:
        conn.executemany("INSERT OR IGNORE INTO seen_achievements VALUES (?)", [(k,) for k in keys])
