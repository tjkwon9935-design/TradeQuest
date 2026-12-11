"""회사 성장 허브. 게임 계산과 저장은 core/repository 계층에 위임한다."""

import html as html_lib

import streamlit as st

from core import game_engine, growth
from core.game_data import COMPANY_POLICIES, UPGRADES
from database import repository as repo
from ui import growth_view, icons
from ui.common import html, money


GROWTH_SECTIONS = (
    ("upgrades", "인력·시설", "staff_sales"),
    ("roadmap", "성장 로드맵", "growth"),
    ("buyers", "거래처 관계", "relationship_partner"),
    ("mastery", "상품 전문성", "chip"),
    ("policy", "경영 방침", "policy_balanced"),
)


STAGE_COPY = {
    1: "첫 거래를 만들고 사업의 기반을 다지는 단계",
    2: "안정적인 거래와 반복 주문으로 성장하는 단계",
    3: "전문 인력과 다양한 거래를 운영하는 단계",
    4: "여러 시장에서 사업을 확장하는 최종 단계",
}

POLICY_ICONS = {
    "balanced": "policy_balanced",
    "cost_saving": "policy_cost_saving",
    "quality_first": "policy_quality_first",
    "delivery_first": "policy_delivery_first",
    "customer_first": "policy_customer_first",
}


# ---------------------------------------------------------------------------
# Growth hub header and navigation
# ---------------------------------------------------------------------------
def _growth_hero(company: dict) -> None:
    info = repo.get_growth_summary()
    level = int(info["rank_level"])
    reputation = int(info["reputation"])
    settled = int(info["settled"])
    profit = int(info["profit"])
    rank_name = growth.RANK_NAMES[level]
    progress = growth.rank_progress(level, settled, reputation, profit)
    if progress is None:
        goal_text = "최고 등급 달성 · 글로벌 무역기업"
    else:
        goal_text = f"다음 목표 · {growth.RANK_NAMES[level + 1]}"

    html(
        '<section class="tq-growth-hero">'
        '<div class="tq-growth-hero-art">'
        f'{icons.tag("growth", 112)}'
        '</div>'
        '<div class="tq-growth-hero-copy">'
        f'<span class="tq-growth-kicker">COMPANY DEVELOPMENT HQ · {int(company["current_month"])}개월 차</span>'
        '<h1>회사의 다음 항해를 준비하세요</h1>'
        '<p>직원을 키우고, 거래처와 신뢰를 쌓고, 우리 회사만의 경영 전략을 선택하세요.</p>'
        '<div class="tq-growth-hero-stats">'
        f'<span>완료 거래 <b>{settled}건</b></span>'
        f'<span>회사 평판 <b>{reputation} / 100</b></span>'
        f'<span>누적 순이익 <b>{money(profit)}</b></span>'
        '</div>'
        '</div>'
        '<div class="tq-growth-rank-tile">'
        f'{icons.tag(f"rank_{level}", 112)}'
        '<div><small>현재 회사 등급</small>'
        f'<strong>Lv.{level}</strong>'
        f'<b>{html_lib.escape(rank_name)}</b>'
        f'<em>{html_lib.escape(goal_text)}</em></div>'
        '</div>'
        '</section>'
    )


def _select_growth_section(section: str) -> None:
    st.session_state["growth_section"] = section


def _growth_navigation() -> str:
    selected = st.session_state.get("growth_section", "upgrades")
    valid = {item[0] for item in GROWTH_SECTIONS}
    if selected not in valid:
        selected = "upgrades"
        st.session_state["growth_section"] = selected

    icon_css = "".join(
        f'.st-key-growth_nav_{code} button::before{{content:"";display:block;flex:none;'
        f'width:2.35rem;height:2.35rem;background:url("{icons.uri(icon_name)}") center/contain no-repeat;'
        f'image-rendering:pixelated}}'
        for code, _, icon_name in GROWTH_SECTIONS
    )
    html(f"<style>{icon_css}</style>")
    with st.container(key="growth_navigation"):
        columns = st.columns(5, gap="small")
        for column, (code, label, _) in zip(columns, GROWTH_SECTIONS):
            with column:
                st.button(
                    label,
                    key=f"growth_nav_{code}",
                    type="primary" if selected == code else "secondary",
                    use_container_width=True,
                    on_click=_select_growth_section,
                    args=(code,),
                )
    return selected


def _section_heading(kicker: str, title: str, description: str, icon_name: str) -> None:
    html(
        '<div class="tq-growth-section-heading">'
        f'<div class="tq-growth-section-icon">{icons.tag(icon_name, 72)}</div>'
        '<div><span class="tq-section-kicker">'
        f'{html_lib.escape(kicker)}</span><h2>{html_lib.escape(title)}</h2>'
        f'<p>{html_lib.escape(description)}</p></div>'
        '</div>'
    )


# ---------------------------------------------------------------------------
# Monthly operating cost summary
# ---------------------------------------------------------------------------
def _monthly_cost_panel(company: dict) -> None:
    costs = game_engine.monthly_fixed_costs(company)
    cost_items = (
        ("cost_office_rent", "사무실 임대료", costs["office_rent"]),
        ("cost_office_operations", "사무실 운영비", costs["office_operations"]),
        ("cost_sales_salary", "영업 담당자 급여", costs["sales_salary"]),
        ("cost_logistics_salary", "물류 담당자 급여", costs["logistics_salary"]),
    )
    cost_html = "".join(
        '<div class="tq-growth-cost-item">'
        f'<div class="tq-growth-cost-icon">{icons.tag(icon_name, 48)}</div>'
        f'<div><small>{html_lib.escape(label)}</small><b>{money(amount)}</b></div>'
        '</div>'
        for icon_name, label, amount in cost_items
    )
    html(
        '<section class="tq-growth-cost-panel">'
        '<div class="tq-growth-cost-intro">'
        f'{icons.tag("cost", 48)}'
        '<div><span class="tq-section-kicker">MONTHLY OPERATING COST</span>'
        '<h3>회사 운영비 안내</h3>'
        '<p>거래를 정산할 때마다 한 달이 지나며, 아래 비용이 자동으로 반영됩니다.</p></div>'
        '</div>'
        f'<div class="tq-growth-cost-total"><small>이번 달 예상 고정비</small>'
        f'<strong>{money(costs["total"])}</strong></div>'
        f'<div class="tq-growth-cost-items">{cost_html}</div>'
        '</section>'
    )


# ---------------------------------------------------------------------------
# Staff upgrades
# ---------------------------------------------------------------------------
def _upgrade_effect(code: str, level: int, maximum: int) -> tuple[str, str]:
    if code == "sales":
        current = f"현재 효과 · 거래 성사 확률 +{level * 2}%p"
        following = "다음 레벨 · 거래 성사 확률 +2%p 추가" if level < maximum else "영업 역량 최대 레벨 달성"
    else:
        current = f"현재 효과 · 운송 기간 {level}일 단축"
        following = "다음 레벨 · 운송 기간 1일 추가 단축" if level < maximum else "물류 운영 최대 레벨 달성"
    return current, following


def _upgrade_card(company: dict, code: str) -> None:
    upgrade = UPGRADES[code]
    level = int(company[upgrade["column"]])
    maximum = int(upgrade["max_level"])
    maxed = level >= maximum
    upgrade_cost = int(upgrade["cost"])
    short = max(0, upgrade_cost - int(company["cash"]))
    current_effect, next_effect = _upgrade_effect(code, level, maximum)
    segments = "".join(
        f'<i class="{"filled" if step < level else ""}"></i>' for step in range(maximum)
    )
    action_label = (
        "최대 레벨 달성" if maxed else
        f"자금 {money(short)} 부족" if short else
        f"{money(upgrade["cost"])} · 업그레이드"
    )

    with st.container(border=True, key=f"growth_upgrade_card_{code}"):
        html(
            '<article class="tq-growth-upgrade-card">'
            '<div class="tq-growth-upgrade-head">'
            f'<div class="tq-growth-upgrade-art">{icons.tag(f"staff_{code}", 104)}</div>'
            '<div class="tq-growth-upgrade-title">'
            f'<span class="tq-growth-card-kicker">{("SALES TEAM" if code == "sales" else "LOGISTICS TEAM")}</span>'
            f'<h3>{html_lib.escape(upgrade["name"])}</h3>'
            f'<p>{html_lib.escape(upgrade["description"])}</p>'
            '</div>'
            '</div>'
            '<div class="tq-growth-level-line">'
            f'<span>운영 레벨 <b>Lv.{level} / {maximum}</b></span>'
            f'<div class="tq-growth-level-segments">{segments}</div>'
            '</div>'
            f'<div class="tq-growth-effect-current">{html_lib.escape(current_effect)}</div>'
            f'<div class="tq-growth-effect-next">{html_lib.escape(next_effect)}</div>'
            '<div class="tq-growth-upgrade-price">'
            f'<span>업그레이드 비용 <b>{money(upgrade_cost)}</b></span>'
            f'<span>보유 자금 <b>{money(company["cash"])}</b></span>'
            '</div>'
            '</article>'
        )
        if st.button(
            action_label,
            key=f"upgrade_{code}",
            disabled=maxed or short > 0,
            type="primary" if not maxed and short == 0 else "secondary",
            use_container_width=True,
        ):
            ok, message = repo.purchase_upgrade(code)
            if ok:
                st.session_state["toast"] = message
                st.rerun()
            st.warning(message)


def _upgrades(company: dict) -> None:
    _section_heading(
        "STAFF & FACILITIES", "인력과 운영 시설",
        "전문 인력을 고용해 거래 협상과 물류 운영 능력을 강화하세요.", "staff_sales",
    )
    columns = st.columns(2, gap="large")
    for column, code in zip(columns, ("sales", "logistics")):
        with column:
            _upgrade_card(company, code)
    html(
        '<div class="tq-growth-tip">'
        f'{icons.tag("info", 32)}'
        '<span>직원 급여는 매월 고정비에 포함됩니다. 업그레이드 효과와 매월 발생하는 유지 비용을 함께 고려하세요.</span>'
        '</div>'
    )


# ---------------------------------------------------------------------------
# Rank roadmap and company capability
# ---------------------------------------------------------------------------
def _metric_bar(label: str, value: str, ratio: float) -> str:
    ratio = max(0.0, min(1.0, float(ratio)))
    return (
        '<div class="tq-score tq-score--growth">'
        f'<div><span>{html_lib.escape(label)}</span><b>{html_lib.escape(value)}</b></div>'
        f'<i style="--v:{ratio:.0%}"></i></div>'
    )


def _growth_roadmap(company: dict) -> None:
    info = repo.get_growth_summary()
    level = int(info["rank_level"])
    settled = int(info["settled"])
    reputation = int(info["reputation"])
    profit = int(info["profit"])

    nodes = []
    for rank in range(1, 5):
        if rank < level:
            state_class, state_label = "done", "달성 완료"
        elif rank == level:
            state_class, state_label = "current", "현재 등급"
        else:
            state_class, state_label = "locked", "도전 목표"

        if rank == 1:
            requirement = "사업 시작 · 첫 거래 준비"
        else:
            deals_goal, rep_goal, profit_goal = growth.RANK_RULES[rank]
            profit_requirement = f"누적 이익 {money(profit_goal)}"
            requirement = f"거래 {deals_goal}건 · 평판 {rep_goal} · {profit_requirement}"

        nodes.append(
            f'<div class="tq-road-node {state_class}">'
            '<div class="tq-road-node-top">'
            f'<div class="tq-road-node-art">{icons.tag(f"rank_{rank}", 64)}</div>'
            f'<span class="tq-road-status">{state_label}</span></div>'
            f'<strong>Lv.{rank} {html_lib.escape(growth.RANK_NAMES[rank])}</strong>'
            f'<p>{html_lib.escape(STAGE_COPY[rank])}</p>'
            f'<small>{html_lib.escape(requirement)}</small>'
            '</div>'
        )

    progress = growth.rank_progress(level, settled, reputation, profit)
    if progress is None:
        next_goal = (
            '<div class="tq-next-goal maxed">'
            '<strong>최고 등급 달성!</strong>'
            '<span>TradeQuest가 글로벌 무역기업 단계에 도달했습니다. 이제 더 큰 거래와 안정적인 운영을 이어가세요.</span>'
            '</div>'
        )
    else:
        next_rank = growth.RANK_NAMES[level + 1]
        deal_progress = progress["deals"]
        reputation_progress = progress["reputation"]
        profit_progress = progress["profit"]
        profit_goal_text = money(profit_progress[1])
        deal_text = f"{settled} / {deal_progress[1]}건"
        reputation_text = f"{reputation} / {reputation_progress[1]}점"
        profit_text = f"{money(profit)} / {profit_goal_text}"
        progress_bars = (
            _metric_bar("정산 완료 거래", deal_text, deal_progress[2])
            + _metric_bar("회사 평판", reputation_text, reputation_progress[2])
            + _metric_bar("누적 순이익", profit_text, profit_progress[2])
        )
        next_goal = (
            '<div class="tq-next-goal">'
            '<div class="tq-next-goal-title"><span>다음 승급 목표</span>'
            f'<strong>Lv.{level + 1} {html_lib.escape(next_rank)}</strong></div>'
            f'{progress_bars}'
            '</div>'
        )

    html(
        '<section class="tq-growth-roadmap">'
        '<div class="tq-growth-roadmap-head"><div>'
        '<span class="tq-section-kicker">COMPANY JOURNEY</span>'
        '<h3>우리 회사의 성장 여정</h3>'
        '<p>네 단계의 회사 등급을 따라 성장 목표를 하나씩 달성하세요.</p>'
        '</div>'
        f'<div class="tq-growth-current">{icons.tag(f"rank_{level}", 76)}'
        f'<div><small>현재 회사 등급</small><strong>Lv.{level} {html_lib.escape(growth.RANK_NAMES[level])}</strong></div></div>'
        '</div>'
        f'<div class="tq-road-track">{"".join(nodes)}</div>'
        f'{next_goal}'
        '</section>'
    )

    capability_cards = []
    for code, icon_name, label in (
        ("sales", "staff_sales", "영업 역량"),
        ("logistics", "staff_logistics", "물류 운영 역량"),
    ):
        config = UPGRADES[code]
        current = int(company[config["column"]])
        maximum = int(config["max_level"])
        effect = f"거래 성사 확률 +{current * 2}%p" if code == "sales" else f"운송 기간 {current}일 단축"
        segments = "".join(
            f'<i class="{"filled" if step < current else ""}"></i>' for step in range(maximum)
        )
        capability_cards.append(
            '<div class="tq-capability-card">'
            f'<div class="tq-capability-icon">{icons.tag(icon_name, 76)}</div>'
            '<div class="tq-capability-copy">'
            f'<span>{label}</span><strong>{html_lib.escape(config["name"])}</strong>'
            f'<small>{html_lib.escape(config["description"])}</small>'
            f'<div class="tq-growth-level-segments">{segments}</div>'
            f'<em>현재 효과 · {effect} · Lv.{current} / {maximum}</em>'
            '</div></div>'
        )
    html(
        '<section class="tq-capability-section">'
        '<div class="tq-section-heading"><h3>회사의 핵심 운영 역량</h3>'
        '<span>고용한 인력의 현재 효과</span></div>'
        '<div class="tq-capability-grid">' + "".join(capability_cards) + '</div>'
        '</section>'
    )


# ---------------------------------------------------------------------------
# Product mastery
# ---------------------------------------------------------------------------
def _mastery_panel() -> None:
    rows = repo.get_product_mastery()
    next_threshold = {1: 100, 2: 250, 3: 500}
    icons_by_group = {
        "food": "tea", "beauty": "cosmetics", "components": "chip", "lifestyle": "living"
    }
    cards = []
    for item in rows:
        level = int(item["level"])
        exp = int(item["experience"])
        goal = next_threshold.get(level)
        progress = 1.0 if goal is None else min(1.0, exp / goal)
        remaining = 0 if goal is None else max(0, goal - exp)
        progress_text = "최고 숙련도 달성" if goal is None else f"{exp} / {goal} EXP · 다음 레벨까지 {remaining} EXP"
        segments = "".join(
            f'<i class="{"filled" if step < level else ""}"></i>' for step in range(4)
        )
        cards.append(
            '<div class="tq-mastery-card">'
            f'<div class="tq-mastery-icon">{icons.tag(icons_by_group.get(item["product_group"], "deal"), 88)}</div>'
            '<div class="tq-mastery-copy">'
            f'<div class="tq-mastery-head"><strong>{html_lib.escape(item["label"])} 전문성</strong>'
            f'<b>Lv.{level}</b></div>'
            f'<div class="tq-mastery-track"><i style="width:{progress * 100:.1f}%"></i></div>'
            f'<div class="tq-mastery-levels">{segments}</div>'
            f'<small>{progress_text}</small>'
            '</div></div>'
        )

    _section_heading(
        "PRODUCT RESEARCH", "상품 전문성 연구소",
        "거래를 완료할수록 해당 상품군의 제안 성사율과 조달 효율이 좋아집니다.", "chip",
    )
    html('<section class="tq-mastery-section"><div class="tq-mastery-grid">'
         + "".join(cards) + '</div></section>')


# ---------------------------------------------------------------------------
# Company policy selection
# ---------------------------------------------------------------------------
def _policy_effects(policy: dict) -> list[tuple[str, str]]:
    effects = []
    supplier = float(policy.get("supplier_cost_multiplier", 1.0))
    shipping = float(policy.get("shipping_cost_multiplier", 1.0))
    quality = int(policy.get("quality_score_bonus", 0))
    delivery = int(policy.get("delivery_bonus_days", 0))
    customer = int(policy.get("customer_score_bonus", 0))
    quote = float(policy.get("quote_bonus", 0))
    relation = int(policy.get("relationship_bonus", 0))

    if supplier != 1:
        change = abs(round((supplier - 1) * 100))
        effects.append((f"조달비 {'+' if supplier > 1 else '−'}{change}%", "cost" if supplier < 1 else "warn"))
    if shipping != 1:
        change = abs(round((shipping - 1) * 100))
        effects.append((f"운송비 {'+' if shipping > 1 else '−'}{change}%", "warn" if shipping > 1 else "good"))
    if quality:
        effects.append((f"품질 평가 {quality:+d}점", "good" if quality > 0 else "warn"))
    if delivery:
        effects.append((f"납기 여유 +{delivery}일", "good"))
    if customer:
        effects.append((f"고객 평가 +{customer}점", "good"))
    if quote:
        effects.append((f"제안 성사 보정 +{quote:g}%p", "good"))
    if relation:
        effects.append((f"관계도 +{relation}점", "good"))
    if not effects:
        effects.append(("별도 보정 없음 · 균형 운영", "neutral"))
    return effects


def _policy_panel(company: dict) -> None:
    current_month = int(company["current_month"])
    changed = int(company.get("policy_changed_month", 0)) == current_month
    current_policy = company.get("company_policy", "balanced")
    current_policy_data = COMPANY_POLICIES.get(current_policy, COMPANY_POLICIES["balanced"])

    _section_heading(
        "MANAGEMENT STRATEGY", "이번 달 경영 방침",
        "매월 한 번 전략을 선택할 수 있습니다. 선택한 방침은 이번 달 거래의 비용과 평가에 영향을 줍니다.",
        POLICY_ICONS.get(current_policy, "policy_balanced"),
    )
    current_effects = "".join(
        f'<span class="tq-policy-effect {tone}">{html_lib.escape(label)}</span>'
        for label, tone in _policy_effects(current_policy_data)
    )
    html(
        '<div class="tq-policy-current-banner">'
        '<div><span class="tq-growth-card-kicker">CURRENT STRATEGY</span>'
        f'<strong>{html_lib.escape(current_policy_data["name"])}</strong>'
        f'<p>{html_lib.escape(current_policy_data["description"])}</p></div>'
        f'<div class="tq-policy-effect-list">{current_effects}</div>'
        '</div>'
    )

    policies = list(COMPANY_POLICIES.items())
    for start in range(0, len(policies), 3):
        columns = st.columns(3, gap="medium")
        for column, (code, policy) in zip(columns, policies[start:start + 3]):
            with column:
                with st.container(border=True, key=f"policy_card_{code}"):
                    is_current = code == current_policy
                    effects = "".join(
                        f'<span class="tq-policy-effect {tone}">{html_lib.escape(label)}</span>'
                        for label, tone in _policy_effects(policy)
                    )
                    html(
                        '<article class="tq-growth-policy-card">'
                        f'<div class="tq-growth-policy-art">{icons.tag(POLICY_ICONS[code], 88)}</div>'
                        '<div class="tq-growth-policy-copy">'
                        f'<span class="tq-growth-card-kicker">{"ACTIVE POLICY" if is_current else "MANAGEMENT OPTION"}</span>'
                        f'<h3>{html_lib.escape(policy["name"])}</h3>'
                        f'<p>{html_lib.escape(policy["description"])}</p>'
                        f'<div class="tq-policy-effect-list">{effects}</div>'
                        '</div></article>'
                    )
                    if is_current:
                        button_label = "현재 적용 중"
                    elif changed:
                        button_label = "다음 달부터 변경 가능"
                    else:
                        button_label = "이번 달 방침으로 선택"
                    if st.button(
                        button_label,
                        key=f"set_policy_{code}",
                        use_container_width=True,
                        type="primary" if is_current else "secondary",
                        disabled=changed or is_current,
                    ):
                        ok, message = repo.set_company_policy(code)
                        if ok:
                            st.session_state["toast"] = message
                            st.rerun()
                        st.warning(message)

    if changed:
        html(
            '<div class="tq-growth-tip is-locked">'
            f'{icons.tag("month", 32)}'
            '<span>이번 달 경영 방침은 이미 선택했습니다. 다음 달이 시작되면 다시 변경할 수 있습니다.</span>'
            '</div>'
        )
    else:
        html(
            '<div class="tq-growth-tip">'
            f'{icons.tag("info", 32)}'
            '<span>이번 달에 아직 방침을 선택하지 않았습니다. 거래 시작 전에 회사 운영 전략을 결정하세요.</span>'
            '</div>'
        )


def render() -> None:
    """회사 성장 페이지 전체 UI를 게임 내 회사 본부처럼 구성한다."""
    company = repo.get_company()
    _growth_hero(company)
    _monthly_cost_panel(company)
    selected = _growth_navigation()

    if selected == "upgrades":
        _upgrades(company)
    elif selected == "roadmap":
        _section_heading(
            "COMPANY JOURNEY", "성장 로드맵",
            "거래 실적과 운영 역량을 쌓아 네 단계의 회사 등급을 달성하세요.", "growth",
        )
        _growth_roadmap(company)
    elif selected == "buyers":
        growth_view.buyers_panel()
    elif selected == "mastery":
        _mastery_panel()
    elif selected == "policy":
        _policy_panel(company)
