import numpy as np
import random
import json
from pathlib import Path

# ----- 基本设定 -----

GROUPS = ["workers", "middle", "youth", "elderly", "elite", "immigrants"]

# 治理模式参数：影响信任演化、极化敏感度、执行力等
MODE_PARAMS = {
    "nordic": {
        "name": "Nordic Consensus",
        "trust_sensitivity": 0.9,    # 决策对信任的效果更稳定
        "polar_sensitivity": 0.6,    # 极化增长更慢
        "execution": 0.7,            # 政策执行力中高
        "dialogue_boost": 0.2
    },
    "technocratic": {
        "name": "Technocratic",
        "trust_sensitivity": 0.8,
        "polar_sensitivity": 1.1,    # 集中决策下，差错极化后果更大
        "execution": 1.0,            # 执行力高
        "dialogue_boost": -0.05
    },
    "oecd": {
        "name": "OECD Liberal",
        "trust_sensitivity": 1.0,
        "polar_sensitivity": 1.0,
        "execution": 0.7,
        "dialogue_boost": 0.0
    },
    "hybrid": {
        "name": "Adaptive Hybrid",
        "trust_sensitivity": 1.0,
        "polar_sensitivity": 0.9,
        "execution": 0.8,
        "dialogue_boost": 0.1
    }
}

# 全局状态（由 app 通过 get_state / set_state 操作）
_state = None

def init_state(mode: str = "hybrid"):
    """初始化全局状态"""
    global _state
    mode = mode if mode in MODE_PARAMS else "hybrid"
    _state = {
        "mode": mode,
        "turn": 0,
        # 群体信任
        "trust": np.random.uniform(0.45, 0.6, len(GROUPS)),
        # 核心宏观指标
        "approval": 0.55,
        "polar": 0.20,          # 社会极化
        "dialogue": 0.35,       # 公共理性对话水平
        "media_trust": 0.5,     # 媒体公信力
        "info_integrity": 0.55, # 信息完整性/去谣言能力
        "ai_disinfo_risk": 0.30,# AI驱动错误信息风险
        "governance_capacity": 0.65, # 政策执行/协调能力
        "youth_opportunity": 0.55,   # 青年机会感
        "fiscal_risk": 0.30,         # 财政风险
        # 历史轨迹用于画图
        "history": []
    }
    record_history()
    return _state

def get_state():
    return _state

def load_events(path: str):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def record_history():
    """记录当前状态到历史，用于可视化"""
    h = _state["history"]
    h.append({
        "turn": _state["turn"],
        "approval": _state["approval"],
        "polar": _state["polar"],
        "dialogue": _state["dialogue"],
        "media_trust": _state["media_trust"],
        "info_integrity": _state["info_integrity"],
        "ai_disinfo_risk": _state["ai_disinfo_risk"],
        "governance_capacity": _state["governance_capacity"],
        "youth_opportunity": _state["youth_opportunity"],
        "fiscal_risk": _state["fiscal_risk"],
        "trust_avg": float(np.mean(_state["trust"]))
    })

def apply_option(option: dict):
    """根据所选项更新全局状态"""
    global _state
    mode_param = MODE_PARAMS[_state["mode"]]

    # 1) 群体信任变化
    dt = np.array(option.get("trust_delta", [0]*len(GROUPS)))
    dt = dt * mode_param["trust_sensitivity"]
    _state["trust"] = np.clip(_state["trust"] + dt, 0, 1)

    # 2) 公共支持率
    _state["approval"] = np.clip(
        _state["approval"] + option.get("approval_delta", 0.0),
        0, 1
    )

    # 3) 对话水平
    _state["dialogue"] = np.clip(
        _state["dialogue"]
        + option.get("dialogue_delta", 0.0)
        + mode_param["dialogue_boost"] * 0.02,
        0, 1
    )

    # 4) 媒体信任 & 信息完整性 & AI虚假信息风险
    _state["media_trust"] = np.clip(
        _state["media_trust"] + option.get("media_trust_delta", 0.0),
        0, 1
    )
    _state["info_integrity"] = np.clip(
        _state["info_integrity"] + option.get("info_integrity_delta", 0.0),
        0, 1
    )
    _state["ai_disinfo_risk"] = np.clip(
        _state["ai_disinfo_risk"] + option.get("ai_disinfo_delta", 0.0),
        0, 1
    )

    # 5) 青年机会 & 财政风险 &治理能力
    _state["youth_opportunity"] = np.clip(
        _state["youth_opportunity"] + option.get("youth_delta", 0.0),
        0, 1
    )
    _state["fiscal_risk"] = np.clip(
        _state["fiscal_risk"] + option.get("fiscal_delta", 0.0),
        0, 1
    )
    _state["governance_capacity"] = np.clip(
        _state["governance_capacity"] + option.get("gov_cap_delta", 0.0),
        0, 1
    )

    # 6) 极化：由信任差异 + 当前政策极化项驱动 + 模式敏感度
    trust_var = float(np.var(_state["trust"]))
    polar_shock = option.get("polar_delta", 0.0)
    _state["polar"] = np.clip(
        _state["polar"]
        + (polar_shock + trust_var * 0.02) * mode_param["polar_sensitivity"],
        0, 1
    )

    # 7) 回合数 + 历史
    _state["turn"] += 1
    record_history()

def compute_risk_levels():
    """输出一个适合雷达图的风险概况"""
    s = _state
    # 这里用简单线性组合示意，你之后可以替换为论文级公式
    social_risk = (s["polar"] * 0.5
                   + (1 - s["dialogue"]) * 0.3
                   + (1 - np.mean(s["trust"])) * 0.2)
    legitimacy_risk = (0.6 * (1 - s["approval"])
                       + 0.4 * (1 - np.mean(s["trust"])))
    info_risk = (0.5 * (1 - s["media_trust"])
                 + 0.3 * (1 - s["info_integrity"])
                 + 0.2 * s["ai_disinfo_risk"])
    youth_risk = 1 - s["youth_opportunity"]
    fiscal_risk = s["fiscal_risk"]
    capacity_risk = 1 - s["governance_capacity"]

    return {
        "Social Cohesion Risk": float(np.clip(social_risk, 0, 1)),
        "Legitimacy Risk": float(np.clip(legitimacy_risk, 0, 1)),
        "Information Disorder Risk": float(np.clip(info_risk, 0, 1)),
        "Youth Future Risk": float(np.clip(youth_risk, 0, 1)),
        "Fiscal Stress": float(np.clip(fiscal_risk, 0, 1)),
        "Governance Capacity Gap": float(np.clip(capacity_risk, 0, 1))
    }

def switch_mode(new_mode: str):
    """切换治理模式（Meta Governance Sandbox）"""
    global _state
    if new_mode in MODE_PARAMS:
        _state["mode"] = new_mode
        record_history()

def random_event(events):
    return random.choice(events) if events else None
