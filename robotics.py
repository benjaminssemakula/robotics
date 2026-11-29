"""
Robotic Arm Building Game  (Streamlit, dark glass theme)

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
# Glass styling
# Everything that moves uses only transform / opacity / translate / scale, which
# the browser can run on the GPU, so the gliding stays smooth.
# ----------------------------------------------------------------------------
CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

:root { --sky: #7dd3fc; --violet: #a78bfa; --ink: #e9eefc; --muted: #93a0c0; --ease: cubic-bezier(.22, 1, .36, 1); }

/* ---------- keyframes ---------- */
@keyframes drift   { from { transform: translate3d(0,0,0) rotate(0deg) scale(1); }    to { transform: translate3d(3vw,-2vh,0) rotate(10deg) scale(1.1); } }
@keyframes drift2  { from { transform: translate3d(0,0,0) rotate(0deg) scale(1.05); } to { transform: translate3d(-4vw,3vh,0) rotate(-12deg) scale(.95); } }
@keyframes pageIn  { from { opacity: 0; transform: translate3d(calc(var(--dir, 1) * 70px), 14px, 0) scale(.975); } to { opacity: 1; transform: none; } }
@keyframes glideOut{ from { opacity: 1; transform: none; } to { opacity: 0; transform: translate3d(calc(var(--dir, 1) * -70px), -10px, 0) scale(.975); } }
@keyframes rise    { from { opacity: 0; transform: translate3d(0, 22px, 0); } to { opacity: 1; transform: none; } }
@keyframes floatY  { 0%,100% { transform: translate3d(0,0,0); } 50% { transform: translate3d(0,-12px,0); } }
@keyframes swingA  { from { transform: rotate(-7deg); }  to { transform: rotate(9deg); } }
@keyframes swingB  { from { transform: rotate(-10deg); } to { transform: rotate(14deg); } }
@keyframes swingC  { from { transform: rotate(-8deg); }  to { transform: rotate(8deg); } }
@keyframes breathe { 0%,100% { scale: 1; } 50% { scale: 1.03; } }
@keyframes softPulse { 0%,100% { opacity: 1; } 50% { opacity: .45; } }
@keyframes lowPulse  { 0%,100% { transform: scale(1); opacity: 1; } 50% { transform: scale(1.05); opacity: .8; } }
@keyframes pop     { from { opacity: 0; transform: scale(.85); } to { opacity: 1; transform: scale(1); } }

/* ---------- page shell ---------- */
.stApp { background: #060913; }
[data-testid="stAppViewContainer"], [data-testid="stMain"], [data-testid="stHeader"] { background: transparent; }
#MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"] { visibility: hidden; }
.block-container { position: relative; z-index: 2; max-width: 720px; padding-top: 2.5rem; padding-bottom: 3rem; }
/* style-only elements take no space */
[data-testid="stElementContainer"]:has(style) { display: none; }

/* drifting aurora light, two layers for depth; the scene style below slides them between pages */
.stApp::before {
    content: ""; position: fixed; inset: -25vmax; z-index: 0; pointer-events: none; will-change: transform;
    background:
        radial-gradient(34vmax 34vmax at 22% 28%, rgba(99,102,241,.50), transparent 62%),
        radial-gradient(30vmax 30vmax at 78% 26%, rgba(56,189,248,.34), transparent 62%),
        radial-gradient(40vmax 40vmax at 58% 82%, rgba(168,85,247,.34), transparent 62%);
    translate: 0 0; transition: translate 1.7s var(--ease); animation: drift 38s ease-in-out infinite alternate;
}
[data-testid="stAppViewContainer"]::before {
    content: ""; position: fixed; inset: -25vmax; z-index: 0; pointer-events: none; will-change: transform;
    background:
        radial-gradient(22vmax 22vmax at 70% 60%, rgba(45,212,191,.22), transparent 62%),
        radial-gradient(20vmax 20vmax at 30% 75%, rgba(244,114,182,.20), transparent 62%);
    translate: 0 0; transition: translate 2.1s var(--ease); animation: drift2 46s ease-in-out infinite alternate;
}
/* fine grain and soft vignette */
.stApp::after {
    content: ""; position: fixed; inset: 0; z-index: 1; pointer-events: none;
    background-image:
        radial-gradient(120% 90% at 50% 40%, transparent 55%, rgba(0,0,0,.55) 100%),
        url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.8' numOctaves='2' stitchTiles='stitch'/></filter><rect width='100%' height='100%' filter='url(%23n)' opacity='.06'/></svg>");
}

/* typography */
html, body, .stApp, .stApp button, .stApp input { font-family: 'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif; }
.stApp p, .stApp label, .stApp li { font-family: 'Inter', system-ui, sans-serif; font-size: 1rem; color: var(--ink); }

/* ---------- glass panel (every page) ---------- */
[class*="st-key-page-"], [class*="st-key-leave-"] {
    position: relative; padding: 2.3rem 2.2rem 2rem; border-radius: 30px; will-change: transform, opacity;
    background: linear-gradient(145deg, rgba(255,255,255,.11), rgba(255,255,255,.035));
    border: 1px solid rgba(255,255,255,.16);
    -webkit-backdrop-filter: blur(26px) saturate(160%); backdrop-filter: blur(26px) saturate(160%);
    box-shadow: 0 30px 80px rgba(0,0,0,.5), inset 0 1px 0 rgba(255,255,255,.22), inset 0 -1px 0 rgba(255,255,255,.04);
}
[class*="st-key-page-"]::before, [class*="st-key-leave-"]::before {
    content: ""; position: absolute; inset: 0; border-radius: inherit; pointer-events: none;
    background: linear-gradient(120deg, rgba(255,255,255,.14), transparent 38%);
}
[class*="st-key-page-"]  { animation: pageIn .85s var(--ease) both; }
[class*="st-key-leave-"] { animation: glideOut .45s cubic-bezier(.55, 0, .8, .3) both; pointer-events: none; }
/* children glide up one after another */
[class*="st-key-page-"] > * { animation: rise .9s var(--ease) both; }
[class*="st-key-page-"] > *:nth-child(1)  { animation-delay: .05s; }
[class*="st-key-page-"] > *:nth-child(2)  { animation-delay: .10s; }
[class*="st-key-page-"] > *:nth-child(3)  { animation-delay: .15s; }
[class*="st-key-page-"] > *:nth-child(4)  { animation-delay: .20s; }
[class*="st-key-page-"] > *:nth-child(5)  { animation-delay: .25s; }
[class*="st-key-page-"] > *:nth-child(6)  { animation-delay: .30s; }
[class*="st-key-page-"] > *:nth-child(7)  { animation-delay: .35s; }
[class*="st-key-page-"] > *:nth-child(8)  { animation-delay: .40s; }
[class*="st-key-page-"] > *:nth-child(n+9) { animation-delay: .45s; }

/* ---------- welcome ---------- */
.hero { text-align: center; padding-top: .4rem; }
.eyebrow { display: inline-block; padding: .38rem .95rem; border-radius: 999px; font-size: .72rem; font-weight: 500; letter-spacing: .16em; text-transform: uppercase; color: #cfe6ff; background: rgba(255,255,255,.07); border: 1px solid rgba(255,255,255,.16); }
.arm { width: min(300px, 72vw); display: block; margin: 1.2rem auto .6rem; animation: floatY 6s ease-in-out infinite; }
.arm rect { fill: url(#gl); stroke: rgba(255,255,255,.5); stroke-width: 1.2; }
.arm circle { fill: url(#ac); }
.a1 { transform-origin: 120px 124px; animation: swingA 5.5s ease-in-out infinite alternate; }
.a2 { transform-origin: 120px 58px;  animation: swingB 4.3s ease-in-out infinite alternate; }
.a3 { transform-origin: 190px 58px;  animation: swingC 2.6s ease-in-out infinite alternate; }
.c1 { animation: floatY 5s ease-in-out infinite; }
.c2 { animation: floatY 7s ease-in-out -2s infinite; }
.title { font-size: clamp(2rem, 7.4vw, 3.3rem); font-weight: 600; line-height: 1.08; letter-spacing: -.03em; margin: .4rem 0 .9rem; color: #fff; background: linear-gradient(120deg, #ffffff 15%, #bfe3ff 50%, #c9b8ff 85%); -webkit-background-clip: text; background-clip: text; -webkit-text-fill-color: transparent; }
.lead { color: var(--muted); font-size: 1.06rem; line-height: 1.6; max-width: 30rem; margin: 0 auto 1.4rem; font-weight: 300; }
.credit { text-align: center; color: #66739a; font-size: .8rem; letter-spacing: .08em; margin-top: 1.1rem; }

/* ---------- headings and labels ---------- */
.page-head { font-size: clamp(1.5rem, 5vw, 2rem); font-weight: 600; letter-spacing: -.02em; color: #fff; margin-bottom: .25rem; }
.page-sub { color: var(--muted); font-weight: 300; margin-bottom: 1.2rem; }
.label { font-size: .72rem; font-weight: 600; letter-spacing: .16em; text-transform: uppercase; color: #9fb3dd; margin: 1.3rem 0 .6rem; }
.chips { display: flex; flex-wrap: wrap; gap: .5rem; margin: .4rem 0 .8rem; }
.chip { padding: .45rem .9rem; border-radius: 999px; font-size: .85rem; color: var(--ink); background: rgba(255,255,255,.07); border: 1px solid rgba(255,255,255,.14); box-shadow: inset 0 1px 0 rgba(255,255,255,.1); }
.chip b { font-weight: 500; color: var(--muted); margin-right: .45rem; }
.tip { color: #7f8db3; font-size: .9rem; font-weight: 300; margin-bottom: .6rem; }

/* ---------- timer ---------- */
.timer-box { text-align: center; font-size: clamp(3.2rem, 14vw, 5.6rem); font-weight: 200; letter-spacing: -.02em; font-variant-numeric: tabular-nums; color: #fff; text-shadow: 0 0 40px rgba(125,211,252,.55); padding: .4rem 0 .2rem; }
.timer-box.paused { color: #fde68a; text-shadow: 0 0 40px rgba(253,230,138,.45); animation: softPulse 1.8s ease-in-out infinite; }
.timer-box.low { color: #fda4af; text-shadow: 0 0 40px rgba(251,113,133,.6); animation: lowPulse 1s ease-in-out infinite; }
.bar { height: 6px; border-radius: 999px; background: rgba(255,255,255,.1); overflow: hidden; margin: .2rem 0 1rem; }
.bar > div { height: 100%; width: 100%; transform-origin: left; border-radius: 999px; background: linear-gradient(90deg, var(--sky), var(--violet)); transition: transform 1s linear; }
.paused-tag { text-align: center; color: #fde68a; font-size: .8rem; letter-spacing: .2em; text-transform: uppercase; margin-bottom: .6rem; }
.timesup { text-align: center; font-size: clamp(2rem, 8vw, 3.2rem); font-weight: 600; letter-spacing: -.02em; color: #ffd4da; padding: 1.4rem .8rem; margin: .4rem 0 .8rem; border-radius: 24px; background: linear-gradient(145deg, rgba(251,113,133,.22), rgba(251,113,133,.06)); border: 1px solid rgba(251,113,133,.5); box-shadow: 0 20px 60px rgba(251,113,133,.25), inset 0 1px 0 rgba(255,255,255,.2); animation: pop .7s var(--ease) both; }
.timesup small { display: block; font-size: .9rem; font-weight: 300; color: #ffc2cb; letter-spacing: .02em; margin-top: .5rem; }

/* ---------- buttons ---------- */
.stButton button {
    position: relative; overflow: hidden; width: 100%; padding: .85rem 1rem; border-radius: 16px; color: var(--ink);
    border: 1px solid rgba(255,255,255,.18); background: rgba(255,255,255,.07);
    box-shadow: 0 8px 24px rgba(0,0,0,.25), inset 0 1px 0 rgba(255,255,255,.14);
    transition: transform .5s var(--ease), background .4s ease, border-color .4s ease, box-shadow .5s ease;
}
.stButton button p { font-size: 1rem; font-weight: 500; letter-spacing: .02em; color: var(--ink); margin: 0; }
.stButton button::after {
    content: ""; position: absolute; inset: 0; pointer-events: none;
    background: linear-gradient(110deg, transparent 30%, rgba(255,255,255,.26) 50%, transparent 70%);
    transform: translateX(-120%); transition: transform .9s var(--ease);
}
.stButton button:hover:not(:disabled) { transform: translateY(-3px); background: rgba(255,255,255,.12); border-color: rgba(255,255,255,.34); box-shadow: 0 16px 40px rgba(0,0,0,.35), inset 0 1px 0 rgba(255,255,255,.22); }
.stButton button:hover:not(:disabled)::after { transform: translateX(120%); }
.stButton button:active:not(:disabled) { transform: translateY(0) scale(.98); transition-duration: .12s; }
.stButton button:disabled { opacity: .4; }
.st-key-play_btn button, .st-key-start_btn button {
    color: #06101f; border: 1px solid rgba(255,255,255,.45);
    background: linear-gradient(135deg, rgba(125,211,252,.92), rgba(167,139,250,.92));
    box-shadow: 0 12px 44px rgba(125,211,252,.35), inset 0 1px 0 rgba(255,255,255,.55);
}
.st-key-play_btn button p, .st-key-start_btn button p { color: #06101f; font-weight: 600; }
.st-key-play_btn button:hover:not(:disabled), .st-key-start_btn button:hover:not(:disabled) { background: linear-gradient(135deg, rgba(150,222,255,1), rgba(190,165,255,1)); box-shadow: 0 18px 56px rgba(125,211,252,.5), inset 0 1px 0 rgba(255,255,255,.6); }
.st-key-play_btn button { padding: 1.05rem 1rem; animation: breathe 3.4s ease-in-out infinite; }
.st-key-play_btn button p { font-size: 1.1rem; letter-spacing: .06em; }
.st-key-back_home_btn button, .st-key-back_setup_btn button { background: transparent; box-shadow: none; }
.st-key-back_home_btn button p, .st-key-back_setup_btn button p { color: var(--muted); }

/* ---------- inputs ---------- */
div[role="radiogroup"] { gap: .55rem; }
div[role="radiogroup"] label { flex: 1; justify-content: center; padding: .7rem 1rem; border-radius: 14px; cursor: pointer; background: rgba(255,255,255,.05); border: 1px solid rgba(255,255,255,.14); transition: transform .45s var(--ease), background .4s ease, border-color .4s ease, box-shadow .45s ease; }
div[role="radiogroup"] label > div:first-child { display: none; }
div[role="radiogroup"] label:hover { background: rgba(255,255,255,.1); transform: translateY(-2px); }
div[role="radiogroup"] label:has(input:checked) { background: linear-gradient(135deg, rgba(125,211,252,.28), rgba(167,139,250,.28)); border-color: rgba(190,220,255,.6); box-shadow: 0 8px 28px rgba(125,211,252,.22), inset 0 1px 0 rgba(255,255,255,.3); }
div[role="radiogroup"] label p { font-weight: 500; }
div[data-baseweb="input"], div[data-baseweb="base-input"] { background: rgba(255,255,255,.06); border-radius: 14px; }
div[data-baseweb="input"] { border: 1px solid rgba(255,255,255,.16); transition: border-color .3s ease, box-shadow .3s ease; }
div[data-baseweb="input"]:focus-within { border-color: rgba(125,211,252,.7); box-shadow: 0 0 0 3px rgba(125,211,252,.15); }
.stNumberInput input { font-size: 1.1rem; font-weight: 500; color: #fff; }
.stNumberInput button { background: rgba(255,255,255,.06); }
[data-testid="stSliderThumbValue"] { font-weight: 600; color: #fff; }
[data-testid="stAlert"] { border-radius: 16px; border: 1px solid rgba(253,230,138,.4); background: rgba(253,230,138,.08); }

/* 3D view frame */
.stPlotlyChart { border-radius: 22px; overflow: hidden; border: 1px solid rgba(255,255,255,.14); background: linear-gradient(160deg, rgba(255,255,255,.06), rgba(255,255,255,.015)); box-shadow: inset 0 1px 0 rgba(255,255,255,.12); }

/* respect people who turn animations off in their OS */
@media (prefers-reduced-motion: reduce) { * { animation-duration: .01ms !important; animation-iteration-count: 1 !important; transition-duration: .01ms !important; } }
"""
st.markdown("<style>" + CSS + "</style>", unsafe_allow_html=True)

# ----------------------------------------------------------------------------
# State
# ----------------------------------------------------------------------------
DEFAULTS = {
    "page": "home",          # home -> setup -> game   (or "leave" while gliding out)
    "nav_from": "home",
    "nav_to": "home",
    "direction": 1,          # 1 = forward (glide left), -1 = back (glide right)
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

# keep the setup choices alive while the setup widgets are not on screen
for _k in ("difficulty", "minutes", "seconds", "num_blocks"):
    ss[_k] = ss[_k]

ORDER = ["home", "setup", "game"]


def navigate(target: str):
    """Glide to another page. Leaving the game page skips the exit animation."""
    ss.direction = 1 if ORDER.index(target) > ORDER.index(ss.page) else -1
    ss.nav_from = ss.page
    ss.nav_to = target
    ss.page = target if ss.page == "game" else "leave"


def start_game():
    ss.total = float(ss.minutes * 60 + ss.seconds)
    ss.remaining = ss.total
    ss.status = "running"
    ss.seed = random.randint(0, 10_000_000)
    navigate("game")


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
PALETTE = ["#7dd3fc", "#a78bfa", "#f0abfc", "#5eead4", "#fcd34d",
           "#fda4af", "#86efac", "#93c5fd", "#c4b5fd"]
HARD_SHADES = ["#64748b", "#6b7a96", "#5b6b86", "#71819c", "#586882",
               "#76869f", "#627290", "#6c7c98", "#566580"]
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
                color=colors[idx % len(colors)], opacity=0.94, flatshading=True,
                lighting=dict(ambient=0.62, diffuse=0.8, specular=0.35, roughness=0.4),
                hoverinfo="skip", showlegend=False,
            )
        )
        for a, b in EDGES:
            ex += [xs[a], xs[b], None]
            ey += [ys[a], ys[b], None]
            ez += [zs[a], zs[b], None]

    fig.add_trace(
        go.Scatter3d(x=ex, y=ey, z=ez, mode="lines",
                     line=dict(color="rgba(6,9,19,0.85)", width=3),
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
    frac = 0.0 if ss.total <= 0 else max(0.0, min(1.0, ss.remaining / ss.total))

    if ss.status == "finished":
        st.markdown(
            '<div class="timesup">Time\'s up'
            '<small>Press Reset Time to go again.</small></div>',
            unsafe_allow_html=True,
        )
    else:
        cls = "timer-box"
        if ss.status == "paused":
            cls += " paused"
        elif secs <= 10:
            cls += " low"
        st.markdown(
            f'<div class="{cls}">{clock}</div>'
            f'<div class="bar"><div style="transform:scaleX({frac:.4f})"></div></div>',
            unsafe_allow_html=True,
        )
        if ss.status == "paused":
            st.markdown('<div class="paused-tag">Paused</div>', unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    c1.button(
        "Resume" if ss.status == "paused" else "Pause",
        on_click=pause_or_resume,
        disabled=(ss.status == "finished"),
        key="pause_btn",
    )
    c2.button("Reset time", on_click=reset_timer, key="reset_btn")


# ----------------------------------------------------------------------------
# Pages
# ----------------------------------------------------------------------------
# Glass robot arm (inline SVG). No blank lines or indentation, so markdown leaves it alone.
ARM_SVG = (
    '<svg class="arm" viewBox="0 0 240 180" xmlns="http://www.w3.org/2000/svg">'
    '<defs>'
    '<linearGradient id="gl" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffffff" stop-opacity=".55"/><stop offset="1" stop-color="#ffffff" stop-opacity=".08"/></linearGradient>'
    '<linearGradient id="ac" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#7dd3fc"/><stop offset="1" stop-color="#a78bfa"/></linearGradient>'
    '<filter id="bl" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="6"/></filter>'
    '</defs>'
    '<ellipse cx="120" cy="168" rx="78" ry="8" fill="url(#ac)" opacity=".45" filter="url(#bl)"/>'
    '<g class="c1"><rect x="12" y="128" width="26" height="26" rx="7"/></g>'
    '<g class="c2"><rect x="200" y="132" width="22" height="22" rx="6"/></g>'
    '<rect x="60" y="148" width="120" height="18" rx="9"/>'
    '<rect x="100" y="122" width="40" height="30" rx="11"/>'
    '<g class="a1">'
    '<rect x="109" y="54" width="22" height="76" rx="11"/>'
    '<circle cx="120" cy="124" r="11"/>'
    '<g class="a2">'
    '<rect x="110" y="47" width="88" height="22" rx="11"/>'
    '<circle cx="120" cy="58" r="12"/>'
    '<circle cx="190" cy="58" r="9"/>'
    '<g class="a3">'
    '<rect x="185" y="38" width="11" height="40" rx="5.5"/>'
    '<rect x="194" y="38" width="24" height="9" rx="4.5"/>'
    '<rect x="194" y="69" width="24" height="9" rx="4.5"/>'
    '</g></g></g></svg>'
)


def page_home():
    st.markdown(
        '<div class="hero"><span class="eyebrow">Interactive building challenge</span>'
        + ARM_SVG +
        '<div class="title">Robotic Arm<br>Building Game</div>'
        '<div class="lead">Study the structure in 3D, then build it from memory before the clock runs out.</div>'
        '</div>',
        unsafe_allow_html=True,
    )
    _, mid, _ = st.columns([1, 2, 1])
    with mid:
        st.button("Play", on_click=navigate, args=("setup",), key="play_btn")
    st.markdown('<div class="credit">1 PLAYER</div>', unsafe_allow_html=True)


def page_setup():
    st.markdown(
        '<div class="page-head">Game setup</div>'
        '<div class="page-sub">Choose how tough the challenge should be.</div>',
        unsafe_allow_html=True,
    )

    st.markdown('<div class="label">Difficulty</div>', unsafe_allow_html=True)
    st.radio("Difficulty", ["Easy", "Medium", "Hard"], key="difficulty",
             horizontal=True, label_visibility="collapsed")

    st.markdown('<div class="label">Time limit</div>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    c1.number_input("Minutes", min_value=0, max_value=59, step=1, key="minutes")
    c2.number_input("Seconds", min_value=0, max_value=59, step=1, key="seconds")

    st.markdown('<div class="label">Number of blocks</div>', unsafe_allow_html=True)
    st.slider("Number of blocks", min_value=4, max_value=9, key="num_blocks",
              label_visibility="collapsed")

    no_time = (ss.minutes * 60 + ss.seconds) == 0
    if no_time:
        st.warning("Please set a time limit greater than 0.")

    st.write("")
    st.button("Start game", on_click=start_game, disabled=no_time, key="start_btn")
    st.button("Back", on_click=navigate, args=("home",), key="back_home_btn")


def page_game():
    limit = f"{int(ss.total) // 60:02d}:{int(ss.total) % 60:02d}"
    st.markdown(
        '<div class="page-head">Memorize the structure</div>'
        f'<div class="chips"><span class="chip"><b>Level</b>{ss.difficulty}</span>'
        f'<span class="chip"><b>Blocks</b>{ss.num_blocks}</span>'
        f'<span class="chip"><b>Limit</b>{limit}</span></div>'
        '<div class="tip">Drag to rotate. Scroll to zoom.</div>',
        unsafe_allow_html=True,
    )

    timer_panel()

    blocks = build_structure(ss.num_blocks, ss.difficulty, ss.seed)
    st.plotly_chart(build_figure(blocks, ss.difficulty), key="structure_chart")

    st.button("Back to setup", on_click=navigate, args=("setup",), key="back_setup_btn")


PAGES = {"home": page_home, "setup": page_setup, "game": page_game}

# Where the background light sits on each page. The glow layers slide there
# smoothly (CSS transition on `translate`) whenever the page changes.
SCENE = {
    "home":  ("0vw", "0vh", "0vw", "0vh"),
    "setup": ("-16vw", "-9vh", "12vw", "7vh"),
    "game":  ("14vw", "8vh", "-14vw", "-6vh"),
}


def set_scene(page: str):
    a, b, c, d = SCENE[page]
    st.markdown(
        "<style>"
        f":root {{ --dir: {ss.direction}; }}"
        f".stApp::before {{ translate: {a} {b}; }}"
        f"[data-testid='stAppViewContainer']::before {{ translate: {c} {d}; }}"
        "</style>",
        unsafe_allow_html=True,
    )


if ss.page == "leave":
    # Phase 1: the old page glides out while the background light starts moving.
    set_scene(ss.nav_to)
    with st.container(key=f"leave-{ss.nav_from}"):
        PAGES[ss.nav_from]()
    time.sleep(0.5)
    if ss.nav_to == "game":
        ss.end_ts = time.time() + ss.remaining   # start the clock when the game page arrives
    ss.page = ss.nav_to
    st.rerun()
else:
    # Phase 2: the new page glides in.
    set_scene(ss.page)
    with st.container(key=f"page-{ss.page}"):
        PAGES[ss.page]()
