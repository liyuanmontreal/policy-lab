# app.py
# PeaceNet Policy Lab — 社会模拟实验 (UTF-8)
# 运行命令：streamlit run app.py

import streamlit as st
import json
import random
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

# ---------------------------
# 页面配置
# ---------------------------
st.set_page_config(page_title="PeaceNet Policy Lab", layout="wide")

# ---------------------------
# 加载事件数据
# ---------------------------
#@st.cache_data


def load_events():
    """Load events.json and return list of event objects."""
    try:
        with open("events.json", "r", encoding="utf-8") as f:
            data = json.load(f)
        events = data.get("events", [])
        if not isinstance(events, list):
            raise ValueError("Field 'events' must be a list in events.json.")
        return events
    except Exception as e:
        st.error(f"❌ Failed to load events.json: {e}")
        return []

# ---------------------------
# 初始化状态
# ---------------------------
if "events" not in st.session_state:
    st.session_state.events = load_events()

if "metrics" not in st.session_state:
    st.session_state.metrics = {
        "approval": 0.0,
        "polarization": 0.0,
        "dialogue": 0.0,
        "fiscal_balance": 0.0,
        "info_integrity": 0.0,
        "gov_capacity": 0.0,
        "media_trust": 0.0,
        "trust": np.array([0.6, 0.55, 0.58, 0.62, 0.57, 0.60], dtype=float)
    }

if "trust_history" not in st.session_state:
    st.session_state.trust_history = [st.session_state.metrics["trust"].copy()]


def record_history():
    """每次点击政策后，将指标与信任曲线记录到历史"""
    metrics = st.session_state.metrics

    # 拷贝可绘制的标量部分
    snapshot = {k: float(v) for k, v in metrics.items() if isinstance(v, (int, float, np.floating))}
    st.session_state.history.append(snapshot)

    # 强制复制信任数组（防止引用被覆盖）
    if "trust" in metrics:
        st.session_state.trust_history.append(np.array(metrics["trust"]).copy())



if "history" not in st.session_state:
    #st.session_state.history = [st.session_state.metrics.copy()]
    # Initialize empty history
    st.session_state.history = []
    record_history()  # 只添加干净的第一帧

if "current_event" not in st.session_state:
    st.session_state.current_event = random.choice(st.session_state.events) if st.session_state.events else None

# ---------------------------
# 辅助函数
# ---------------------------
def random_event(events):
    return random.choice(events) if events else None

def apply_option_effects(option):
    """更新社会指标与群体信任，每次点击都产生可见变化"""
    m = st.session_state.metrics

    # 初始化信任（仅一次）
    if "trust" not in m or not isinstance(m["trust"], (list, np.ndarray)):
        m["trust"] = np.array([0.6, 0.55, 0.58, 0.62, 0.57, 0.60], dtype=float)
    trust = np.array(m["trust"], dtype=float)

    # === 1. 总体社会指标变化 ===
    for key, delta_key in [
        ("approval", "approval_delta"),
        ("polarization", "polar_delta"),
        ("dialogue", "dialogue_delta"),
        ("info_integrity", "info_integrity_delta"),
        ("gov_capacity", "gov_cap_delta"),
        ("media_trust", "media_trust_delta")
    ]:
        m[key] += option.get(delta_key, 0.0)

    # === 2. 群体信任随机波动 ===
    # 产生真实随机数：使用 random 模块而非 np.random
    noise = np.array([random.uniform(-0.03, 0.03) for _ in range(6)])

    # 基于总体 approval / polarization 引导群体变化方向
    base = 0.02 * m["approval"] - 0.01 * m["polarization"]

    # 组合噪声 + 基础趋势
    trust = np.clip(trust + base + noise, 0, 1)

    # 保存
    m["trust"] = trust
    return m


def record_history():
    """保存当前指标与信任曲线"""
    m = st.session_state.metrics

    # 记录标量指标
    snapshot = {k: float(v) for k, v in m.items() if isinstance(v, (int, float, np.floating))}
    st.session_state.history.append(snapshot)

    # 记录群体信任（独立副本）
    if "trust" in m:
        st.session_state.trust_history.append(np.array(m["trust"]).copy())



# ---------------------------
# 页面布局：左右两栏
# ---------------------------

st.title("Policy Lab")
#st.caption("社会系统模拟 · 社会信任与政策决策 实验平台")
st.caption(" Social System Simulation Platform")
left_col, right_col = st.columns([1.2, 1])
with left_col:
    if not st.session_state.current_event:
        st.warning("No events loaded. Please check events.json format.")
    else:
        event = st.session_state.current_event
        st.header(f"{event['title_zh']} / {event['title_en']}")
        st.write(event["desc_zh"])
        st.write(f"_{event['desc_en']}_")
        st.markdown("---")

        # 展示选项按钮
        for opt in event["options"]:
            label = f"{opt['label']}. {opt['text_zh']} / {opt['text_en']}"
            if st.button(label, key=opt["label"]):
                st.session_state.metrics = apply_option_effects(opt)
                record_history()
                st.session_state.current_event = random_event(st.session_state.events)
                st.rerun()


        st.markdown("---")
        st.info("Choose different policy, observe system indicators change!")

with right_col:
    st.subheader("System Indicators")
    # df = pd.DataFrame(st.session_state.metrics, index=[0]).T
    # df.columns = ["Value"]
    # st.dataframe(df.style.format("{:.3f}"))
  
    # 当前状态
    state = st.session_state.metrics

    # 为兼容群体信任条形展示，这里可手动添加虚拟群体信任值（后续可由模型更新）
    if "trust" not in state:
        state["trust"] = np.array([0.6, 0.55, 0.58, 0.62, 0.57, 0.60])
    GROUPS = ["Workers 工人", "Middle 中产", "Youth 青年", "Elderly 长者", "Elites 精英", "Immigrants 移民"]

    # 第一行指标
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Approval 支持率", f"{state['approval']:.2f}")
    c2.metric("Avg Trust 平均信任", f"{state['trust'].mean():.2f}")
    c3.metric("Polarization 极化", f"{state['polarization']:.2f}")
    c4.metric("Dialogue 对话度", f"{state['dialogue']:.2f}")

    # 第二行指标
    c5, c6, c7, c8 = st.columns(4)
    c5.metric("Media Trust 媒体信任", f"{state['media_trust']:.2f}")
    c6.metric("Info Integrity 信息完整性", f"{state['info_integrity']:.2f}")
    # 兼容：AI错误信息风险字段（如未定义则默认为0）
    c7.metric("AI Disinfo Risk AI错误信息风险", f"{state.get('ai_disinfo_risk', 0):.2f}")
    c8.metric("Gov Capacity 治理能力", f"{state['gov_capacity']:.2f}")

    # 群体信任水平条形显示
    st.markdown("#### Group-level Trust / 群体信任水平")
    for g, t in zip(GROUPS, state["trust"]):
        bar = "█" * int(t * 25)
        st.write(f"{g:<14} {t:.2f}  {bar}")

    st.markdown("---")

    # ========== 雷达图 ==========
    st.subheader(" 指标雷达图 (Radar Overview)")
    metrics = st.session_state.metrics
    labels = ["approval", "polarization", "dialogue", "info_integrity", "gov_capacity", "media_trust"]
    values = [metrics[k] for k in labels]

    min_val, max_val = min(values), max(values)
    scaled = [(v - min_val) / (max_val - min_val + 1e-6) for v in values]
    scaled += scaled[:1]

    num_vars = len(labels)
    angles = np.linspace(0, 2 * np.pi, num_vars, endpoint=False).tolist()
    angles += angles[:1]

    fig_radar, ax_radar = plt.subplots(figsize=(5, 5), subplot_kw=dict(polar=True))
    ax_radar.plot(angles, scaled, color="tab:blue", linewidth=2)
    ax_radar.fill(angles, scaled, color="tab:blue", alpha=0.25)
    ax_radar.set_xticks(angles[:-1])
    ax_radar.set_xticklabels(labels, fontsize=8)
    ax_radar.set_yticks([])
    ax_radar.set_title("Social System Balance Radar", va="bottom", fontsize=10)
    st.pyplot(fig_radar)

    # # ========== 折线趋势图 ==========
    # st.subheader(" 指标趋势 (Indicator Trends)")
    # hist_df = pd.DataFrame(st.session_state.history)
    # fig_line, ax = plt.subplots(figsize=(6, 4))
    # for col in hist_df.columns:
    #     ax.plot(hist_df.index, hist_df[col], label=col)
    # ax.set_xlabel("Decision Step")
    # ax.set_ylabel("Value")
    # ax.set_title("Evolution of Social Metrics")
    # ax.legend(fontsize=7, loc="upper right")
    # ax.grid(alpha=0.3)
    # st.pyplot(fig_line)


    # # ========== 雷达图 ==========
    # st.subheader("Radar Overview")
    # metrics = st.session_state.metrics
    # labels = list(metrics.keys())
    # values = list(metrics.values())

    # # 归一化到 0-1 范围，避免比例失真
    # min_val = min(values)
    # max_val = max(values)
    # if max_val - min_val == 0:
    #     scaled = [0.5 for _ in values]
    # else:
    #     scaled = [(v - min_val) / (max_val - min_val) for v in values]

    # # 构建雷达图
    # num_vars = len(labels)
    # angles = np.linspace(0, 2 * np.pi, num_vars, endpoint=False).tolist()
    # scaled += scaled[:1]
    # angles += angles[:1]

    # fig_radar, ax_radar = plt.subplots(figsize=(5, 5), subplot_kw=dict(polar=True))
    # ax_radar.plot(angles, scaled, color="tab:blue", linewidth=2)
    # ax_radar.fill(angles, scaled, color="tab:blue", alpha=0.25)
    # ax_radar.set_xticks(angles[:-1])
    # ax_radar.set_xticklabels(labels, fontsize=8)
    # ax_radar.set_yticks([])
    # ax_radar.set_title("Social System Balance Radar", va="bottom", fontsize=10)
    # st.pyplot(fig_radar)

    # ========== 折线趋势图 ==========

    st.write("Debug trust sample:", st.session_state.metrics["trust"])
    st.write("Trust history length:", len(st.session_state.trust_history))
    st.subheader(" Indicator Trends")
    hist_df = pd.DataFrame(st.session_state.history)
    fig_line, ax = plt.subplots(figsize=(6, 4))
    for col in hist_df.columns:
        ax.plot(hist_df.index, hist_df[col], label=col)
    ax.set_xlabel("Decision Step")
    ax.set_ylabel("Value")
    ax.set_title("Evolution of Social Metrics")
    ax.legend(fontsize=7, loc="upper right")
    ax.grid(alpha=0.3)
    st.pyplot(fig_line)


    # ========== 群体信任趋势图 ==========
    st.subheader("群体信任趋势 (Group-level Trust Trends)")
    if len(st.session_state.trust_history) > 1:
        trust_df = pd.DataFrame(
            st.session_state.trust_history,
            columns=["Workers 工人", "Middle 中产", "Youth 青年", "Elderly 长者", "Elites 精英", "Immigrants 移民"]
        )
        fig_trust, ax_t = plt.subplots(figsize=(6, 4))
        for col in trust_df.columns:
            ax_t.plot(trust_df.index, trust_df[col], label=col)
        ax_t.set_xlabel("Decision Step")
        ax_t.set_ylabel("Trust Level")
        ax_t.set_ylim(0, 1)
        ax_t.set_title("Group-level Trust Evolution")
        ax_t.legend(fontsize=7, loc="lower right")
        ax_t.grid(alpha=0.3)
        st.pyplot(fig_trust)
    else:
        st.info("No trust history yet.")

