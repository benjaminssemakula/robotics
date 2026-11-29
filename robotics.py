"""
Robotic Arm Building Game  (Streamlit, retro arcade theme)

Run with:
    pip install -r requirements.txt
    streamlit run robotic_arm_game.py

Needs Streamlit 1.39+ (st.fragment for the countdown, container keys for page animations).
"""

import math
import random
import time

import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Robotic Arm Building Game",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# ----------------------------------------------------------------------------
# Retro arcade styling
# ----------------------------------------------------------------------------
CSS = """
@import url('https://fonts.googleapis.com/css2?family=Press+Start+2P&family=VT323&display=swap');

:root {
    --pink: #ff2e97; --cyan: #00f0ff; --yellow: #ffe600; --green: #39ff14;
    --purple: #b967ff; --bg: #0a0620; --panel: #120a2e; --deep: #4a1d96;
}

/* ---------- keyframes ---------- */
@keyframes gridMove { from { background-position: 0 0; } to { background-position: 0 60px; } }
@keyframes floatY   { 0%,100% { transform: translateY(0); } 50% { transform: translateY(-10px); } }
@keyframes flicker  { 0%,18%,22%,62%,66%,100% { opacity: 1; } 20%,64% { opacity: .55; } }
@keyframes blink    { 0%,49% { opacity: 1; } 50%,100% { opacity: 0; } }
@keyframes softBlink{ 0%,100% { opacity: 1; } 50% { opacity: .3; } }
@keyframes pageIn   { from { opacity: 0; transform: translateY(26px) scale(.98); } to { opacity: 1; transform: none; } }
@keyframes pop      { 0% { transform: scale(.3); opacity: 0; } 60% { transform: scale(1.15); opacity: 1; } 100% { transform: scale(1); } }
@keyframes shake    { 0%,100% { transform: translateX(0); } 20% { transform: translateX(-12px); } 40% { transform: translateX(12px); } 60% { transform: translateX(-8px); } 80% { transform: translateX(8px); } }
@keyframes pulseLow { 0%,100% { transform: scale(1); color: var(--pink); } 50% { transform: scale(1.1); color: #ff9aab; } }
@keyframes btnPulse { 0%,100% { box-shadow: 6px 6px 0 var(--deep), 0 0 0 rgba(255,46,151,0); } 50% { box-shadow: 6px 6px 0 var(--deep), 0 0 28px var(--pink); } }
@keyframes swingA   { from { transform: rotate(-8deg); }  to { transform: rotate(10deg); } }
@keyframes swingB   { from { transform: rotate(-14deg); } to { transform: rotate(16deg); } }
@keyframes swingC   { from { transform: rotate(-12deg); } to { transform: rotate(12deg); } }

/* ---------- page shell ---------- */
.stApp { background: linear-gradient(180deg, #05010f 0%, #140a35 55%, #2a0e4a 100%); }
[data-testid="stAppViewContainer"], [data-testid="stMain"] { background: transparent; }
[data-testid="stHeader"] { background: transparent; }
#MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"] { visibility: hidden; }
.block-container { position: relative; z-index: 2; max-width: 760px; padding-top: 1.5rem; }

/* scrolling synthwave floor */
.stApp::before {
    content: ""; position: fixed; left: -60%; right: -60%; bottom: 0; height: 52vh; z-index: 0;
    background-image:
        linear-gradient(var(--pink) 2px, transparent 2px),
        linear-gradient(90deg, var(--pink) 2px, transparent 2px);
    background-size: 60px 60px;
    transform: perspective(380px) rotateX(62deg); transform-origin: center bottom;
    -webkit-mask-image: linear-gradient(to top, #000 10%, transparent 95%);
    mask-image: linear-gradient(to top, #000 10%, transparent 95%);
    opacity: .5; pointer-events: none; animation: gridMove 1.6s linear infinite;
}
/* CRT scanlines + vignette */
.stApp::after {
    content: ""; position: fixed; inset: 0; z-index: 9999; pointer-events: none;
    background: repeating-linear-gradient(to bottom, rgba(0,0,0,.22) 0, rgba(0,0,0,.22) 1px, transparent 1px, transparent 3px);
    box-shadow: inset 0 0 140px rgba(0,0,0,.85);
}

/* fonts */
.stApp p, .stApp label, .stApp li, .stApp input { font-family: 'VT323', monospace; font-size: 1.35rem; color: #e8f7ff; }

/* each page sits in a keyed container, so this plays on every page change */
[class*="st-key-page-"] { animation: pageIn .6s ease-out both; }
[class*="st-key-page-setup"], [class*="st-key-page-game"] {
    background: rgba(10, 6, 32, .84); border: 4px solid var(--cyan); padding: 1.4rem 1.6rem;
    box-shadow: 0 0 0 4px var(--bg), 0 0 0 8px var(--pink), 0 0 36px rgba(0,240,255,.35);
}

/* ---------- welcome screen ---------- */
.hud { display: flex; justify-content: space-between; font-family: 'Press Start 2P', monospace; font-size: .6rem; color: var(--yellow); margin-bottom: 1.2rem; text-shadow: 2px 2px 0 var(--deep); }
.hero { position: relative; isolation: isolate; text-align: center; padding-top: 1rem; }
.sun {
    position: absolute; left: 50%; top: 10px; width: min(380px, 78vw); aspect-ratio: 1; transform: translateX(-50%);
    border-radius: 50%; background: linear-gradient(#ffe600 10%, #ff2e97 72%); opacity: .5; z-index: -1;
    -webkit-mask-image: repeating-linear-gradient(to bottom, #000 0 14px, transparent 14px 19px);
    mask-image: repeating-linear-gradient(to bottom, #000 0 14px, transparent 14px 19px);
}
.arm { width: min(260px, 62vw); display: block; margin: 0 auto .6rem; filter: drop-shadow(0 0 10px var(--cyan)); animation: floatY 3.6s ease-in-out infinite; }
.a1 { transform-origin: 110px 114px; animation: swingA 3s steps(12) infinite alternate; }
.a2 { transform-origin: 104px 53px;  animation: swingB 3s steps(12) infinite alternate; }
.a3 { transform-origin: 166px 53px;  animation: swingC 1.5s steps(4) infinite alternate; }
.game-title { font-family: 'Press Start 2P', monospace; line-height: 1.5; margin: .4rem 0 1rem; }
.game-title span { display: block; font-size: clamp(1.1rem, 4.6vw, 2.2rem); }
.game-title .t1 { color: var(--cyan); text-shadow: 3px 3px 0 var(--pink), 6px 6px 0 var(--deep), 0 0 24px var(--cyan); animation: flicker 5s linear infinite; }
.game-title .t2 { color: var(--yellow); text-shadow: 3px 3px 0 var(--pink), 6px 6px 0 var(--deep), 0 0 24px var(--yellow); }
.game-sub { font-family: 'VT323', monospace; font-size: 1.7rem; color: #c9b8ff; margin-bottom: 1.6rem; }
.press { text-align: center; font-family: 'Press Start 2P', monospace; font-size: .7rem; color: var(--green); margin-top: 1.4rem; animation: blink 1.1s steps(1) infinite; }
.credit { text-align: center; font-family: 'VT323', monospace; font-size: 1.2rem; color: #7d6bb5; margin-top: 2.2rem; }

/* ---------- headings and labels ---------- */
.page-head { text-align: center; font-family: 'Press Start 2P', monospace; font-size: clamp(.95rem, 3.4vw, 1.5rem); color: var(--yellow); text-shadow: 3px 3px 0 var(--pink); margin-bottom: 1.2rem; }
.sec { font-family: 'Press Start 2P', monospace; font-size: .75rem; color: var(--cyan); margin: 1.1rem 0 .5rem; text-shadow: 2px 2px 0 var(--deep); }
.hud-line { display: flex; flex-wrap: wrap; justify-content: space-between; gap: .4rem; font-family: 'Press Start 2P', monospace; font-size: .6rem; color: var(--green); margin-bottom: .3rem; }
.tip { font-family: 'VT323', monospace; font-size: 1.25rem; color: #8f7fc4; margin-bottom: .6rem; }

/* ---------- timer ---------- */
.timer-box { text-align: center; font-family: 'Press Start 2P', monospace; font-size: clamp(2rem, 9vw, 3.6rem); color: var(--cyan); text-shadow: 4px 4px 0 var(--deep), 0 0 22px var(--cyan); padding: .6rem 0; }
.timer-box.paused { color: var(--yellow); text-shadow: 4px 4px 0 var(--deep), 0 0 22px var(--yellow); animation: softBlink 1.2s ease-in-out infinite; }
.timer-box.low { animation: pulseLow 1s ease-in-out infinite; }
.paused-tag { text-align: center; font-family: 'Press Start 2P', monospace; font-size: .7rem; color: var(--yellow); margin-bottom: .6rem; }
.timesup {
    text-align: center; font-family: 'Press Start 2P', monospace; font-size: clamp(1.4rem, 6vw, 2.6rem); color: var(--pink);
    background: rgba(255,46,151,.12); border: 4px solid var(--pink); padding: 1.1rem .6rem; margin: .5rem 0;
    text-shadow: 3px 3px 0 var(--deep), 0 0 20px var(--pink); box-shadow: 0 0 30px rgba(255,46,151,.5);
    animation: pop .6s ease-out, shake .5s ease-in-out .6s 3;
}
.timesup small { display: block; font-size: .5em; color: var(--yellow); margin-top: .8rem; animation: blink 1s steps(1) infinite; }

/* ---------- buttons ---------- */
.stButton button {
    background: var(--pink); border: 4px solid #fff; border-radius: 0; padding: .85rem .5rem; width: 100%;
    box-shadow: 6px 6px 0 var(--deep); transition: transform .12s ease, box-shadow .12s ease, background .12s ease;
}
.stButton button p { font-family: 'Press Start 2P', monospace; font-size: .8rem; color: var(--bg); margin: 0; }
.stButton button:hover:not(:disabled) { background: var(--yellow); border-color: #fff; transform: translate(-2px, -2px); box-shadow: 8px 8px 0 var(--deep), 0 0 24px var(--yellow); }
.stButton button:hover:not(:disabled) p { color: var(--bg); }
.stButton button:active:not(:disabled) { transform: translate(4px, 4px); box-shadow: 2px 2px 0 var(--deep); }
.stButton button:disabled { opacity: .4; filter: grayscale(.8); }
.st-key-play_btn button { padding: 1.2rem .5rem; animation: btnPulse 1.4s ease-in-out infinite; }
.st-key-play_btn button p { font-size: 1.15rem; }
.st-key-back_home_btn button, .st-key-back_setup_btn button { background: transparent; border-color: var(--cyan); box-shadow: 4px 4px 0 var(--deep); }
.st-key-back_home_btn button p, .st-key-back_setup_btn button p { color: var(--cyan); }
.st-key-back_home_btn button:hover:not(:disabled), .st-key-back_setup_btn button:hover:not(:disabled) { background: var(--cyan); }
.st-key-pause_btn button { background: var(--yellow); }
.st-key-reset_btn button { background: var(--cyan); }

/* ---------- inputs ---------- */
div[role="radiogroup"] { gap: .6rem; }
div[role="radiogroup"] label { background: var(--panel); border: 3px solid #6b5b95; padding: .55rem 1.1rem; cursor: pointer; transition: all .15s ease; }
div[role="radiogroup"] label > div:first-child { display: none; }
div[role="radiogroup"] label p { font-family: 'Press Start 2P', monospace; font-size: .75rem; }
div[role="radiogroup"] label:hover { border-color: var(--cyan); }
div[role="radiogroup"] label:has(input:checked) { border-color: var(--yellow); background: #2a1458; box-shadow: 4px 4px 0 var(--pink), 0 0 16px rgba(255,230,0,.5); }
div[role="radiogroup"] label:has(input:checked) p { color: var(--yellow); }
div[data-baseweb="input"], div[data-baseweb="base-input"] { background: var(--panel); border-radius: 0; }
div[data-baseweb="input"] { border: 3px solid var(--cyan); }
.stNumberInput input { font-family: 'Press Start 2P', monospace; font-size: 1rem; color: var(--yellow); }
.stNumberInput button { border-radius: 0; background: var(--deep); }
[data-testid="stSliderThumbValue"] { font-family: 'Press Start 2P', monospace; font-size: .8rem; color: var(--yellow); }
div[data-baseweb="slider"] [role="slider"] { border-radius: 0; box-shadow: 0 0 12px var(--pink); }
[data-testid="stAlert"] { border-radius: 0; border: 3px solid var(--yellow); background: rgba(255,230,0,.08); }

/* 3D view frame */
.stPlotlyChart { border: 3px solid var(--pink); background: rgba(0,0,0,.35); box-shadow: 0 0 22px rgba(255,46,151,.4); }

/* ---------- warp transition (the suck-in) ---------- */
@keyframes vortexSpin { from { transform: rotate(0deg) scale(1.1); opacity: .2; } 25% { opacity: .6; } to { transform: rotate(900deg) scale(.12); opacity: .9; } }
@keyframes ringIn { 0% { transform: scale(4.5) rotate(0deg); opacity: 0; } 15% { opacity: 1; } 100% { transform: scale(0) rotate(180deg); opacity: 0; } }
@keyframes suck { 0% { transform: translateX(75vmax) scaleX(1); opacity: 0; } 15% { opacity: 1; } 100% { transform: translateX(0) scaleX(.1); opacity: 0; } }
@keyframes textSuck { 0%,18% { transform: translate(-50%,-50%) scale(1) rotate(0deg); opacity: 1; } 100% { transform: translate(-50%,-50%) scale(0) rotate(720deg); opacity: 0; } }
@keyframes load { to { width: 100%; } }
@keyframes flash { 0%,62% { opacity: 0; background: #fff; } 78% { opacity: 1; background: #fff; } 100% { opacity: 1; background: #0a0620; } }
.warp { position: fixed; inset: 0; z-index: 9998; overflow: hidden; background: radial-gradient(circle at center, #1a0b3d 0%, #05010f 75%); }
.warp-vortex {
    position: absolute; left: 50%; top: 50%; width: 170vmax; height: 170vmax; margin: -85vmax 0 0 -85vmax; border-radius: 50%;
    background: conic-gradient(from 0deg, #ff2e97, #05010f, #00f0ff, #05010f, #ffe600, #05010f, #b967ff, #05010f, #ff2e97);
    -webkit-mask-image: radial-gradient(circle, transparent 0, transparent 3%, #000 38%, transparent 70%);
    mask-image: radial-gradient(circle, transparent 0, transparent 3%, #000 38%, transparent 70%);
    animation: vortexSpin 2.6s ease-in forwards;
}
.warp-rings b { position: absolute; left: 50%; top: 50%; width: 60vmin; height: 60vmin; margin: -30vmin 0 0 -30vmin; border: 4px solid var(--c); box-shadow: 0 0 18px var(--c), inset 0 0 18px var(--c); opacity: 0; animation: ringIn 1.2s cubic-bezier(.5,0,1,1) infinite; }
.warp-rings b:nth-child(1) { --c: #ff2e97; animation-delay: 0s; }
.warp-rings b:nth-child(2) { --c: #00f0ff; animation-delay: .24s; }
.warp-rings b:nth-child(3) { --c: #ffe600; animation-delay: .48s; }
.warp-rings b:nth-child(4) { --c: #39ff14; animation-delay: .72s; }
.warp-rings b:nth-child(5) { --c: #b967ff; animation-delay: .96s; }
.star { position: absolute; left: 50%; top: 50%; width: 0; height: 0; transform: rotate(var(--a)); }
.star i { position: absolute; left: 0; top: -1px; width: 90px; height: 3px; opacity: 0; background: linear-gradient(270deg, transparent, var(--c)); box-shadow: 0 0 8px var(--c); animation: suck 1.1s var(--d) cubic-bezier(.55,0,1,.7) infinite; }
.warp-text { position: absolute; left: 50%; top: 50%; transform: translate(-50%,-50%); text-align: center; font-family: 'Press Start 2P', monospace; font-size: clamp(.9rem, 4vw, 1.7rem); line-height: 1.8; color: #fff; text-shadow: 0 0 14px var(--cyan), 3px 3px 0 var(--pink); animation: textSuck 2.6s cubic-bezier(.6,0,.9,.5) forwards; }
.warp-load { position: absolute; left: 50%; bottom: 12vh; width: min(420px, 72vw); transform: translateX(-50%); border: 3px solid #fff; padding: 4px; }
.warp-load::before { content: "LOADING..."; position: absolute; top: -1.9rem; left: 0; font-family: 'Press Start 2P', monospace; font-size: .65rem; color: #fff; }
.warp-load div { height: 14px; width: 0; background: repeating-linear-gradient(90deg, var(--green) 0 12px, transparent 12px 16px); animation: load 2.4s steps(20) forwards; }
.warp-flash { position: absolute; inset: 0; opacity: 0; animation: flash 2.6s linear forwards; }

/* respect people who turn animations off in their OS */
@media (prefers-reduced-motion: reduce) { * { animation: none !important; transition: none !important; } }
"""
st.markdown("<style>" + CSS + "</style>", unsafe_allow_html=True)

# ----------------------------------------------------------------------------
# State
# ----------------------------------------------------------------------------
DEFAULTS = {
    "page": "home",          # home -> warp -> setup -> game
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
PALETTE = ["#ff2e97", "#00f0ff", "#ffe600", "#39ff14", "#b967ff",
           "#ff7a00", "#05d9e8", "#ff6ec7", "#c6ff00"]
HARD_SHADES = ["#6b5b95", "#7566a0", "#625290", "#7a6aa6", "#5d4e8a",
               "#806fab", "#685898", "#7060a0", "#5a4b86"]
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
                lighting=dict(ambient=0.6, diffuse=0.8, specular=0.25),
                hoverinfo="skip", showlegend=False,
            )
        )
        for a, b in EDGES:
            ex += [xs[a], xs[b], None]
            ey += [ys[a], ys[b], None]
            ez += [zs[a], zs[b], None]

    fig.add_trace(
        go.Scatter3d(x=ex, y=ey, z=ez, mode="lines",
                     line=dict(color="#0a0620", width=4),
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
        st.markdown('<div class="timesup">TIME\'S UP!<small>GAME OVER</small></div>',
                    unsafe_allow_html=True)
        st.markdown('<div class="timer-box">00:00</div>', unsafe_allow_html=True)
    else:
        cls = "timer-box"
        if ss.status == "paused":
            cls += " paused"
        elif secs <= 10:
            cls += " low"
        st.markdown(f'<div class="{cls}">{clock}</div>', unsafe_allow_html=True)
        if ss.status == "paused":
            st.markdown('<div class="paused-tag">PAUSED</div>', unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    c1.button(
        "RESUME" if ss.status == "paused" else "PAUSE",
        on_click=pause_or_resume,
        disabled=(ss.status == "finished"),
        key="pause_btn",
    )
    c2.button("RESET TIME", on_click=reset_timer, key="reset_btn")


# ----------------------------------------------------------------------------
# Pages
# ----------------------------------------------------------------------------
# Pixel robot arm (inline SVG). No blank lines or indentation, so markdown leaves it alone.
ARM_SVG = (
    '<svg class="arm" viewBox="0 0 220 170" xmlns="http://www.w3.org/2000/svg" shape-rendering="crispEdges">'
    '<rect x="40" y="150" width="140" height="12" fill="#b967ff"/>'
    '<rect x="8" y="132" width="18" height="18" fill="#ffe600"/>'
    '<rect x="8" y="114" width="18" height="18" fill="#39ff14"/>'
    '<rect x="28" y="132" width="18" height="18" fill="#ff2e97"/>'
    '<rect x="82" y="134" width="56" height="16" fill="#ff2e97"/>'
    '<rect x="100" y="112" width="20" height="22" fill="#4a1d96"/>'
    '<g class="a1">'
    '<rect x="102" y="52" width="16" height="64" fill="#00f0ff"/>'
    '<rect x="98" y="108" width="24" height="12" fill="#ffe600"/>'
    '<rect x="98" y="46" width="24" height="14" fill="#ffe600"/>'
    '<g class="a2">'
    '<rect x="102" y="46" width="64" height="14" fill="#00f0ff"/>'
    '<rect x="160" y="42" width="12" height="22" fill="#ffe600"/>'
    '<g class="a3">'
    '<rect x="166" y="36" width="8" height="34" fill="#ff2e97"/>'
    '<rect x="174" y="36" width="18" height="6" fill="#ff2e97"/>'
    '<rect x="174" y="64" width="18" height="6" fill="#ff2e97"/>'
    '</g></g></g></svg>'
)


def page_home():
    st.markdown(
        '<div class="hud"><span>1UP 000000</span><span>CREDIT 01</span><span>HI 099999</span></div>'
        '<div class="hero"><div class="sun"></div>'
        + ARM_SVG +
        '<div class="game-title"><span class="t1">ROBOTIC ARM</span><span class="t2">BUILDING GAME</span></div>'
        '<div class="game-sub">Memorize it. Build it. Beat the clock.</div></div>',
        unsafe_allow_html=True,
    )
    _, mid, _ = st.columns([1, 2, 1])
    with mid:
        st.button("PLAY", on_click=go_to, args=("warp",), key="play_btn")
    st.markdown('<div class="press">PRESS PLAY TO START</div>'
                '<div class="credit">1 PLAYER  //  ROBO ARCADE 2026</div>',
                unsafe_allow_html=True)


def page_warp():
    """Full-screen tunnel animation that sucks the player in, then moves on to setup."""
    rng = random.Random(7)
    colors = ["#ff2e97", "#00f0ff", "#ffe600", "#39ff14", "#b967ff", "#ffffff"]
    stars = "".join(
        f'<div class="star" style="--a:{rng.uniform(0, 360):.1f}deg;--d:{rng.uniform(0, 1.0):.2f}s;'
        f'--c:{rng.choice(colors)}"><i></i></div>'
        for _ in range(80)
    )
    st.markdown(
        '<div class="warp">'
        '<div class="warp-vortex"></div>'
        '<div class="warp-rings"><b></b><b></b><b></b><b></b><b></b></div>'
        + stars +
        '<div class="warp-text">ENTERING<br>ROBO WORLD</div>'
        '<div class="warp-load"><div></div></div>'
        '<div class="warp-flash"></div>'
        '</div>',
        unsafe_allow_html=True,
    )
    time.sleep(2.6)          # let the animation play in the browser
    ss.page = "setup"
    st.rerun()


def page_setup():
    st.markdown('<div class="page-head">GAME SETUP</div>', unsafe_allow_html=True)

    st.markdown('<div class="sec">SELECT DIFFICULTY</div>', unsafe_allow_html=True)
    st.radio("Difficulty", ["Easy", "Medium", "Hard"], key="difficulty",
             horizontal=True, label_visibility="collapsed")

    st.markdown('<div class="sec">TIME LIMIT</div>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    c1.number_input("Minutes", min_value=0, max_value=59, step=1, key="minutes")
    c2.number_input("Seconds", min_value=0, max_value=59, step=1, key="seconds")

    st.markdown('<div class="sec">NUMBER OF BLOCKS</div>', unsafe_allow_html=True)
    st.slider("Number of blocks", min_value=4, max_value=9, key="num_blocks",
              label_visibility="collapsed")

    no_time = (ss.minutes * 60 + ss.seconds) == 0
    if no_time:
        st.warning("Please set a time limit greater than 0.")

    st.write("")
    st.button("START GAME", on_click=start_game, disabled=no_time, key="start_btn")
    st.button("BACK", on_click=go_to, args=("home",), key="back_home_btn")


def page_game():
    st.markdown('<div class="page-head">MEMORIZE THE STRUCTURE</div>', unsafe_allow_html=True)
    limit = f"{int(ss.total) // 60:02d}:{int(ss.total) % 60:02d}"
    st.markdown(
        f'<div class="hud-line"><span>LEVEL: {ss.difficulty.upper()}</span>'
        f'<span>BLOCKS: {ss.num_blocks}</span><span>LIMIT: {limit}</span></div>'
        '<div class="tip">DRAG TO ROTATE // SCROLL TO ZOOM</div>',
        unsafe_allow_html=True,
    )

    timer_panel()

    blocks = build_structure(ss.num_blocks, ss.difficulty, ss.seed)
    st.plotly_chart(build_figure(blocks, ss.difficulty), key="structure_chart")

    st.button("BACK TO SETUP", on_click=go_to, args=("setup",), key="back_setup_btn")


# The warp page sits outside the animated container, because a transform on a
# parent would break its position: fixed overlay.
if ss.page == "warp":
    page_warp()
else:
    with st.container(key=f"page-{ss.page}"):
        {"home": page_home, "setup": page_setup, "game": page_game}[ss.page]()
