"""
Robotic Arm Building Game  (Streamlit, dark glass theme)

Run with:
    pip install -r requirements.txt
    streamlit run robotic_arm_game.py

Needs Streamlit 1.39+ (st.fragment for the countdown, container keys for page animations).
Buttons show a brief glass-style loading state before their action completes.
"""

import base64
import math
import random
import time
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

st.set_page_config(
    page_title="Robotic Arm Building Game",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ----------------------------------------------------------------------------
# VIDEO BACKGROUND
# Keep background.mp4 in the SAME folder as this Python file.
# The video is embedded as base64 so it also works when deployed on Streamlit
# Community Cloud (provided background.mp4 is committed to the GitHub repo).
# ----------------------------------------------------------------------------
VIDEO_PATH = Path(__file__).resolve().parent / "background.mp4"
VIDEO_BACKGROUND_HTML = ""

if VIDEO_PATH.is_file():
    video_bytes = VIDEO_PATH.read_bytes()
    video_base64 = base64.b64encode(video_bytes).decode("utf-8")
    VIDEO_BACKGROUND_HTML = f"""
    <video id="app-video-background" autoplay muted loop playsinline preload="auto">
      <source src="data:video/mp4;base64,{video_base64}" type="video/mp4">
    </video>
    <div id="app-video-overlay"></div>
    """
else:
    # A readable fallback if the video has not been added yet.
    VIDEO_BACKGROUND_HTML = '<div id="app-video-overlay"></div>'

BACKGROUND_CSS = """
/* Create a dedicated stacking context so the video can never cover Streamlit UI. */
.stApp {
    position: relative !important;
    isolation: isolate !important;
    background: transparent !important;
}
[data-testid="stAppViewContainer"], [data-testid="stMain"], [data-testid="stHeader"] {
    background: transparent !important;
    position: relative !important;
    z-index: 1 !important;
}
#app-video-background {
    position: fixed !important;
    inset: 0 !important;
    width: 100vw !important;
    height: 100vh !important;
    object-fit: cover !important;
    object-position: center !important;
    z-index: -2 !important;
    pointer-events: none !important;
}
#app-video-overlay {
    position: fixed !important;
    inset: 0 !important;
    z-index: -1 !important;
    pointer-events: none !important;
    background: linear-gradient(135deg, rgba(4,8,20,.58), rgba(8,10,28,.42));
}
.block-container { position: relative !important; z-index: 2 !important; }
"""

# ----------------------------------------------------------------------------
# Glass styling
# Everything that moves uses only transform / opacity / translate / rotate / scale,
# which the browser can run on the GPU, so the gliding stays smooth.
# ----------------------------------------------------------------------------
CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

:root { --sky: #7dd3fc; --violet: #a78bfa; --ink: #e9eefc; --muted: #93a0c0; --ease: cubic-bezier(.22, 1, .36, 1); }

/* ---------- keyframes ---------- */
@keyframes pageIn  { from { opacity: 0; transform: translate3d(calc(var(--dir, 1) * 70px), 14px, 0) scale(.975); } to { opacity: 1; transform: none; } }
@keyframes glideOut{ from { opacity: 1; transform: none; } to { opacity: 0; transform: translate3d(calc(var(--dir, 1) * -70px), -10px, 0) scale(.975); } }
@keyframes rise    { from { opacity: 0; transform: translate3d(0, 22px, 0); } to { opacity: 1; transform: none; } }
@keyframes riseT   { from { opacity: 0; translate: 0 28px; } to { opacity: 1; translate: 0 0; } }
@keyframes idleFloat { 0%,100% { translate: 0 0; } 50% { translate: 0 -6px; } }
@keyframes floatY  { 0%,100% { transform: translate3d(0,0,0); } 50% { transform: translate3d(0,-12px,0); } }
@keyframes floatT  { 0%,100% { translate: 0 0; } 50% { translate: 0 -14px; } }
@keyframes tumble  { from { rotate: 0deg; } to { rotate: 360deg; } }
@keyframes spin    { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
@keyframes spinRev { from { transform: rotate(360deg); } to { transform: rotate(0deg); } }
@keyframes swingA  { from { transform: rotate(-7deg); }  to { transform: rotate(9deg); } }
@keyframes swingB  { from { transform: rotate(-10deg); } to { transform: rotate(14deg); } }
@keyframes swingC  { from { transform: rotate(-8deg); }  to { transform: rotate(8deg); } }
@keyframes breathe { 0%,100% { scale: 1; } 50% { scale: 1.025; } }
@keyframes ripple  { from { transform: scale(1); opacity: .7; } to { transform: scale(1.16, 1.55); opacity: 0; } }
@keyframes softPulse { 0%,100% { opacity: 1; } 50% { opacity: .45; } }
@keyframes lowPulse  { 0%,100% { transform: scale(1); opacity: 1; } 50% { transform: scale(1.05); opacity: .8; } }
@keyframes pop     { from { opacity: 0; transform: scale(.85); } to { opacity: 1; transform: scale(1); } }
@keyframes cubeIn  { from { opacity: 0; transform: scale(.4) translateY(10px); } to { opacity: 1; transform: none; } }
@keyframes sheen   { from { transform: translateX(-130%); } to { transform: translateX(130%); } }

/* ---------- page shell ---------- */
[data-testid="stAppViewContainer"], [data-testid="stMain"], [data-testid="stHeader"] { background: transparent; }
#MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"] { visibility: hidden; }
.block-container { position: relative; z-index: 2; width: min(100% - 3rem, 1320px); max-width: 1320px; padding-top: clamp(1rem, 3vh, 2.2rem); padding-bottom: 2.5rem; }
/* style-only elements take no space */
[data-testid="stElementContainer"]:has(style) { display: none; }

html, body, .stApp, .stApp button, .stApp input { font-family: 'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif; }
.stApp p, .stApp label, .stApp li { font-family: 'Inter', system-ui, sans-serif; font-size: 1rem; color: var(--ink); }

/* ---------- glass panel (every page) ---------- */
[class*="st-key-page-"], [class*="st-key-leave-"] {
    position: relative; width: 100%; box-sizing: border-box; padding: clamp(1.15rem, 3vw, 2.2rem); border-radius: 28px; will-change: transform, opacity;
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
/* top-level blocks glide up one after another */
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

/* ---------- glass cards (used on every page) ---------- */
.grid3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: .8rem; perspective: 900px; margin: .4rem 0 .8rem; }
.card {
    position: relative; overflow: hidden; padding: 1.1rem 1rem 1rem; border-radius: 20px;
    background: linear-gradient(145deg, rgba(255,255,255,.10), rgba(255,255,255,.03));
    border: 1px solid rgba(255,255,255,.14);
    box-shadow: 0 10px 30px rgba(0,0,0,.25), inset 0 1px 0 rgba(255,255,255,.16);
    transition: transform .6s var(--ease), border-color .5s ease, box-shadow .6s ease, background .5s ease;
    animation: riseT .9s var(--ease) backwards, idleFloat 7s ease-in-out infinite;
    animation-delay: calc(.3s + var(--i, 0) * .1s), calc(1.5s + var(--i, 0) * .1s);
    animation-duration: .9s, calc(6s + var(--i, 0) * .9s);
}
.card::after { content: ""; position: absolute; inset: 0; pointer-events: none; background: linear-gradient(110deg, transparent 30%, rgba(255,255,255,.2) 50%, transparent 70%); transform: translateX(-130%); }
.card:hover { transform: translateY(-8px) rotateX(5deg); border-color: rgba(190,220,255,.5); background: linear-gradient(145deg, rgba(255,255,255,.16), rgba(255,255,255,.05)); box-shadow: 0 24px 50px rgba(0,0,0,.4), 0 0 40px rgba(125,211,252,.15), inset 0 1px 0 rgba(255,255,255,.28); }
.card:hover::after { animation: sheen 1s var(--ease); }
.card:nth-child(1) { --i: 0; } .card:nth-child(2) { --i: 1; } .card:nth-child(3) { --i: 2; }
.icon { width: 44px; height: 44px; display: grid; place-items: center; border-radius: 14px; margin-bottom: .8rem; background: linear-gradient(135deg, rgba(125,211,252,.28), rgba(167,139,250,.28)); border: 1px solid rgba(255,255,255,.22); box-shadow: inset 0 1px 0 rgba(255,255,255,.3); }
.icon svg { width: 22px; height: 22px; stroke: #e6f4ff; fill: none; stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round; }
.card-t { font-weight: 600; color: #fff; margin-bottom: .25rem; letter-spacing: -.01em; }
.card-d { font-size: .85rem; line-height: 1.5; color: var(--muted); font-weight: 300; }
.card-k { font-size: .68rem; font-weight: 600; letter-spacing: .16em; text-transform: uppercase; color: #9fb3dd; margin-bottom: .35rem; }
.card-v { font-size: 1.7rem; font-weight: 300; letter-spacing: -.02em; color: #fff; font-variant-numeric: tabular-nums; }
@media (max-width: 640px) { .grid3 { grid-template-columns: 1fr; } }

/* ---------- welcome ---------- */
.navbar { display: flex; justify-content: space-between; align-items: center; padding: .55rem .6rem .55rem 1rem; border-radius: 999px; margin-bottom: 1.4rem; background: rgba(255,255,255,.06); border: 1px solid rgba(255,255,255,.12); box-shadow: inset 0 1px 0 rgba(255,255,255,.12); }
.brand { display: flex; align-items: center; gap: .6rem; font-weight: 600; letter-spacing: .04em; color: #fff; font-size: .95rem; }
.brand svg { width: 22px; height: 22px; stroke: var(--sky); fill: none; stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round; }
.status { display: inline-flex; align-items: center; gap: .5rem; padding: .35rem .85rem; border-radius: 999px; font-size: .72rem; font-weight: 500; letter-spacing: .1em; text-transform: uppercase; color: #bff5d3; background: rgba(134,239,172,.1); border: 1px solid rgba(134,239,172,.3); }
.dot { width: 8px; height: 8px; border-radius: 50%; background: #86efac; box-shadow: 0 0 10px #86efac; animation: softPulse 1.6s ease-in-out infinite; }
.hero { text-align: center; }
.eyebrow { display: inline-block; padding: .38rem .95rem; border-radius: 999px; font-size: .72rem; font-weight: 500; letter-spacing: .16em; text-transform: uppercase; color: #cfe6ff; background: rgba(255,255,255,.07); border: 1px solid rgba(255,255,255,.16); }
.stage { position: relative; display: flex; justify-content: center; align-items: center; min-height: clamp(210px, 31vh, 330px); margin: .2rem 0 .1rem; overflow: visible; }
.arm { position: relative; z-index: 2; width: min(290px, 48vw); max-height: 260px; display: block; animation: floatY 6s ease-in-out infinite; }
.arm rect { fill: url(#gl); stroke: rgba(255,255,255,.5); stroke-width: 1.2; }
.arm circle { fill: url(#ac); }
.a1 { transform-origin: 120px 124px; animation: swingA 5.5s ease-in-out infinite alternate; }
.a2 { transform-origin: 120px 58px;  animation: swingB 4.3s ease-in-out infinite alternate; }
.a3 { transform-origin: 190px 58px;  animation: swingC 2.6s ease-in-out infinite alternate; }
.c1 { animation: floatY 5s ease-in-out infinite; }
.c2 { animation: floatY 7s ease-in-out -2s infinite; }
/* orbiting rings */
.ring { position: absolute; left: 50%; top: 50%; aspect-ratio: 1; border-radius: 50%; margin: 0; translate: -50% -50%; pointer-events: none; }
.r1 { width: min(330px, 86%); border: 1px solid rgba(255,255,255,.14); animation: spin 22s linear infinite; }
.r2 { width: min(430px, 100%); border: 1px dashed rgba(255,255,255,.1); animation: spinRev 34s linear infinite; }
.r1::after, .r2::after { content: ""; position: absolute; top: -5px; left: 50%; width: 10px; height: 10px; margin-left: -5px; border-radius: 50%; background: var(--sky); box-shadow: 0 0 16px var(--sky); }
.r2::after { background: var(--violet); box-shadow: 0 0 16px var(--violet); top: auto; bottom: -5px; }
/* tumbling glass shards */
.shard { position: absolute; border-radius: 12px; background: linear-gradient(135deg, rgba(255,255,255,.24), rgba(255,255,255,.04)); border: 1px solid rgba(255,255,255,.26); box-shadow: 0 10px 30px rgba(0,0,0,.3), inset 0 1px 0 rgba(255,255,255,.35); pointer-events: none; }
.s1 { width: 46px; height: 46px; left: 9%; top: 52%; animation: floatT 8s ease-in-out infinite, tumble 26s linear infinite; }
.s2 { width: 30px; height: 30px; right: 14%; top: 8%; border-radius: 9px; animation: floatT 6s ease-in-out -2s infinite, tumble 20s linear infinite reverse; }
.s3 { width: 22px; height: 22px; right: 8%; bottom: 8%; border-radius: 7px; animation: floatT 7s ease-in-out -4s infinite, tumble 30s linear infinite; }
/* floating glass badges */
.fb { position: absolute; z-index: 3; display: inline-flex; align-items: center; gap: .5rem; padding: .5rem .95rem; border-radius: 999px; font-size: .82rem; font-weight: 500; color: #fff; background: rgba(255,255,255,.09); border: 1px solid rgba(255,255,255,.2); box-shadow: 0 12px 30px rgba(0,0,0,.3), inset 0 1px 0 rgba(255,255,255,.25); -webkit-backdrop-filter: blur(10px); backdrop-filter: blur(10px); }
.fb i { width: 7px; height: 7px; border-radius: 50%; background: var(--sky); box-shadow: 0 0 10px var(--sky); }
.fb1 { left: 0; top: 14%; animation: floatT 6s ease-in-out infinite; }
.fb2 { right: 0; top: 36%; animation: floatT 7s ease-in-out -2s infinite; }
.fb2 i { background: var(--violet); box-shadow: 0 0 10px var(--violet); }
.fb3 { left: 4%; bottom: 6%; animation: floatT 8s ease-in-out -4s infinite; }
.fb3 i { background: #86efac; box-shadow: 0 0 10px #86efac; }
@media (max-width: 560px) { .fb { font-size: .7rem; padding: .35rem .7rem; } .stage { min-height: 300px; } }
.title { font-size: clamp(2.1rem, 7.6vw, 3.4rem); font-weight: 600; line-height: 1.06; letter-spacing: -.03em; margin: .6rem 0 .9rem; color: #fff; background: linear-gradient(120deg, #ffffff 15%, #bfe3ff 50%, #c9b8ff 85%); -webkit-background-clip: text; background-clip: text; -webkit-text-fill-color: transparent; }
.lead { color: var(--muted); font-size: 1.06rem; line-height: 1.6; max-width: 31rem; margin: 0 auto 1.6rem; font-weight: 300; }
.stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: .8rem; margin: 2rem 0 .4rem; }
.statc { text-align: center; padding: .9rem .4rem; border-radius: 18px; background: rgba(255,255,255,.05); border: 1px solid rgba(255,255,255,.1); box-shadow: inset 0 1px 0 rgba(255,255,255,.1); transition: transform .6s var(--ease), background .4s ease; }
.statc:hover { transform: translateY(-5px); background: rgba(255,255,255,.1); }
.statc b { display: block; font-size: 1.6rem; font-weight: 300; color: #fff; letter-spacing: -.02em; }
.statc span { font-size: .72rem; color: var(--muted); letter-spacing: .08em; text-transform: uppercase; }
.steps { margin: .2rem 0 .4rem; }
.step { position: relative; display: flex; gap: 1rem; align-items: flex-start; padding: .8rem .4rem; animation: riseT .9s var(--ease) backwards; animation-delay: calc(.5s + var(--i, 0) * .12s); }
.step:nth-child(1) { --i: 0; } .step:nth-child(2) { --i: 1; } .step:nth-child(3) { --i: 2; }
.step:not(:last-child)::after { content: ""; position: absolute; left: 1.45rem; top: 3.3rem; bottom: -.4rem; width: 1px; background: linear-gradient(rgba(255,255,255,.28), transparent); }
.num { flex: none; width: 2.1rem; height: 2.1rem; display: grid; place-items: center; border-radius: 50%; font-weight: 600; font-size: .9rem; color: #06101f; background: linear-gradient(135deg, var(--sky), var(--violet)); box-shadow: 0 6px 20px rgba(125,211,252,.35); }
.step-t { font-weight: 600; color: #fff; }
.step-d { font-size: .88rem; color: var(--muted); font-weight: 300; }
.credit { text-align: center; color: #66739a; font-size: .78rem; letter-spacing: .1em; text-transform: uppercase; margin-top: 1.2rem; }

/* ---------- headings, labels, notes ---------- */
.page-head { font-size: clamp(1.5rem, 5vw, 2rem); font-weight: 600; letter-spacing: -.02em; color: #fff; margin-bottom: .25rem; }
.page-sub { color: var(--muted); font-weight: 300; margin-bottom: 1rem; }
.label { font-size: .72rem; font-weight: 600; letter-spacing: .16em; text-transform: uppercase; color: #9fb3dd; margin: 1.3rem 0 .6rem; }
.note { padding: .75rem 1rem; margin-top: .7rem; border-radius: 14px; font-size: .92rem; color: #cfdcf5; font-weight: 300; background: rgba(125,211,252,.07); border: 1px solid rgba(125,211,252,.22); border-left: 3px solid var(--sky); animation: riseT .6s var(--ease) backwards; }
.brief { padding: .4rem 1rem; border-radius: 18px; background: rgba(255,255,255,.05); border: 1px solid rgba(255,255,255,.1); }
.brief-row { display: flex; justify-content: space-between; padding: .6rem 0; font-size: .95rem; color: var(--muted); }
.brief-row + .brief-row { border-top: 1px solid rgba(255,255,255,.08); }
.brief-row b { font-weight: 500; color: #fff; font-variant-numeric: tabular-nums; }
.cubes { display: flex; flex-wrap: wrap; gap: .5rem; justify-content: center; padding: 1rem 0 .2rem; min-height: 3.4rem; }
.cubes i { width: 24px; height: 24px; border-radius: 8px; background: linear-gradient(135deg, rgba(125,211,252,.75), rgba(167,139,250,.55)); border: 1px solid rgba(255,255,255,.4); box-shadow: 0 6px 16px rgba(125,211,252,.25), inset 0 1px 0 rgba(255,255,255,.5); animation: cubeIn .6s var(--ease) backwards; }
.cubes i:nth-child(even) { background: linear-gradient(135deg, rgba(167,139,250,.75), rgba(244,114,182,.5)); }
.cubes i:nth-child(1) { animation-delay: .05s; } .cubes i:nth-child(2) { animation-delay: .1s; } .cubes i:nth-child(3) { animation-delay: .15s; }
.cubes i:nth-child(4) { animation-delay: .2s; }  .cubes i:nth-child(5) { animation-delay: .25s; } .cubes i:nth-child(6) { animation-delay: .3s; }
.cubes i:nth-child(7) { animation-delay: .35s; } .cubes i:nth-child(8) { animation-delay: .4s; }  .cubes i:nth-child(9) { animation-delay: .45s; }

/* ---------- timer ---------- */
.timer-card { text-align: center; padding: 1.1rem 1rem .9rem; margin: .2rem 0 .8rem; border-radius: 24px; background: linear-gradient(145deg, rgba(255,255,255,.09), rgba(255,255,255,.025)); border: 1px solid rgba(255,255,255,.14); box-shadow: inset 0 1px 0 rgba(255,255,255,.16); }
.pill { display: inline-flex; align-items: center; gap: .5rem; padding: .35rem .85rem; border-radius: 999px; font-size: .7rem; font-weight: 600; letter-spacing: .16em; text-transform: uppercase; background: rgba(255,255,255,.07); border: 1px solid rgba(255,255,255,.16); color: #d6e2ff; }
.pill.paused .dot { background: #fde68a; box-shadow: 0 0 10px #fde68a; }
.pill.done .dot { background: #fda4af; box-shadow: 0 0 10px #fda4af; animation: none; }
.timer-box { text-align: center; font-size: clamp(3.2rem, 14vw, 5.6rem); font-weight: 200; letter-spacing: -.02em; font-variant-numeric: tabular-nums; color: #fff; text-shadow: 0 0 40px rgba(125,211,252,.55); padding: .3rem 0 .2rem; }
.timer-box.paused { color: #fde68a; text-shadow: 0 0 40px rgba(253,230,138,.45); animation: softPulse 1.8s ease-in-out infinite; }
.timer-box.low { color: #fda4af; text-shadow: 0 0 40px rgba(251,113,133,.6); animation: lowPulse 1s ease-in-out infinite; }
.bar { height: 6px; border-radius: 999px; background: rgba(255,255,255,.1); overflow: hidden; margin: .3rem .4rem .3rem; }
.bar > div { height: 100%; width: 100%; transform-origin: left; border-radius: 999px; background: linear-gradient(90deg, var(--sky), var(--violet)); transition: transform 1s linear; }
.timesup { text-align: center; font-size: clamp(2rem, 8vw, 3.2rem); font-weight: 600; letter-spacing: -.02em; color: #ffd4da; padding: 1.3rem .8rem; margin: .8rem 0 .2rem; border-radius: 22px; background: linear-gradient(145deg, rgba(251,113,133,.22), rgba(251,113,133,.06)); border: 1px solid rgba(251,113,133,.5); box-shadow: 0 20px 60px rgba(251,113,133,.25), inset 0 1px 0 rgba(255,255,255,.2); animation: pop .7s var(--ease) both; }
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
/* Streamlit's real spinner becomes a compact glass loading indicator. */
[data-testid="stSpinner"] { display: flex; align-items: center; justify-content: center; padding: .65rem 1rem; margin: .35rem 0 .65rem; border: 1px solid rgba(125,211,252,.24); border-radius: 14px; background: linear-gradient(110deg, rgba(125,211,252,.10), rgba(167,139,250,.10)); box-shadow: 0 8px 28px rgba(0,0,0,.18), inset 0 1px 0 rgba(255,255,255,.10); animation: loadingAppear .28s var(--ease) both; }
[data-testid="stSpinner"] p { color: #dcecff !important; font-size: .88rem !important; letter-spacing: .04em; }
[data-testid="stSpinner"] svg { stroke: var(--sky) !important; }
@keyframes loadingAppear { from { opacity: 0; transform: translateY(7px) scale(.985); } to { opacity: 1; transform: translateY(0) scale(1); } }
.stButton button:focus-visible { outline: 2px solid rgba(125,211,252,.85); outline-offset: 4px; }
.stButton button:active:not(:disabled) { box-shadow: 0 0 0 5px rgba(125,211,252,.12), 0 0 28px rgba(125,211,252,.28); }

.stButton button:disabled { opacity: .4; }
.st-key-play_btn button, .st-key-start_btn button {
    color: #06101f; border: 1px solid rgba(255,255,255,.45);
    background: linear-gradient(135deg, rgba(125,211,252,.92), rgba(167,139,250,.92));
    box-shadow: 0 12px 44px rgba(125,211,252,.35), inset 0 1px 0 rgba(255,255,255,.55);
}
.st-key-play_btn button p, .st-key-start_btn button p { color: #06101f; font-weight: 600; }
.st-key-play_btn button:hover:not(:disabled), .st-key-start_btn button:hover:not(:disabled) { background: linear-gradient(135deg, rgba(150,222,255,1), rgba(190,165,255,1)); box-shadow: 0 18px 56px rgba(125,211,252,.5), inset 0 1px 0 rgba(255,255,255,.6); }

/* big centered play button with a ripple halo */
.st-key-play_btn { width: 100%; display: flex; justify-content: center; }
.st-key-play_btn .stButton { position: relative; width: min(460px, 100%); display: flex; justify-content: center; margin: .4rem auto .6rem; }
.st-key-play_btn button { width: 100%; min-height: 4.4rem; padding: 1.3rem 1.5rem; border-radius: 24px; animation: breathe 3.4s ease-in-out infinite; }
.st-key-play_btn button p { font-size: 1.4rem; font-weight: 700; letter-spacing: .18em; text-transform: uppercase; }
.st-key-play_btn button p::before { content: ""; display: inline-block; vertical-align: middle; margin: -.15rem .9rem 0 0; border-left: 15px solid #06101f; border-top: 9px solid transparent; border-bottom: 9px solid transparent; }
.st-key-play_btn .stButton::before, .st-key-play_btn .stButton::after {
    content: ""; position: absolute; left: 50%; top: 0; translate: -50% 0; width: min(460px, 100%); height: 100%;
    border-radius: 24px; border: 2px solid rgba(125,211,252,.55); pointer-events: none; animation: ripple 2.8s ease-out infinite;
}
.st-key-play_btn .stButton::after { animation-delay: 1.4s; }
.st-key-back_home_btn button, .st-key-back_setup_btn button { background: transparent; box-shadow: none; }
.st-key-back_home_btn button p, .st-key-back_setup_btn button p { color: var(--muted); }
.st-key-start_btn button { min-height: 3.6rem; }
.st-key-start_btn button p { font-size: 1.1rem; letter-spacing: .08em; }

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

/* ---------- laptop, iPad and compact screens ---------- */
/* The welcome page stays mostly transparent so a custom background remains visible. */
.st-key-page-home { background: transparent !important; border-color: transparent !important; box-shadow: none !important; -webkit-backdrop-filter: none !important; backdrop-filter: none !important; padding-top: .5rem !important; }
.st-key-page-home::before { display: none !important; }
.home-footnote { margin: .7rem 0 .2rem; text-align: center; color: rgba(220,230,250,.58); font-size: .78rem; letter-spacing: .08em; }
.stPlotlyChart, [data-testid="stPlotlyChart"] { width: 100% !important; max-width: 100%; min-width: 0; }
[data-testid="stPlotlyChart"] > div { width: 100% !important; }
@media (min-width: 1100px) {
  .block-container { width: min(100% - 5rem, 1380px); max-width: 1380px; }
  [class*="st-key-page-"], [class*="st-key-leave-"] { padding: 2.4rem 3rem; }
  .stage { min-height: 300px; }
}
@media (min-width: 641px) and (max-width: 1100px) {
  .block-container { width: calc(100% - 2.5rem); max-width: 100%; padding-top: 1.4rem; }
  [class*="st-key-page-"], [class*="st-key-leave-"] { padding: 1.6rem; border-radius: 25px; }
  .stage { min-height: 260px; }
  .arm { width: min(270px, 42vw); }
  .grid3 { gap: .55rem; }
  .card { padding: .9rem .8rem; }
}
@media (max-width: 640px) {
  .block-container { width: calc(100% - 1rem); padding: .7rem 0 1.5rem; }
  [class*="st-key-page-"], [class*="st-key-leave-"] { padding: 1.1rem .9rem; border-radius: 21px; }
  .navbar { margin-bottom: .8rem; }
  .stage { min-height: 220px; }
  .arm { width: min(230px, 66vw); }
  .r2 { width: min(330px, 96%); }
  .fb1 { left: 1%; } .fb2 { right: 1%; } .fb3 { left: 2%; }
  .title { font-size: clamp(2rem, 10vw, 2.8rem); }
  .lead { font-size: .95rem; padding: 0 .35rem; }
  .st-key-play_btn .stButton { width: min(100%, 380px); }
  .st-key-play_btn button { min-height: 3.9rem; }
  .st-key-play_btn button p { font-size: 1.12rem; }
  .grid3 { grid-template-columns: 1fr; }
}
@media (max-width: 420px) {
  .status { font-size: .62rem; padding: .3rem .6rem; }
  .stage { min-height: 195px; }
  .fb { font-size: .62rem; padding: .3rem .55rem; }
  .timer-box { font-size: 3.3rem; }
}

/* ---------- immersive glide layer ---------- */
html { scroll-behavior: smooth; }
@keyframes ambientDrift {
  0%, 100% { transform: translate3d(-3%, -2%, 0) scale(1); opacity: .35; }
  50% { transform: translate3d(3%, 2%, 0) scale(1.12); opacity: .65; }
}
@keyframes panelArrive {
  0% { opacity: 0; transform: translate3d(0, 34px, 0) scale(.985); filter: blur(7px); }
  65% { opacity: 1; filter: blur(0); }
  100% { opacity: 1; transform: translate3d(0, 0, 0) scale(1); filter: blur(0); }
}
@keyframes orbitGlow {
  0%, 100% { opacity: .28; transform: scale(.96); }
  50% { opacity: .62; transform: scale(1.06); }
}
@keyframes chartReveal {
  from { opacity: 0; transform: translate3d(0, 18px, 0) scale(.985); filter: blur(5px); }
  to { opacity: 1; transform: translate3d(0, 0, 0) scale(1); filter: blur(0); }
}
@keyframes statusGlow {
  0%, 100% { box-shadow: 0 0 0 rgba(125,211,252,0); }
  50% { box-shadow: 0 0 24px rgba(125,211,252,.14); }
}

/* Soft moving light behind the interface; never blocks clicks. */
[data-testid="stAppViewContainer"]::before {
  content: ""; position: fixed; z-index: 0; pointer-events: none;
  width: min(68vw, 760px); height: min(68vw, 760px); left: -18vw; top: 8vh;
  border-radius: 50%; filter: blur(85px);
  background: radial-gradient(circle, rgba(80,125,210,.20), rgba(80,125,210,0) 68%);
  animation: ambientDrift 18s ease-in-out infinite;
}
[data-testid="stAppViewContainer"]::after {
  content: ""; position: fixed; z-index: 0; pointer-events: none;
  width: min(62vw, 680px); height: min(62vw, 680px); right: -20vw; bottom: -18vh;
  border-radius: 50%; filter: blur(95px);
  background: radial-gradient(circle, rgba(151,105,220,.16), rgba(151,105,220,0) 70%);
  animation: ambientDrift 22s ease-in-out infinite reverse;
}

/* Each screen arrives with a soft focus-to-clear glide. */
[class*="st-key-page-"] { animation: panelArrive .9s var(--ease) both; }
[class*="st-key-page-"] .page-head { animation: riseT .8s var(--ease) .10s both; }
[class*="st-key-page-"] .page-sub { animation: riseT .8s var(--ease) .17s both; }
[class*="st-key-page-"] .card { transform-origin: center bottom; }
[class*="st-key-page-"] .card:nth-child(1) { animation-delay: .16s, 1.4s; }
[class*="st-key-page-"] .card:nth-child(2) { animation-delay: .25s, 1.5s; }
[class*="st-key-page-"] .card:nth-child(3) { animation-delay: .34s, 1.6s; }

/* Make the 3D model feel like it settles into the scene. */
[data-testid="stPlotlyChart"] {
  transform-origin: center center;
  animation: chartReveal 1.05s var(--ease) .18s both;
  transition: box-shadow .5s ease, border-color .5s ease;
}
[data-testid="stPlotlyChart"]:hover {
  border-color: rgba(125,211,252,.34);
  box-shadow: 0 18px 48px rgba(0,0,0,.28), 0 0 34px rgba(125,211,252,.08), inset 0 1px 0 rgba(255,255,255,.14);
}

/* Subtle hover response and a restrained glow on key actions. */
.stButton button, div[role="radiogroup"] label, .stSlider [role="slider"] {
  will-change: transform;
}
.st-key-play_btn button, .st-key-start_btn button { animation: breathe 3.8s ease-in-out infinite, statusGlow 4s ease-in-out infinite; }
.st-key-play_btn button:hover, .st-key-start_btn button:hover { transform: translateY(-4px) scale(1.012); }
.timer-card { animation: riseT .65s var(--ease) both; }
.note, .brief { transition: transform .45s var(--ease), border-color .45s ease, background .45s ease; }
.note:hover, .brief:hover { transform: translateY(-2px); border-color: rgba(125,211,252,.34); }

@media (prefers-reduced-motion: reduce) {
  html { scroll-behavior: auto; }
  [data-testid="stAppViewContainer"]::before, [data-testid="stAppViewContainer"]::after { animation: none !important; }
}
"""
# Inject CSS in its own HTML block. Keeping it separate from the video markup
# prevents Streamlit's Markdown parser from displaying the CSS as page text.
st.markdown("<style>" + BACKGROUND_CSS + CSS + "</style>", unsafe_allow_html=True)
# Add the video element separately; its fixed positioning keeps it behind the UI.
st.markdown(VIDEO_BACKGROUND_HTML, unsafe_allow_html=True)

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
    # Keep the complete structure inside the plot frame, even when it is wide or tall.
    min_x = min(b[0] for b in blocks) - 1.0
    max_x = max(b[0] for b in blocks) + 2.0
    min_y = min(b[1] for b in blocks) - 1.0
    max_y = max(b[1] for b in blocks) + 2.0
    min_z = -0.5
    max_z = max(b[2] for b in blocks) + 1.8
    fig.update_layout(
        scene=dict(
            xaxis={**hidden, "range": [min_x, max_x]},
            yaxis={**hidden, "range": [min_y, max_y]},
            zaxis={**hidden, "range": [min_z, max_z]},
            aspectmode="cube",
            camera=dict(eye=dict(x=1.55, y=1.55, z=1.15)),
            bgcolor="rgba(0,0,0,0)",
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=0, r=0, t=0, b=0),
        height=540,
        autosize=True,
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
        card = (
            '<div class="timer-card"><span class="pill done"><span class="dot"></span>Finished</span>'
            '<div class="timesup">Time\'s up<small>Press Reset time to go again.</small></div></div>'
        )
    else:
        paused = ss.status == "paused"
        cls = "timer-box"
        if paused:
            cls += " paused"
        elif secs <= 10:
            cls += " low"
        card = (
            f'<div class="timer-card"><span class="pill{" paused" if paused else ""}">'
            f'<span class="dot"></span>{"Paused" if paused else "Running"}</span>'
            f'<div class="{cls}">{clock}</div>'
            f'<div class="bar"><div style="transform:scaleX({frac:.4f})"></div></div></div>'
        )
    st.markdown(card, unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    if c1.button(
        "Resume" if ss.status == "paused" else "Pause",
        disabled=(ss.status == "finished"),
        key="pause_btn",
    ):
        with st.spinner("Updating timer..."):
            time.sleep(0.28)
            pause_or_resume()

    if c2.button("Reset time", key="reset_btn"):
        with st.spinner("Resetting timer..."):
            time.sleep(0.28)
            reset_timer()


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

ICON_CUBE = '<svg viewBox="0 0 24 24"><path d="M12 3l8 4.5v9L12 21l-8-4.5v-9L12 3z"/><path d="M12 12l8-4.5M12 12v9M12 12L4 7.5"/></svg>'
ICON_BARS = '<svg viewBox="0 0 24 24"><path d="M5 20v-6M12 20V9M19 20V4"/></svg>'
ICON_CLOCK = '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>'
ICON_LOGO = '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M8 15l4-7 4 7M9.5 12.5h5"/></svg>'


def feature_card(icon: str, title: str, text: str) -> str:
    return (f'<div class="card"><div class="icon">{icon}</div>'
            f'<div class="card-t">{title}</div><div class="card-d">{text}</div></div>')


def page_home():
    st.markdown(
        f'<div class="navbar"><div class="brand">{ICON_LOGO}<span>ROBO LAB</span></div>'
        '<div class="status"><span class="dot"></span>Systems online</div></div>'
        '<div class="hero"><span class="eyebrow">Interactive building challenge</span>'
        '<div class="stage"><div class="ring r1"></div><div class="ring r2"></div>'
        '<i class="shard s1"></i><i class="shard s2"></i><i class="shard s3"></i>'
        + ARM_SVG +
        '<span class="fb fb1"><i></i>Memorize</span>'
        '<span class="fb fb2"><i></i>Build</span>'
        '<span class="fb fb3"><i></i>Beat the clock</span></div>'
        '<div class="title">Robotic Arm<br>Building Game</div>'
        '<div class="lead">Study the structure in 3D, then build it from memory before the clock runs out.</div>'
        '</div>',
        unsafe_allow_html=True,
    )

    if st.button("Play", key="play_btn"):
        with st.spinner("Preparing your challenge..."):
            time.sleep(0.35)
            navigate("setup")

    st.markdown(
        '<div class="home-footnote">A quiet space to focus, memorize and build.</div>',
        unsafe_allow_html=True,
    )



DIFF_NOTES = {
    "Easy": "Low builds, up to 2 layers, in bright colors that are easy to tell apart.",
    "Medium": "Taller builds, up to 3 layers, in bright colors.",
    "Hard": "Up to 5 layers in near-identical shades. Look closely.",
}


def page_setup():
    st.markdown(
        '<div class="page-head">Game setup</div>'
        '<div class="page-sub">Choose how tough the challenge should be.</div>',
        unsafe_allow_html=True,
    )

    st.markdown('<div class="label">Difficulty</div>', unsafe_allow_html=True)
    st.radio("Difficulty", ["Easy", "Medium", "Hard"], key="difficulty",
             horizontal=True, label_visibility="collapsed")
    st.markdown(f'<div class="note">{DIFF_NOTES[ss.difficulty]}</div>', unsafe_allow_html=True)

    st.markdown('<div class="label">Time limit</div>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    c1.number_input("Minutes", min_value=0, max_value=59, step=1, key="minutes")
    c2.number_input("Seconds", min_value=0, max_value=59, step=1, key="seconds")

    st.markdown('<div class="label">Number of blocks</div>', unsafe_allow_html=True)
    st.slider("Number of blocks", min_value=4, max_value=9, key="num_blocks",
              label_visibility="collapsed")

    total = ss.minutes * 60 + ss.seconds
    no_time = total == 0
    if no_time:
        st.warning("Please set a time limit greater than 0.")

    st.markdown(
        '<div class="label">Mission brief</div>'
        '<div class="brief">'
        f'<div class="brief-row">Level<b>{ss.difficulty}</b></div>'
        f'<div class="brief-row">Time limit<b>{total // 60:02d}:{total % 60:02d}</b></div>'
        f'<div class="brief-row">Blocks<b>{ss.num_blocks}</b></div>'
        f'<div class="cubes">{"<i></i>" * ss.num_blocks}</div></div>',
        unsafe_allow_html=True,
    )

    st.write("")
    if st.button("Start game", disabled=no_time, key="start_btn"):
        with st.spinner("Building your 3D challenge..."):
            time.sleep(0.45)
            start_game()

    if st.button("Back", key="back_home_btn"):
        with st.spinner("Returning to welcome screen..."):
            time.sleep(0.28)
            navigate("home")


def page_game():
    limit = f"{int(ss.total) // 60:02d}:{int(ss.total) % 60:02d}"
    st.markdown(
        '<div class="page-head">Memorize the structure</div>'
        '<div class="page-sub">Study every angle, then rebuild it from memory.</div>'
        '<div class="grid3">'
        f'<div class="card"><div class="card-k">Level</div><div class="card-v">{ss.difficulty}</div></div>'
        f'<div class="card"><div class="card-k">Blocks</div><div class="card-v">{ss.num_blocks}</div></div>'
        f'<div class="card"><div class="card-k">Time limit</div><div class="card-v">{limit}</div></div>'
        '</div>',
        unsafe_allow_html=True,
    )

    timer_panel()

    blocks = build_structure(ss.num_blocks, ss.difficulty, ss.seed)
    st.plotly_chart(
        build_figure(blocks, ss.difficulty),
        key="structure_chart",
        use_container_width=True,
        config={"responsive": True, "displayModeBar": False, "scrollZoom": True},
    )

    st.markdown(
        '<div class="grid3">'
        + feature_card(ICON_CUBE, "Drag", "Rotate the view around the structure.")
        + feature_card(ICON_BARS, "Scroll", "Zoom in to check the small details.")
        + feature_card(ICON_CLOCK, "Right-drag", "Pan the structure across the frame.")
        + '</div>',
        unsafe_allow_html=True,
    )

    if st.button("Back to setup", key="back_setup_btn"):
        with st.spinner("Opening game settings..."):
            time.sleep(0.28)
            navigate("setup")


PAGES = {"home": page_home, "setup": page_setup, "game": page_game}


def set_direction():
    """Tells the CSS which way to glide (forward or back)."""
    st.markdown(f"<style>:root {{ --dir: {ss.direction}; }}</style>", unsafe_allow_html=True)


if ss.page == "leave":
    # Phase 1: the old page glides out.
    set_direction()
    with st.container(key=f"leave-{ss.nav_from}"):
        PAGES[ss.nav_from]()
    time.sleep(0.5)
    if ss.nav_to == "game":
        ss.end_ts = time.time() + ss.remaining   # start the clock when the game page arrives
    ss.page = ss.nav_to
    st.rerun()
else:
    # Phase 2: the new page glides in.
    set_direction()
    with st.container(key=f"page-{ss.page}"):
        PAGES[ss.page]()
