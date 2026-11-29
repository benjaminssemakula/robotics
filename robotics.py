"""
Robotic Arm Building Game  (Streamlit)

Run with:
    pip install streamlit plotly
    streamlit run robotic_arm_game.py

Needs Streamlit 1.39+ (st.fragment for the countdown, container keys for page animations).
"""

import math
import random
import time

import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Robotic Arm Building Game", page_icon="🦾", layout="centered")

# ----------------------------------------------------------------------------
# Styling
# ----------------------------------------------------------------------------
st.markdown(
    """
    <style>
    /* ---------- keyframes ---------- */
    @keyframes bgShift { 0%{background-position:0% 50%} 50%{background-position:100% 50%} 100%{background-position:0% 50%} }
    @keyframes floatY  { 0%,100%{transform:translateY(0)} 50%{transform:translateY(-14px)} }
    @keyframes glow    { 0%,100%{text-shadow:0 0 12px #4cc9f0,0 0 28px #4361ee} 50%{text-shadow:0 0 22px #4cc9f0,0 0 50px #7209b7} }
    @keyframes swing   { 0%,100%{transform:rotate(-14deg)} 50%{transform:rotate(14deg)} }
    @keyframes pageIn  { from{opacity:0; transform:translateY(26px) scale(.98)} to{opacity:1; transform:none} }
    @keyframes pop     { 0%{transform:scale(.3); opacity:0} 60%{transform:scale(1.15); opacity:1} 100%{transform:scale(1)} }
    @keyframes shake   { 0%,100%{transform:translateX(0)} 20%{transform:translateX(-12px)} 40%{transform:translateX(12px)} 60%{transform:translateX(-8px)} 80%{transform:translateX(8px)} }
    @keyframes pulseLow{ 0%,100%{transform:scale(1); color:#ff4d6d} 50%{transform:scale(1.12); color:#ff9aab} }
    @keyframes blink   { 0%,100%{opacity:1} 50%{opacity:.35} }

    /* ---------- base ---------- */
    .stApp {
        background: linear-gradient(-45deg, #0b1220, #1b2a41, #14213d, #0b1220);
        background-size: 400% 400%;
        animation: bgShift 18s ease infinite;
    }
    /* each page lives in a container with its own key, so this plays on every page change */
    [class*="st-key-page-"] { animation: pageIn .6s ease-out both; }

    /* ---------- home ---------- */
    .game-title {
        text-align: center; font-size: 3.2rem; font-weight: 800; color: #f5f7fa;
        margin-top: 14vh; line-height: 1.15;
        animation: floatY 3.5s ease-in-out infinite, glow 3s ease-in-out infinite;
    }
    .arm-icon { display: inline-block; transform-origin: 20% 80%; animation: swing 2.2s ease-in-out infinite; }
    .game-sub { text-align: center; color: #8fa3bf; margin-bottom: 2rem; font-size: 1.1rem; }
    .page-head { text-align: center; color: #f5f7fa; font-size: 2rem; font-weight: 700; margin-bottom: 1rem; }

    /* ---------- timer ---------- */
    .timer-box {
        text-align: center; font-size: 4rem; font-weight: 800; color: #4cc9f0;
        font-family: monospace; padding: .2rem 0;
    }
    .timer-box.paused { color: #f9c74f; animation: blink 1.2s ease-in-out infinite; }
    .timer-box.low   { animation: pulseLow 1s ease-in-out infinite; }
    .timesup {
        text-align: center; font-size: 3.4rem; font-weight: 900; color: #ff4d6d;
        background: rgba(255, 77, 109, .12); border: 2px solid #ff4d6d;
        border-radius: 16px; padding: 1rem; margin: .5rem 0;
        animation: pop .6s ease-out, shake .5s ease-in-out .6s 3;
    }

    /* ---------- buttons ---------- */
    div.stButton > button {
        width: 100%; font-size: 1.15rem; padding: .6rem 0;
        transition: transform .18s ease, box-shadow .18s ease, background .18s ease;
    }
    div.stButton > button:hover:not(:disabled) {
        transform: translateY(-3px) scale(1.03);
        box-shadow: 0 8px 22px rgba(76, 201, 240, .35);
    }
    div.stButton > button:active:not(:disabled) { transform: scale(.96); }
    label, .stRadio label, .stSlider label, .stNumberInput label { color: #dbe4f0 !important; }

    /* respect people who turn animations off in their OS */
    @media (prefers-reduced-motion: reduce) { * { animation: none !important; transition: none !important; } }
    </style>
    """,
    unsafe_allow_html=True,
)

# ----------------------------------------------------------------------------
# State
# ----------------------------------------------------------------------------
DEFAULTS = {
    "page": "home",          # home -> setup -> game
    "difficulty": "Easy",
    "minutes": 1,
    "seconds": 0,
    "num_blocks": 6,
    "seed": 0,
    "total": 60.0,           # chosen time limit in seconds
    "remaining": 60.0,
    "end_ts": 0.0,
    "status": "running",     # running | paused | finished
}
for key, value in DEFAULTS.items():
    st.session_state.setdefault(key, value)

ss = st.session_state


def go_to(page: str):
    ss.page = page


def start_game():
    ss.total = float(ss.minutes * 60 + ss.seconds)
    ss.remaining = ss.total
    ss.end_ts = time.time() + ss.total
    ss.status = "running"
    ss.seed = random.randint(0, 10_000_000)
    ss.page = "game"


def pause_or_resume():
    if ss.status == "running":
        ss.remaining = max(0.0, ss.end_ts - time.time())
        ss.status = "paused"
    elif ss.status == "paused":
        ss.end_ts = time.time() + ss.remaining
        ss.status = "running"


def reset_timer():
    ss.remaining = ss.total
    ss.end_ts = time.time() + ss.total
    ss.status = "running"


# ----------------------------------------------------------------------------
# Block structure + 3D figure
# ----------------------------------------------------------------------------
PALETTE = ["#ef476f", "#ffd166", "#06d6a0", "#118ab2", "#9b5de5",
           "#f15bb5", "#fb8500", "#8ecae6", "#b7e4c7"]
HARD_SHADES = ["#5c6b80", "#62718a", "#586579", "#677790", "#556176",
               "#6a7a94", "#5e6d84", "#607089", "#57647a"]
MAX_HEIGHT = {"Easy": 1, "Medium": 2, "Hard": 4}  # highest z layer allowed

# vertex / triangle layout of a unit cube (plotly's standard cube mesh)
CX = [0, 0, 1, 1, 0, 0, 1, 1]
CY = [0, 1, 1, 0, 0, 1, 1, 0]
CZ = [0, 0, 0, 0, 1, 1, 1, 1]
CI = [7, 0, 0, 0, 4, 4, 6, 6, 4, 0, 3, 2]
CJ = [3, 4, 1, 2, 5, 6, 5, 2, 0, 1, 6, 3]
CK = [0, 7, 2, 3, 6, 7, 1, 1, 5, 5, 7, 6]
EDGES = [(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6),
         (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7)]
DIRS = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]


def build_structure(n: int, difficulty: str, seed: int):
    """Grow a connected structure of n blocks. Harder = taller and more 3D."""
    rng = random.Random(seed)
    max_z = MAX_HEIGHT[difficulty]
    blocks = [(0, 0, 0)]
    taken = {(0, 0, 0)}
    while len(blocks) < n:
        base = rng.choice(blocks)
        options = []
        for dx, dy, dz in DIRS:
            p = (base[0] + dx, base[1] + dy, base[2] + dz)
            if p in taken or not (0 <= p[2] <= max_z):
                continue
            weight = 3 if (difficulty == "Hard" and p[2] > 0) else 1
            options += [p] * weight
        if not options:
            continue
        p = rng.choice(options)
        blocks.append(p)
        taken.add(p)
    return blocks


def build_figure(blocks, difficulty: str):
    colors = HARD_SHADES if difficulty == "Hard" else PALETTE
    fig = go.Figure()
    ex, ey, ez = [], [], []

    for idx, (bx, by, bz) in enumerate(blocks):
        xs = [bx + v for v in CX]
        ys = [by + v for v in CY]
        zs = [bz + v for v in CZ]
        fig.add_trace(
            go.Mesh3d(
                x=xs, y=ys, z=zs, i=CI, j=CJ, k=CK,
                color=colors[idx % len(colors)], opacity=1.0, flatshading=True,
                lighting=dict(ambient=0.55, diffuse=0.8, specular=0.2),
                hoverinfo="skip", showlegend=False,
            )
        )
        for a, b in EDGES:
            ex += [xs[a], xs[b], None]
            ey += [ys[a], ys[b], None]
            ez += [zs[a], zs[b], None]

    fig.add_trace(
        go.Scatter3d(x=ex, y=ey, z=ez, mode="lines",
                     line=dict(color="#0b1220", width=4),
                     hoverinfo="skip", showlegend=False)
    )

    hidden = dict(visible=False)
    fig.update_layout(
        scene=dict(
            xaxis=hidden, yaxis=hidden, zaxis=hidden,
            aspectmode="data",
            camera=dict(eye=dict(x=1.7, y=1.7, z=1.2)),
            bgcolor="rgba(0,0,0,0)",
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=0, r=0, t=0, b=0),
        height=480,
        uirevision="keep-camera",   # keeps the user's rotation between reruns
    )
    return fig


# ----------------------------------------------------------------------------
# Timer (fragment: only this part reruns every second, so the 3D view
# is not redrawn and the camera angle is never reset)
# ----------------------------------------------------------------------------
@st.fragment(run_every=1)
def timer_panel():
    if ss.status == "running":
        ss.remaining = max(0.0, ss.end_ts - time.time())
        if ss.remaining <= 0:
            ss.status = "finished"

    secs = math.ceil(ss.remaining)
    clock = f"{secs // 60:02d}:{secs % 60:02d}"

    if ss.status == "finished":
        st.markdown('<div class="timesup">⏰ TIME\'S UP!</div>', unsafe_allow_html=True)
        st.markdown('<div class="timer-box">00:00</div>', unsafe_allow_html=True)
    else:
        cls = "timer-box"
        if ss.status == "paused":
            cls += " paused"
        elif secs <= 10:
            cls += " low"
        st.markdown(f'<div class="{cls}">{clock}</div>', unsafe_allow_html=True)
        if ss.status == "paused":
            st.markdown("<div style='text-align:center;color:#f9c74f'>⏸ Paused</div>",
                        unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    c1.button(
        "▶ Resume" if ss.status == "paused" else "⏸ Pause",
        on_click=pause_or_resume,
        disabled=(ss.status == "finished"),
        key="pause_btn",
    )
    c2.button("🔄 Reset Time", on_click=reset_timer, key="reset_btn")


# ----------------------------------------------------------------------------
# Pages
# ----------------------------------------------------------------------------
def page_home():
    st.markdown('<div class="game-title"><span class="arm-icon">🦾</span> Robotic Arm<br>Building Game</div>',
                unsafe_allow_html=True)
    st.markdown('<div class="game-sub">Study the structure. Build it before time runs out.</div>',
                unsafe_allow_html=True)
    _, mid, _ = st.columns([1, 2, 1])
    with mid:
        st.button("▶ Play", on_click=go_to, args=("setup",), key="play_btn")


def page_setup():
    st.markdown('<div class="page-head">⚙️ Game Setup</div>', unsafe_allow_html=True)

    st.radio("Difficulty", ["Easy", "Medium", "Hard"], key="difficulty", horizontal=True)

    st.write("Time limit")
    c1, c2 = st.columns(2)
    c1.number_input("Minutes", min_value=0, max_value=59, step=1, key="minutes")
    c2.number_input("Seconds", min_value=0, max_value=59, step=1, key="seconds")

    st.slider("Number of blocks", min_value=4, max_value=9, key="num_blocks")

    no_time = (ss.minutes * 60 + ss.seconds) == 0
    if no_time:
        st.warning("Please set a time limit greater than 0.")

    st.button("Start Game with these settings", on_click=start_game,
              disabled=no_time, key="start_btn")
    st.button("← Back", on_click=go_to, args=("home",), key="back_home_btn")


def page_game():
    st.markdown('<div class="page-head">🧱 Memorize the Structure</div>', unsafe_allow_html=True)
    st.caption(
        f"Difficulty: {ss.difficulty}  •  Blocks: {ss.num_blocks}  •  "
        f"Time limit: {int(ss.total) // 60:02d}:{int(ss.total) % 60:02d}   |   "
        "Drag to rotate, scroll to zoom."
    )

    timer_panel()

    blocks = build_structure(ss.num_blocks, ss.difficulty, ss.seed)
    st.plotly_chart(build_figure(blocks, ss.difficulty), key="structure_chart")

    st.button("← Back to setup", on_click=go_to, args=("setup",), key="back_setup_btn")


with st.container(key=f"page-{ss.page}"):
    {"home": page_home, "setup": page_setup, "game": page_game}[ss.page]()
