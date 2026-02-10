#!/usr/bin/env python3
"""B端AI应用开发商单获客智能体（最小原型）"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from typing import Any


BUDGET_MAP = {
    "low": 6,
    "medium": 12,
    "high": 20,
}

URGENCY_MAP = {
    "low": 5,
    "medium": 10,
    "high": 15,
}

ACTION_THRESHOLDS = [
    (80, "立即跟进：安排30分钟需求澄清会 + 输出PoC范围"),
    (60, "重点培育：补齐需求与预算信息，3天内二次触达"),
    (0, "低优先级维护：纳入月度内容触达池，观察信号变化"),
]


@dataclass
class LeadScore:
    company: str
    industry: str
    total: int
    breakdown: dict[str, int]
    recommendation: str
    outreach_message: str


def clamp(value: int, low: int, high: int) -> int:
    return max(low, min(high, value))


def completeness_score(lead: dict[str, Any]) -> int:
    required = [
        "company",
        "industry",
        "use_case_fit",
        "budget_level",
        "decision_access",
        "urgency",
        "engagement_signal",
        "pain_point",
    ]
    filled = sum(1 for key in required if lead.get(key) not in (None, "", []))
    return round((filled / len(required)) * 10)


def score_lead(lead: dict[str, Any]) -> LeadScore:
    scenario = clamp(int(lead.get("use_case_fit", 0)), 0, 25)
    budget = BUDGET_MAP.get(str(lead.get("budget_level", "low")).lower(), 6)
    decision = clamp(int(lead.get("decision_access", 0)), 0, 20)
    urgency = URGENCY_MAP.get(str(lead.get("urgency", "low")).lower(), 5)
    engagement = clamp(int(lead.get("engagement_signal", 0)), 0, 10)
    complete = completeness_score(lead)

    breakdown = {
        "业务场景匹配度": scenario,
        "预算等级": budget,
        "决策链触达能力": decision,
        "项目紧急程度": urgency,
        "历史互动信号": engagement,
        "数据完整度": complete,
    }

    total = sum(breakdown.values())

    recommendation = next(text for threshold, text in ACTION_THRESHOLDS if total >= threshold)
    outreach = generate_outreach_message(lead, total)

    return LeadScore(
        company=lead.get("company", "未知企业"),
        industry=lead.get("industry", "未知行业"),
        total=total,
        breakdown=breakdown,
        recommendation=recommendation,
        outreach_message=outreach,
    )


def generate_outreach_message(lead: dict[str, Any], total_score: int) -> str:
    company = lead.get("company", "贵司")
    industry = lead.get("industry", "贵行业")
    pain = lead.get("pain_point", "核心业务效率提升")

    if total_score >= 80:
        tone = "我们建议本周直接安排一次需求工作坊，快速明确PoC边界并进入交付评估。"
    elif total_score >= 60:
        tone = "我们可以先用一次30分钟沟通梳理可落地场景，再给出分阶段实施方案。"
    else:
        tone = "如果方便，我们可先发送一份行业案例集，供内部评估后再约深入沟通。"

    return (
        f"您好，我们正在为{industry}企业提供AI应用落地服务。"
        f"了解到{company}当前关注“{pain}”场景，"
        "我们可以在不改变现有业务流程的前提下，先从小范围试点验证ROI。"
        f"{tone}"
    )


def load_leads(path: str) -> list[dict[str, Any]]:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("输入文件必须是JSON数组，每个元素为一个企业线索对象")
    return data


def main() -> None:
    parser = argparse.ArgumentParser(description="B端AI应用开发商单获客智能体")
    parser.add_argument("--input", required=True, help="输入线索JSON文件")
    parser.add_argument("--top", type=int, default=5, help="输出前N条高优先级线索")
    args = parser.parse_args()

    leads = load_leads(args.input)
    scores = [score_lead(lead) for lead in leads]
    scores.sort(key=lambda s: s.total, reverse=True)

    top_n = max(1, args.top)
    print(f"共加载线索 {len(scores)} 条，展示 TOP {top_n}。\n")

    for i, item in enumerate(scores[:top_n], start=1):
        print(f"[{i}] {item.company} | 行业: {item.industry} | 总分: {item.total}")
        print("评分拆解:")
        for k, v in item.breakdown.items():
            print(f"  - {k}: {v}")
        print(f"建议动作: {item.recommendation}")
        print("外联文案:")
        print(f"  {item.outreach_message}")
        print("-" * 80)


if __name__ == "__main__":
    main()
