import streamlit as st
import os
import time
from dotenv import load_dotenv
from openai import OpenAI
from foundersim.env import FounderSimEnv
from foundersim.state import TaskStatus, StartupPhase
from foundersim.grader import evaluate_episode
from baseline_agent import get_action_from_model

load_dotenv()
api_key = os.getenv("OPENAI_API_KEY")

st.set_page_config(page_title="FounderSim", layout="wide", page_icon="🚀")

# ── Session State ──
defaults = {
    "env": FounderSimEnv(),
    "obs": None,
    "done": False,
    "final_eval": None,
    "last_action": None,
    "last_info": None,
    "logs": [],
    "auto_running": False,
}
for key, val in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = val


# ── Helpers ──

def format_valuation(v):
    if v >= 1_000_000_000:
        return f"${v / 1_000_000_000:.2f}B"
    if v >= 1_000_000:
        return f"${v / 1_000_000:.1f}M"
    if v >= 1_000:
        return f"${v / 1_000:.0f}K"
    return f"${v:,.0f}"

def format_users(u):
    if u >= 1_000_000:
        return f"{u / 1_000_000:.1f}M"
    if u >= 1_000:
        return f"{u / 1_000:.1f}K"
    return str(u)

PHASE_DISPLAY = {
    StartupPhase.MVP: ("🧪 MVP Stage", "#6C63FF"),
    StartupPhase.GROWTH: ("🌱 Growth Stage", "#00C49A"),
    StartupPhase.SCALING: ("📈 Scaling Stage", "#FF6B35"),
    StartupPhase.HYPERGROWTH: ("🚀 Hypergrowth", "#FF2D55"),
}

def get_narrative(cs, phase):
    if cs.budget <= 0:
        return "💀 The startup has gone bankrupt."
    if cs.valuation >= 1_000_000_000:
        return "🦄 UNICORN STATUS ACHIEVED! You did it!"
    if phase == StartupPhase.HYPERGROWTH:
        return "🚀 Explosive growth! The world is watching."
    if phase == StartupPhase.SCALING:
        return "📈 Scaling fast. Infrastructure and hiring are critical."
    if cs.team_morale < 0.3:
        return "🔥 Team is on the verge of mass resignation."
    if cs.budget < 10000:
        return "🚨 Runway almost gone. Every decision is life or death."
    if cs.customer_satisfaction < 0.4:
        return "😡 Customers are furious. Churn is accelerating."
    if cs.users > 10000 and phase == StartupPhase.GROWTH:
        return "🌱 Traction is building. Users are spreading the word."
    if cs.product_progress >= 80:
        return "🛠 Product is mature. Time to monetize and scale."
    if cs.product_progress >= 40:
        return "📊 Solid progress. The startup is finding its groove."
    if cs.team_morale < 0.5:
        return "⚠️ Team morale is slipping. Watch for burnout."
    return "🏢 Operations stable. A good day to make bold moves."

def compute_health(cs):
    b = min(1.0, max(0.0, cs.budget / 100000.0))
    m = min(1.0, max(0.0, cs.team_morale))
    p = min(1.0, max(0.0, cs.product_progress / 100.0))
    u = min(1.0, max(0.0, cs.users / 100000.0))
    return round(b * 0.3 + m * 0.2 + p * 0.2 + u * 0.3, 2)

def get_final_narrative(outcome, score):
    msgs = {
        "unicorn": "🦄 Startup reached unicorn status! Legendary leadership.",
        "bankrupt": "💀 Startup went bankrupt. The dream is over.",
        "reputation_collapse": "😡 Users abandoned the product. Brand destroyed.",
        "stalled": "🐌 The startup stagnated. No meaningful progress.",
        "survived": "🏢 Startup survived but didn't reach the moon.",
    }
    base = msgs.get(outcome, "Simulation ended.")
    if outcome == "survived" and score >= 0.7:
        base = "🌟 Strong performance! The startup is on a great trajectory."
    return base


# ── Actions ──

def start_simulation():
    mode_val = st.session_state.get("mode_select", "fixed")
    st.session_state.obs = st.session_state.env.reset(
        task_name=st.session_state.get("task_select", "easy"),
        seed=st.session_state.get("seed_input", 42),
        mode=mode_val,
    )
    st.session_state.done = False
    st.session_state.final_eval = None
    st.session_state.last_action = None
    st.session_state.last_info = None
    st.session_state.logs = ["▶ Simulation initialized."]
    st.session_state.auto_running = False

def execute_step():
    if st.session_state.done or st.session_state.obs is None:
        return

    env = st.session_state.env
    state = env.state()
    day = state.current_day

    client = OpenAI(api_key=api_key)
    action = get_action_from_model(client, st.session_state.obs)
    st.session_state.last_action = action

    label = action.action_type.value.replace("_", " ").title()
    log = f"Day {day}: AI → {label}"
    if action.target_id:
        log += f" ({action.target_id})"
    st.session_state.logs.append(log)

    obs, reward, done, info = env.step(action)
    st.session_state.obs = obs
    st.session_state.done = done
    st.session_state.last_info = info

    new_state = env.state()
    cs = new_state.company_state

    # Story-driven milestone logs
    if cs.users >= 10000 and not any("10,000 users" in l for l in st.session_state.logs):
        st.session_state.logs.append(f"Day {day}: 🎉 Startup reached 10,000 users!")
    if cs.users >= 100000 and not any("100,000 users" in l for l in st.session_state.logs):
        st.session_state.logs.append(f"Day {day}: 🚀 100,000 users! Growth is explosive.")
    if cs.valuation >= 10_000_000 and not any("$10M" in l for l in st.session_state.logs):
        st.session_state.logs.append(f"Day {day}: 💰 Valuation crossed $10M!")
    if cs.valuation >= 100_000_000 and not any("$100M" in l for l in st.session_state.logs):
        st.session_state.logs.append(f"Day {day}: 🏆 $100M valuation! Investors are calling.")

    if info.get("event"):
        evt_label = info["event"].replace("_", " ").title()
        st.session_state.logs.append(f"Day {day}: ⚡ {evt_label}")

    if info.get("status") == "bankrupt":
        st.session_state.logs.append(f"Day {day}: 💀 BANKRUPTCY.")
    elif info.get("status") == "unicorn":
        st.session_state.logs.append(f"Day {day}: 🦄 UNICORN ACHIEVED!")
    elif info.get("status") in ("completed", "timeout"):
        st.session_state.logs.append(f"Day {day}: ✅ Simulation ended.")

    if done:
        st.session_state.final_eval = evaluate_episode(env.state())
        st.session_state.auto_running = False


# ── Sidebar ──
st.sidebar.header("⚙️ Controls")
st.sidebar.selectbox("Scenario", ["easy", "medium", "hard"], key="task_select")
st.sidebar.selectbox("Mode", ["fixed", "dynamic"], key="mode_select",
                      help="Fixed: runs for set days. Dynamic: runs until unicorn or bankruptcy.")
st.sidebar.number_input("Seed", value=42, step=1, key="seed_input")
st.sidebar.button("▶ Start", on_click=start_simulation, use_container_width=True)
st.sidebar.button("⏭ Next Step", on_click=execute_step,
                   disabled=st.session_state.done or st.session_state.obs is None,
                   use_container_width=True)
if st.session_state.obs is not None and not st.session_state.done:
    if st.sidebar.button("⏩ Auto-Run", use_container_width=True):
        st.session_state.auto_running = True
st.sidebar.button("🔄 Reset", on_click=start_simulation, use_container_width=True)


# ══════════════════════════════════════
# MAIN CONTENT
# ══════════════════════════════════════

state = st.session_state.env.state()

if state is None:
    st.markdown("## 🚀 FounderSim – Build a Unicorn or Go Bankrupt")
    st.info("Select a scenario and click **▶ Start** to begin the simulation.")
    st.stop()

cs = state.company_state
phase_label, phase_color = PHASE_DISPLAY.get(state.current_phase, ("❓ Unknown", "#888"))

# ── Header ──
h1, h2, h3 = st.columns([2, 1, 1])
with h1:
    days_display = f"Day {state.current_day}"
    if state.mode == "fixed":
        days_display += f" / {state.max_days}"
    st.markdown(f"## 📅 {days_display}")
    st.markdown(f"*{get_narrative(cs, state.current_phase)}*")
with h2:
    st.markdown(f"### {phase_label}")
    st.caption(f"Valuation: **{format_valuation(cs.valuation)}**")
with h3:
    health = compute_health(cs)
    st.metric("Startup Health", f"{int(health * 100)}%")
    st.progress(health)

# ── Alerts ──
alerts = []
if cs.budget < 10000:
    alerts.append("⚠️ **Critical: Funds nearly exhausted.**")
if cs.team_morale < 0.3:
    alerts.append("⚠️ **Critical: Team burnout imminent.**")
if cs.product_progress < 15 and state.current_day > 20:
    alerts.append("⚠️ **Execution stalled. Almost no product progress.**")
if cs.customer_satisfaction < 0.35:
    alerts.append("⚠️ **Customer satisfaction dangerously low.**")
if cs.growth_rate <= 0 and cs.users > 100:
    alerts.append("⚠️ **Growth has flatlined. Users are not increasing.**")
for a in alerts:
    st.warning(a)

st.divider()

# ── Key Metrics ──
c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("💰 Budget", f"${cs.budget:,.0f}")
c2.metric("🔥 Burn Rate", f"${cs.burn_rate:,.0f}/day")
c3.metric("📊 Revenue", f"${cs.revenue:,.0f}")
c4.metric("🏷 Valuation", format_valuation(cs.valuation))
c5.metric("👤 Users", format_users(cs.users))
c6.metric("📈 Growth", f"{cs.growth_rate:.2%}")

c7, c8, c9 = st.columns(3)
c7.metric("🛠 Product", f"{cs.product_progress:.0f}%")
c8.metric("😊 Satisfaction", f"{cs.customer_satisfaction:.0%}")
c9.metric("💪 Morale", f"{cs.team_morale:.0%}")

# ── Action Feed ──
if st.session_state.last_action:
    act = st.session_state.last_action
    feed = f"🤖 **AI Decision:** {act.action_type.value.replace('_', ' ').title()}"
    if act.target_id:
        feed += f"  ·  Target: `{act.target_id}`"
    info = st.session_state.last_info
    if info and info.get("event"):
        feed += f"  ·  ⚡ Event: `{info['event']}`"
    if info:
        feed += f"  ·  Phase: `{info.get('phase', '?')}`"
    st.info(feed)

st.divider()

# ── Team + Tasks ──
team_col, task_col = st.columns(2)

with team_col:
    st.subheader("👥 Team")
    if not state.team_members:
        st.caption("No employees.")
    for eid, emp in state.team_members.items():
        icon = "🟢" if emp.availability == "available" else "🔴"
        st.markdown(f"{icon} **{emp.name}** · {emp.role.upper()} · Skill: {emp.skill_level}")
        wl = min(1.0, max(0.0, emp.current_workload))
        st.progress(wl, text=f"Workload: {emp.current_workload:.0%}")

with task_col:
    st.subheader("📋 Tasks")
    if not state.tasks:
        st.caption("No active tasks.")
    for tid, task in state.tasks.items():
        badge = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢"}.get(task.priority.value, "⚪")
        icon = {"completed": "✅", "in_progress": "🔄", "blocked": "🚫", "pending": "⏳"}.get(task.status.value, "❓")
        dl = f"Day {task.deadline}" if task.deadline else "None"
        overdue = ""
        if task.deadline and state.current_day > task.deadline and task.status != TaskStatus.COMPLETED:
            overdue = " · **OVERDUE**"
        st.markdown(f"{icon} **{task.name}** {badge} {task.priority.value.upper()}{overdue}")
        st.caption(f"Deadline: {dl} · Assigned: {task.assigned_to or 'Unassigned'}")

st.divider()

# ── Events + Logs ──
evt_col, log_col = st.columns([1, 2])

with evt_col:
    st.subheader("⚡ Recent Events")
    recent = list(state.events.values())[-5:]
    if recent:
        for evt in reversed(recent):
            sev = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢"}.get(evt.severity.value, "⚪")
            st.markdown(f"{sev} **{evt.type.replace('_', ' ').title()}**")
            st.caption(evt.description)
    else:
        st.caption("No events. Smooth sailing.")

with log_col:
    st.subheader("📜 Mission Log")
    log_box = st.container(height=300)
    with log_box:
        for entry in st.session_state.logs:
            st.text(entry)


# ── Final Score Screen ──
if st.session_state.final_eval:
    st.divider()
    ev = st.session_state.final_eval
    score = ev["final_score"]
    outcome = ev["outcome"]
    bd = ev["breakdown"]
    stats = ev["stats"]

    # Outcome banner
    if outcome == "unicorn":
        st.balloons()
        st.success(f"## 🦄 UNICORN! Valuation: {format_valuation(stats['valuation'])}")
    elif outcome == "bankrupt":
        st.error("## 💀 BANKRUPT. The startup has failed.")
    else:
        st.warning(f"## 🏁 Simulation Over — {outcome.replace('_', ' ').title()}")

    st.markdown(f"### {get_final_narrative(outcome, score)}")

    # Score row
    s1, s2, s3, s4, s5 = st.columns(5)
    s1.metric("🎯 Final Score", f"{score:.2f}")
    s2.metric("📈 Business", f"{bd['business']:.2f}")
    s3.metric("💰 Finance", f"{bd['finance']:.2f}")
    s4.metric("👥 Team", f"{bd['team']:.2f}")
    s5.metric("⚙️ Execution", f"{bd['execution']:.2f}")
    st.progress(min(1.0, max(0.0, score)))

    # Final stats
    st.markdown("---")
    f1, f2, f3, f4 = st.columns(4)
    f1.metric("Final Valuation", format_valuation(stats["valuation"]))
    f2.metric("Total Users", format_users(stats["users"]))
    f3.metric("Total Revenue", f"${stats['revenue']:,.0f}")
    f4.metric("Days Survived", stats["days"])


# ── Auto-Run Loop ──
if st.session_state.auto_running and not st.session_state.done:
    time.sleep(0.6)
    execute_step()
    st.rerun()
