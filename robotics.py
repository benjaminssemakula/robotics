"""
Robotic Arm Building Game  (Streamlit, pure black crystal-glass theme)

Run with:
    pip install streamlit plotly
    streamlit run robotic_arm_game.py

Needs Streamlit 1.39+ (st.fragment for the countdown, container keys for page animations).
Optional: put background.mp4 next to this file for a video background.
Optional .streamlit/config.toml so sliders and inputs match the black theme:
    [theme]
    base = "dark"
    primaryColor = "#ffffff"
    backgroundColor = "#000000"
"""

import base64
import math
import random
import time
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Robotic Arm Building Game",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ----------------------------------------------------------------------------
# VIDEO BACKGROUND (optional). Keep background.mp4 in the same folder as this file.
# ----------------------------------------------------------------------------
VIDEO_PATH = Path(__file__).resolve().parent / "background.mp4"


@st.cache_data(show_spinner=False)
def load_background_html() -> str:
    overlay = '<div id="app-video-overlay"></div>'
    if not VIDEO_PATH.is_file():
        return overlay
    data = base64.b64encode(VIDEO_PATH.read_bytes()).decode("utf-8")
    return (
        '<video id="app-video-background" autoplay muted loop playsinline preload="auto">'
        f'<source src="data:video/mp4;base64,{data}" type="video/mp4"></video>' + overlay
    )


BACKGROUND_CSS = """
.stApp { position: relative !important; isolation: isolate !important; background: #000 !important; }
[data-testid="stAppViewContainer"], [data-testid="stMain"], [data-testid="stHeader"] {
    background: transparent !important; position: relative !important; z-index: 1 !important;
}
#app-video-background {
    position: fixed !important; inset: 0 !important; width: 100vw !important; height: 100vh !important;
    object-fit: cover !important; z-index: -2 !important; pointer-events: none !important;
}
/* pure black veil: no blue tint anywhere */
#app-video-overlay { position: fixed !important; inset: 0 !important; z-index: -1 !important; pointer-events: none !important; background: rgba(0,0,0,.66); }
.block-container { position: relative !important; z-index: 2 !important; }
"""

# ----------------------------------------------------------------------------
# Crystal glass styling
# Moving parts use only transform / opacity / translate / scale / filter on the panel,
# so the browser keeps everything smooth.
# ----------------------------------------------------------------------------
CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

:root {
    --ink: #f5f5f7; --muted: #a1a1a6;
    --ease: cubic-bezier(.22, 1, .36, 1); --spring: cubic-bezier(.34, 1.56, .64, 1);
    --font: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'SF Pro Text', Inter, 'Segoe UI', system-ui, sans-serif;
    --fill: linear-gradient(150deg, rgba(255,255,255,.15), rgba(255,255,255,.04) 48%, rgba(255,255,255,.09));
    --rim: inset 0 1px 0 rgba(255,255,255,.42), inset 0 -1px 0 rgba(255,255,255,.06), inset 0 0 24px rgba(255,255,255,.04);
    --edge: linear-gradient(140deg, rgba(255,255,255,.8), rgba(255,255,255,.07) 28%, rgba(255,255,255,.03) 68%, rgba(255,255,255,.42));
}

/* ---------- keyframes ---------- */
@keyframes pageIn   { from { opacity: 0; transform: translate3d(calc(var(--dir, 1) * 64px), 12px, 0) scale(.97); filter: blur(12px); } to { opacity: 1; transform: none; filter: none; } }
@keyframes glideOut { from { opacity: 1; transform: none; filter: none; } to { opacity: 0; transform: translate3d(calc(var(--dir, 1) * -64px), -10px, 0) scale(.97); filter: blur(12px); } }
@keyframes rise     { from { opacity: 0; transform: translate3d(0, 22px, 0); } to { opacity: 1; transform: none; } }
@keyframes riseT    { from { opacity: 0; translate: 0 26px; } to { opacity: 1; translate: 0 0; } }
@keyframes reveal   { from { opacity: 0; transform: translate3d(0, 18px, 0) scale(.985); filter: blur(6px); } to { opacity: 1; transform: none; filter: none; } }
@keyframes idleFloat{ 0%,100% { translate: 0 0; } 50% { translate: 0 -6px; } }
@keyframes floatY   { 0%,100% { transform: translate3d(0,0,0); } 50% { transform: translate3d(0,-12px,0); } }
@keyframes floatT   { 0%,100% { translate: 0 0; } 50% { translate: 0 -14px; } }
@keyframes tumble   { from { rotate: 0deg; } to { rotate: 360deg; } }
@keyframes spin     { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
@keyframes spinRev  { from { transform: rotate(360deg); } to { transform: rotate(0deg); } }
@keyframes swingA   { from { transform: rotate(-7deg); }  to { transform: rotate(9deg); } }
@keyframes swingB   { from { transform: rotate(-10deg); } to { transform: rotate(14deg); } }
@keyframes swingC   { from { transform: rotate(-8deg); }  to { transform: rotate(8deg); } }
@keyframes breathe  { 0%,100% { scale: 1; } 50% { scale: 1.025; } }
@keyframes halo     { from { transform: scale(1); opacity: .6; } to { transform: scale(1.16, 1.55); opacity: 0; } }
@keyframes softPulse{ 0%,100% { opacity: 1; } 50% { opacity: .45; } }
@keyframes lowPulse { 0%,100% { transform: scale(1); opacity: 1; } 50% { transform: scale(1.05); opacity: .8; } }
@keyframes pop      { from { opacity: 0; transform: scale(.85); } to { opacity: 1; transform: scale(1); } }
@keyframes cubeIn   { from { opacity: 0; transform: scale(.4) translateY(10px); } to { opacity: 1; transform: none; } }
@keyframes drift    { 0%,100% { transform: translate3d(-3%,-2%,0) scale(1); opacity: .5; } 50% { transform: translate3d(3%,2%,0) scale(1.12); opacity: 1; } }
@keyframes lens     { from { transform: scale(.4); opacity: .95; } to { transform: scale(11); opacity: 0; } }
@keyframes bloom    { from { opacity: 1; } to { opacity: 0; } }
@keyframes loadingAppear { from { opacity: 0; transform: translateY(7px) scale(.985); } to { opacity: 1; transform: none; } }

/* ---------- page shell ---------- */
html { scroll-behavior: smooth; }
/* Streamlit dims old elements while it reruns, which makes page changes flicker */
[data-stale="true"], .stale-element { opacity: 1 !important; transition: none !important; }
#MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"] { visibility: hidden; }
.block-container { width: min(100% - 3rem, 1320px); max-width: 1320px; padding-top: clamp(1rem, 3vh, 2.2rem); padding-bottom: 2.5rem; }
[data-testid="stElementContainer"]:has(style) { display: none; }
/* the invisible script frame must not take space */
[data-testid="stElementContainer"]:has(iframe[height="0"]) { position: absolute; width: 0; height: 0; overflow: hidden; opacity: 0; pointer-events: none; }

html, body, .stApp, .stApp button, .stApp input { font-family: var(--font); }
.stApp p, .stApp label, .stApp li { font-family: var(--font); font-size: 1rem; color: var(--ink); }

/* ---------- crystal edge: a bright, gradient rim drawn around every glass surface ---------- */
[class*="st-key-page-"], [class*="st-key-leave-"], .card, .timer-card, .brief, .navbar, .stButton button, div[role="radiogroup"] label { position: relative; }
[class*="st-key-page-"]::before, [class*="st-key-leave-"]::before, .card::before, .timer-card::before, .brief::before, .navbar::before,
.stButton button::before, div[role="radiogroup"] label::before {
    content: ""; position: absolute; inset: 0; border-radius: inherit; padding: 1px; pointer-events: none;
    background: var(--edge);
    -webkit-mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0); -webkit-mask-composite: xor;
    mask: linear-gradient(#000 0 0) content-box exclude, linear-gradient(#000 0 0);
}
/* specular light that follows the pointer */
[class*="st-key-page-"]::after, .card::after, .timer-card::after, .brief::after, .stButton button::after, div[role="radiogroup"] label::after {
    content: ""; position: absolute; inset: 0; border-radius: inherit; pointer-events: none; opacity: 0; transition: opacity .5s ease;
    background: radial-gradient(260px circle at var(--mx, 50%) var(--my, 0%), rgba(255,255,255,.16), transparent 65%);
}
[class*="st-key-page-"]:hover::after, .card:hover::after, .timer-card:hover::after, .brief:hover::after,
.stButton button:hover::after, div[role="radiogroup"] label:hover::after { opacity: 1; }

/* ---------- glass panel (every page) ---------- */
[class*="st-key-page-"], [class*="st-key-leave-"] {
    width: 100%; box-sizing: border-box; padding: clamp(1.15rem, 3vw, 2.2rem); border-radius: 34px; will-change: transform, opacity;
    background: var(--fill), rgba(8,8,8,.38);
    -webkit-backdrop-filter: blur(40px) saturate(190%); backdrop-filter: blur(40px) saturate(190%);
    box-shadow: 0 40px 90px rgba(0,0,0,.7), var(--rim);
}
[class*="st-key-page-"]  { animation: pageIn .85s var(--ease) backwards; }
[class*="st-key-leave-"] { animation: glideOut .45s cubic-bezier(.55, 0, .8, .3) both; pointer-events: none; }
[class*="st-key-page-"] > * { animation: rise .9s var(--ease) backwards; }
[class*="st-key-page-"] > *:nth-child(1) { animation-delay: .05s; }
[class*="st-key-page-"] > *:nth-child(2) { animation-delay: .10s; }
[class*="st-key-page-"] > *:nth-child(3) { animation-delay: .15s; }
[class*="st-key-page-"] > *:nth-child(4) { animation-delay: .20s; }
[class*="st-key-page-"] > *:nth-child(5) { animation-delay: .25s; }
[class*="st-key-page-"] > *:nth-child(n+6) { animation-delay: .30s; }
/* the welcome screen floats directly over the background */
.st-key-page-home, .st-key-leave-home { background: transparent !important; box-shadow: none !important; -webkit-backdrop-filter: none !important; backdrop-filter: none !important; padding-top: .5rem !important; }
.st-key-page-home::before, .st-key-page-home::after, .st-key-leave-home::before, .st-key-leave-home::after { display: none !important; }

/* ---------- cards ---------- */
.grid3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: .8rem; perspective: 900px; margin: .4rem 0 .8rem; }
.card {
    overflow: hidden; padding: 1.1rem 1rem 1rem; border-radius: 22px;
    background: var(--fill), rgba(0,0,0,.25); box-shadow: 0 12px 34px rgba(0,0,0,.45), var(--rim);
    transition: transform .6s var(--spring), box-shadow .6s ease;
    animation: riseT .9s var(--ease) backwards, idleFloat 7s ease-in-out infinite;
    animation-delay: calc(.2s + var(--i, 0) * .1s), calc(1.4s + var(--i, 0) * .1s);
    animation-duration: .9s, calc(6s + var(--i, 0) * .9s);
}
.card:hover { transform: translateY(-8px) rotateX(5deg); box-shadow: 0 26px 54px rgba(0,0,0,.6), 0 0 40px rgba(255,255,255,.06), var(--rim); }
.card:nth-child(1) { --i: 0; } .card:nth-child(2) { --i: 1; } .card:nth-child(3) { --i: 2; }
.icon { width: 44px; height: 44px; display: grid; place-items: center; border-radius: 14px; margin-bottom: .8rem; background: var(--fill); box-shadow: var(--rim); }
.icon svg { width: 22px; height: 22px; stroke: #fff; fill: none; stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round; }
.card-t { font-weight: 600; color: #fff; margin-bottom: .25rem; letter-spacing: -.01em; }
.card-d { font-size: .85rem; line-height: 1.5; color: var(--muted); font-weight: 300; }
.card-k { font-size: .72rem; font-weight: 600; letter-spacing: .1em; text-transform: uppercase; color: var(--muted); margin-bottom: .35rem; }
.card-v { font-size: 1.7rem; font-weight: 300; letter-spacing: -.02em; color: #fff; font-variant-numeric: tabular-nums; }

/* ---------- welcome ---------- */
.navbar { display: flex; justify-content: space-between; align-items: center; padding: .55rem .6rem .55rem 1rem; border-radius: 999px; margin-bottom: 1.4rem; background: var(--fill), rgba(0,0,0,.3); box-shadow: 0 10px 30px rgba(0,0,0,.4), var(--rim); -webkit-backdrop-filter: blur(24px) saturate(180%); backdrop-filter: blur(24px) saturate(180%); }
.brand { display: flex; align-items: center; gap: .6rem; font-weight: 600; letter-spacing: .04em; color: #fff; font-size: .95rem; }
.brand svg { width: 22px; height: 22px; stroke: #fff; fill: none; stroke-width: 1.7; stroke-linecap: round; stroke-linejoin: round; }
.status { display: inline-flex; align-items: center; gap: .5rem; padding: .35rem .85rem; border-radius: 999px; font-size: .74rem; font-weight: 500; letter-spacing: .06em; color: #c8f7d8; background: rgba(134,239,172,.08); border: 1px solid rgba(134,239,172,.28); }
.dot { width: 8px; height: 8px; border-radius: 50%; background: #86efac; box-shadow: 0 0 10px #86efac; animation: softPulse 1.6s ease-in-out infinite; }
.hero { text-align: center; }
.eyebrow { display: inline-block; padding: .38rem .95rem; border-radius: 999px; font-size: .78rem; font-weight: 500; letter-spacing: .04em; color: #e8e8ed; background: var(--fill); border: 1px solid rgba(255,255,255,.16); box-shadow: var(--rim); }
.stage { position: relative; display: flex; justify-content: center; align-items: center; min-height: clamp(210px, 31vh, 330px); margin: .2rem 0 .1rem; }
.arm { position: relative; z-index: 2; width: min(290px, 48vw); max-height: 260px; display: block; animation: floatY 6s ease-in-out infinite; }
.arm rect { fill: url(#gl); stroke: rgba(255,255,255,.55); stroke-width: 1.2; }
.arm circle { fill: url(#ac); }
.a1 { transform-origin: 120px 124px; animation: swingA 5.5s ease-in-out infinite alternate; }
.a2 { transform-origin: 120px 58px;  animation: swingB 4.3s ease-in-out infinite alternate; }
.a3 { transform-origin: 190px 58px;  animation: swingC 2.6s ease-in-out infinite alternate; }
.c1 { animation: floatY 5s ease-in-out infinite; }
.c2 { animation: floatY 7s ease-in-out -2s infinite; }
.ring { position: absolute; left: 50%; top: 50%; aspect-ratio: 1; border-radius: 50%; translate: -50% -50%; pointer-events: none; }
.r1 { width: min(330px, 86%); border: 1px solid rgba(255,255,255,.16); animation: spin 22s linear infinite; }
.r2 { width: min(430px, 100%); border: 1px dashed rgba(255,255,255,.1); animation: spinRev 34s linear infinite; }
.r1::after, .r2::after { content: ""; position: absolute; top: -5px; left: 50%; width: 10px; height: 10px; margin-left: -5px; border-radius: 50%; background: #fff; box-shadow: 0 0 16px #fff; }
.r2::after { background: #bdbdc2; box-shadow: 0 0 16px #bdbdc2; top: auto; bottom: -5px; }
.shard { position: absolute; border-radius: 12px; background: linear-gradient(135deg, rgba(255,255,255,.28), rgba(255,255,255,.04)); border: 1px solid rgba(255,255,255,.3); box-shadow: 0 10px 30px rgba(0,0,0,.5), inset 0 1px 0 rgba(255,255,255,.4); pointer-events: none; }
.s1 { width: 46px; height: 46px; left: 9%; top: 52%; animation: floatT 8s ease-in-out infinite, tumble 26s linear infinite; }
.s2 { width: 30px; height: 30px; right: 14%; top: 8%; border-radius: 9px; animation: floatT 6s ease-in-out -2s infinite, tumble 20s linear infinite reverse; }
.s3 { width: 22px; height: 22px; right: 8%; bottom: 8%; border-radius: 7px; animation: floatT 7s ease-in-out -4s infinite, tumble 30s linear infinite; }
.fb { position: absolute; z-index: 3; display: inline-flex; align-items: center; gap: .5rem; padding: .5rem .95rem; border-radius: 999px; font-size: .82rem; font-weight: 500; color: #fff; background: var(--fill), rgba(0,0,0,.3); border: 1px solid rgba(255,255,255,.2); box-shadow: 0 12px 30px rgba(0,0,0,.45), var(--rim); -webkit-backdrop-filter: blur(14px); backdrop-filter: blur(14px); }
.fb i { width: 7px; height: 7px; border-radius: 50%; background: #fff; box-shadow: 0 0 10px #fff; }
.fb1 { left: 0; top: 14%; animation: floatT 6s ease-in-out infinite; }
.fb2 { right: 0; top: 36%; animation: floatT 7s ease-in-out -2s infinite; }
.fb3 { left: 4%; bottom: 6%; animation: floatT 8s ease-in-out -4s infinite; }
.title { font-size: clamp(2.1rem, 7.6vw, 3.4rem); font-weight: 600; line-height: 1.06; letter-spacing: -.03em; margin: .6rem 0 .9rem; background: linear-gradient(120deg, #ffffff 25%, #9a9aa0 100%); -webkit-background-clip: text; background-clip: text; -webkit-text-fill-color: transparent; }
.lead { color: var(--muted); font-size: 1.06rem; line-height: 1.6; max-width: 31rem; margin: 0 auto 1.6rem; font-weight: 300; }
.home-footnote { margin: .7rem 0 .2rem; text-align: center; color: rgba(235,235,245,.5); font-size: .8rem; letter-spacing: .02em; }

/* ---------- headings, labels, notes ---------- */
.page-head { font-size: clamp(1.5rem, 5vw, 2rem); font-weight: 600; letter-spacing: -.02em; color: #fff; margin-bottom: .25rem; }
.page-sub { color: var(--muted); font-weight: 300; margin-bottom: 1rem; }
.label { font-size: .78rem; font-weight: 600; letter-spacing: .06em; color: var(--muted); margin: 1.3rem 0 .6rem; }
.note { padding: .75rem 1rem; margin-top: .7rem; border-radius: 16px; font-size: .92rem; color: #d1d1d6; font-weight: 300; background: rgba(255,255,255,.05); border: 1px solid rgba(255,255,255,.12); border-left: 3px solid #fff; animation: riseT .6s var(--ease) backwards; }
.brief { padding: .4rem 1rem; border-radius: 20px; background: var(--fill), rgba(0,0,0,.25); box-shadow: var(--rim); }
.brief-row { display: flex; justify-content: space-between; padding: .6rem 0; font-size: .95rem; color: var(--muted); }
.brief-row + .brief-row { border-top: 1px solid rgba(255,255,255,.08); }
.brief-row b { font-weight: 500; color: #fff; font-variant-numeric: tabular-nums; }
.cubes { display: flex; flex-wrap: wrap; gap: .5rem; justify-content: center; padding: 1rem 0 .2rem; min-height: 3.4rem; }
.cubes i { width: 24px; height: 24px; border-radius: 8px; background: linear-gradient(135deg, rgba(255,255,255,.8), rgba(255,255,255,.25)); border: 1px solid rgba(255,255,255,.5); box-shadow: 0 6px 16px rgba(0,0,0,.5), inset 0 1px 0 rgba(255,255,255,.6); animation: cubeIn .6s var(--ease) backwards; }
.cubes i:nth-child(even) { background: linear-gradient(135deg, rgba(190,190,196,.7), rgba(255,255,255,.12)); }
.cubes i:nth-child(1) { animation-delay: .05s; } .cubes i:nth-child(2) { animation-delay: .1s; } .cubes i:nth-child(3) { animation-delay: .15s; }
.cubes i:nth-child(4) { animation-delay: .2s; }  .cubes i:nth-child(5) { animation-delay: .25s; } .cubes i:nth-child(6) { animation-delay: .3s; }
.cubes i:nth-child(7) { animation-delay: .35s; } .cubes i:nth-child(8) { animation-delay: .4s; }  .cubes i:nth-child(9) { animation-delay: .45s; }

/* ---------- timer ---------- */
.timer-card { text-align: center; padding: 1.1rem 1rem .9rem; margin: .2rem 0 .8rem; border-radius: 26px; background: var(--fill), rgba(0,0,0,.25); box-shadow: 0 14px 40px rgba(0,0,0,.45), var(--rim); animation: riseT .65s var(--ease) both; }
.pill { display: inline-flex; align-items: center; gap: .5rem; padding: .35rem .85rem; border-radius: 999px; font-size: .74rem; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; background: rgba(255,255,255,.07); border: 1px solid rgba(255,255,255,.16); color: #e5e5ea; }
.pill.paused .dot { background: #fde68a; box-shadow: 0 0 10px #fde68a; }
.pill.done .dot { background: #fda4af; box-shadow: 0 0 10px #fda4af; animation: none; }
.timer-box { text-align: center; font-size: clamp(3.2rem, 14vw, 5.6rem); font-weight: 200; letter-spacing: -.02em; font-variant-numeric: tabular-nums; color: #fff; text-shadow: 0 0 40px rgba(255,255,255,.4); padding: .3rem 0 .2rem; }
.timer-box.paused { color: #fde68a; text-shadow: 0 0 40px rgba(253,230,138,.4); animation: softPulse 1.8s ease-in-out infinite; }
.timer-box.low { color: #fda4af; text-shadow: 0 0 40px rgba(251,113,133,.55); animation: lowPulse 1s ease-in-out infinite; }
.bar { height: 6px; border-radius: 999px; background: rgba(255,255,255,.1); overflow: hidden; margin: .3rem .4rem; }
.bar > div { height: 100%; width: 100%; transform-origin: left; border-radius: 999px; background: linear-gradient(90deg, #fff, #9a9aa0); transition: transform 1s linear; }
.timesup { text-align: center; font-size: clamp(2rem, 8vw, 3.2rem); font-weight: 600; letter-spacing: -.02em; color: #ffd4da; padding: 1.3rem .8rem; margin: .8rem 0 .2rem; border-radius: 22px; background: linear-gradient(145deg, rgba(251,113,133,.2), rgba(251,113,133,.05)); border: 1px solid rgba(251,113,133,.45); box-shadow: 0 20px 60px rgba(251,113,133,.18), inset 0 1px 0 rgba(255,255,255,.2); animation: pop .7s var(--ease) both; }
.timesup small { display: block; font-size: .9rem; font-weight: 300; color: #ffc2cb; margin-top: .5rem; }

/* ---------- buttons ---------- */
.stButton button {
    overflow: hidden; width: 100%; padding: .85rem 1rem; border-radius: 18px; color: var(--ink); border: none;
    background: var(--fill), rgba(0,0,0,.25); box-shadow: 0 10px 30px rgba(0,0,0,.45), var(--rim);
    transition: transform .6s var(--spring), box-shadow .5s ease, background .4s ease;
}
.stButton button p { font-size: 1rem; font-weight: 500; letter-spacing: .01em; color: inherit; margin: 0; }
.stButton button:hover:not(:disabled) { transform: translateY(-3px) scale(1.01); box-shadow: 0 18px 44px rgba(0,0,0,.55), 0 0 30px rgba(255,255,255,.07), var(--rim); }
.stButton button:active:not(:disabled) { transform: scale(.95); transition-duration: .15s; }
.stButton button:focus-visible { outline: 2px solid rgba(255,255,255,.8); outline-offset: 4px; }
.stButton button:disabled { opacity: .4; }
/* primary buttons: bright polished crystal */
.st-key-play_btn button, .st-key-start_btn button {
    color: #000; background: linear-gradient(180deg, rgba(255,255,255,.97), rgba(212,212,216,.92));
    box-shadow: 0 14px 44px rgba(255,255,255,.14), inset 0 1px 0 #fff, inset 0 -2px 6px rgba(0,0,0,.14);
    animation: breathe 3.8s ease-in-out infinite;
}
.st-key-play_btn button p, .st-key-start_btn button p { color: #000; font-weight: 600; }
.st-key-play_btn button:hover:not(:disabled), .st-key-start_btn button:hover:not(:disabled) { box-shadow: 0 20px 60px rgba(255,255,255,.24), inset 0 1px 0 #fff, inset 0 -2px 6px rgba(0,0,0,.14); }
.st-key-play_btn { width: 100%; display: flex; justify-content: center; }
.st-key-play_btn .stButton { position: relative; width: min(460px, 100%); display: flex; justify-content: center; margin: .4rem auto .6rem; }
.st-key-play_btn button { min-height: 4.4rem; padding: 1.3rem 1.5rem; border-radius: 26px; }
.st-key-play_btn button p { font-size: 1.3rem; font-weight: 600; letter-spacing: .14em; text-transform: uppercase; }
.st-key-play_btn button p::before { content: ""; display: inline-block; vertical-align: middle; margin: -.15rem .9rem 0 0; border-left: 15px solid #000; border-top: 9px solid transparent; border-bottom: 9px solid transparent; }
.st-key-play_btn .stButton::before, .st-key-play_btn .stButton::after { content: ""; position: absolute; left: 50%; top: 0; translate: -50% 0; width: min(460px, 100%); height: 100%; border-radius: 26px; border: 2px solid rgba(255,255,255,.45); pointer-events: none; animation: halo 2.8s ease-out infinite; }
.st-key-play_btn .stButton::after { animation-delay: 1.4s; }
.st-key-start_btn button { min-height: 3.6rem; }
.st-key-back_home_btn button, .st-key-back_setup_btn button { background: transparent; box-shadow: none; }
.st-key-back_home_btn button p, .st-key-back_setup_btn button p { color: var(--muted); }

/* loading state */
[data-testid="stSpinner"] { display: flex; align-items: center; justify-content: center; padding: .65rem 1rem; margin: .35rem 0 .65rem; border: 1px solid rgba(255,255,255,.18); border-radius: 16px; background: var(--fill), rgba(0,0,0,.45); box-shadow: 0 8px 28px rgba(0,0,0,.4), var(--rim); animation: loadingAppear .28s var(--ease) both; }
[data-testid="stSpinner"] p { color: #e5e5ea !important; font-size: .88rem !important; }
[data-testid="stSpinner"] svg { stroke: #fff !important; }

/* ---------- inputs ---------- */
div[role="radiogroup"] { gap: .55rem; }
div[role="radiogroup"] label { flex: 1; justify-content: center; padding: .7rem 1rem; border-radius: 16px; cursor: pointer; background: rgba(255,255,255,.05); transition: transform .5s var(--spring), background .4s ease, box-shadow .45s ease; }
div[role="radiogroup"] label > div:first-child { display: none; }
div[role="radiogroup"] label:hover { background: rgba(255,255,255,.1); transform: translateY(-2px); }
div[role="radiogroup"] label:active { transform: scale(.96); transition-duration: .15s; }
div[role="radiogroup"] label:has(input:checked) { background: var(--fill), rgba(255,255,255,.2); box-shadow: 0 8px 28px rgba(255,255,255,.1), var(--rim); }
div[role="radiogroup"] label p { font-weight: 500; }
div[data-baseweb="input"], div[data-baseweb="base-input"] { background: rgba(255,255,255,.06); border-radius: 14px; }
div[data-baseweb="input"] { border: 1px solid rgba(255,255,255,.16); transition: border-color .3s ease, box-shadow .3s ease; }
div[data-baseweb="input"]:focus-within { border-color: rgba(255,255,255,.7); box-shadow: 0 0 0 3px rgba(255,255,255,.12); }
.stNumberInput input { font-size: 1.1rem; font-weight: 500; color: #fff; }
.stNumberInput button { background: rgba(255,255,255,.06); }
[data-testid="stSliderThumbValue"] { font-weight: 600; color: #fff; }
[data-testid="stAlert"] { border-radius: 16px; border: 1px solid rgba(253,230,138,.4); background: rgba(253,230,138,.08); }

/* 3D view frame */
[data-testid="stPlotlyChart"] { width: 100% !important; max-width: 100%; min-width: 0; border-radius: 24px; overflow: hidden; border: 1px solid rgba(255,255,255,.14); background: linear-gradient(160deg, rgba(255,255,255,.07), rgba(255,255,255,.015)); box-shadow: inset 0 1px 0 rgba(255,255,255,.14); animation: reveal 1.05s var(--ease) .18s backwards; transition: box-shadow .5s ease, border-color .5s ease; }
[data-testid="stPlotlyChart"] > div { width: 100% !important; }
[data-testid="stPlotlyChart"]:hover { border-color: rgba(255,255,255,.3); box-shadow: 0 18px 48px rgba(0,0,0,.5), inset 0 1px 0 rgba(255,255,255,.2); }

/* soft neutral light drifting behind the interface (never blocks clicks) */
[data-testid="stAppViewContainer"]::before, [data-testid="stAppViewContainer"]::after { content: ""; position: fixed; z-index: 0; pointer-events: none; border-radius: 50%; filter: blur(90px); }
[data-testid="stAppViewContainer"]::before { width: min(68vw, 760px); height: min(68vw, 760px); left: -18vw; top: 8vh; background: radial-gradient(circle, rgba(255,255,255,.07), transparent 68%); animation: drift 18s ease-in-out infinite; }
[data-testid="stAppViewContainer"]::after { width: min(62vw, 680px); height: min(62vw, 680px); right: -20vw; bottom: -18vh; background: radial-gradient(circle, rgba(255,255,255,.05), transparent 70%); animation: drift 22s ease-in-out infinite reverse; }

/* ---------- jelly cursor, bubbles and click effects (layer is created by the script below) ---------- */
#fx-layer { position: fixed; inset: 0; z-index: 99999; pointer-events: none; overflow: hidden; }
.bubble, .fx-bubble {
    border-radius: 50%; border: 1px solid rgba(255,255,255,.5);
    background: radial-gradient(circle at 30% 28%, rgba(255,255,255,.95) 0, rgba(255,255,255,.35) 18%, rgba(255,255,255,.06) 55%, rgba(255,255,255,.22) 100%);
    box-shadow: inset 0 -3px 6px rgba(255,255,255,.2), 0 4px 14px rgba(0,0,0,.35), 0 0 12px rgba(255,255,255,.12);
}
.fx-bubble { position: absolute; will-change: transform, opacity; animation: bubble var(--t, 1.4s) cubic-bezier(.2,.7,.3,1) forwards; }
@keyframes bubble {
    0%   { transform: translate(-50%,-50%) scale(.2); opacity: 0; }
    14%  { transform: translate(calc(-50% + var(--dx) * .12), calc(-50% + var(--dy) * .12)) scale(1.3,.78); opacity: 1; }
    28%  { transform: translate(calc(-50% + var(--dx) * .28), calc(-50% + var(--dy) * .28)) scale(.88,1.14); }
    45%  { transform: translate(calc(-50% + var(--dx) * .5),  calc(-50% + var(--dy) * .5))  scale(1.06,.96); opacity: .95; }
    80%  { opacity: .7; }
    100% { transform: translate(calc(-50% + var(--dx)), calc(-50% + var(--dy))) scale(1.45); opacity: 0; }
}
#fx-jelly {
    position: absolute; left: 0; top: 0; width: 38px; height: 38px; margin: -19px 0 0 -19px; border-radius: 50%; opacity: 0;
    background: radial-gradient(circle at 32% 28%, rgba(255,255,255,.55), rgba(255,255,255,.12) 40%, rgba(255,255,255,.03) 70%);
    border: 1px solid rgba(255,255,255,.38);
    box-shadow: inset 0 2px 6px rgba(255,255,255,.45), inset 0 -6px 14px rgba(255,255,255,.1), 0 8px 24px rgba(0,0,0,.35);
    -webkit-backdrop-filter: blur(2px) saturate(170%); backdrop-filter: blur(2px) saturate(170%);
    transition: opacity .4s ease, width .55s var(--spring), height .55s var(--spring), margin .55s var(--spring), scale .35s var(--spring);
}
#fx-jelly.on { opacity: 1; }
#fx-jelly.hot { width: 64px; height: 64px; margin: -32px 0 0 -32px; }
#fx-jelly.press { scale: .68; }
.fx-ripple { position: absolute; width: 20px; height: 20px; margin: -10px 0 0 -10px; border-radius: 50%; border: 1.5px solid rgba(255,255,255,.8); background: radial-gradient(circle, rgba(255,255,255,.26), transparent 70%); box-shadow: 0 0 30px rgba(255,255,255,.22), inset 0 0 12px rgba(255,255,255,.35); animation: lens 1.1s var(--ease) both; }
.fx-ripple.big { animation-duration: 1.4s; }
@keyframes lens {
    0%   { transform: scale(.3); opacity: .95; }
    30%  { transform: scale(5.6,4.5); opacity: .8; }
    50%  { transform: scale(4.8,5.6); opacity: .6; }
    100% { transform: scale(8.5); opacity: 0; }
}
.fx-bloom { position: absolute; inset: 0; background: radial-gradient(circle at var(--bx) var(--by), rgba(255,255,255,.16), transparent 45%); animation: bloom .9s ease-out forwards; }

/* ---------- loading screen between pages ---------- */
.loader { position: fixed; inset: 0; z-index: 9998; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 1.3rem;
    background: radial-gradient(circle at 50% 45%, rgba(255,255,255,.07), rgba(0,0,0,.92) 70%), rgba(0,0,0,.7);
    -webkit-backdrop-filter: blur(30px) saturate(180%); backdrop-filter: blur(30px) saturate(180%); }
.loader.in  { animation: loaderIn .45s var(--ease) both; }
.loader.out { animation: loaderOut .85s var(--ease) .3s both; pointer-events: none; }
@keyframes loaderIn  { from { opacity: 0; } to { opacity: 1; } }
@keyframes loaderOut { from { opacity: 1; visibility: visible; } to { opacity: 0; visibility: hidden; } }
.jelly-wrap { position: relative; width: 130px; height: 150px; }
.jelly { position: absolute; left: 17px; top: 24px; width: 96px; height: 96px; border: 1px solid rgba(255,255,255,.55);
    background: radial-gradient(circle at 30% 25%, rgba(255,255,255,.95), rgba(255,255,255,.35) 22%, rgba(255,255,255,.07) 56%, rgba(255,255,255,.2) 100%);
    box-shadow: inset 0 -10px 24px rgba(255,255,255,.18), inset 0 8px 18px rgba(255,255,255,.5), 0 24px 60px rgba(0,0,0,.6), 0 0 60px rgba(255,255,255,.12);
    animation: blob 4s ease-in-out infinite, jiggle 1.3s ease-in-out infinite; }
@keyframes blob {
    0%,100% { border-radius: 50% 50% 50% 50% / 55% 55% 45% 45%; }
    25% { border-radius: 58% 42% 52% 48% / 48% 56% 44% 52%; }
    50% { border-radius: 44% 56% 46% 54% / 56% 44% 56% 44%; }
    75% { border-radius: 52% 48% 58% 42% / 44% 52% 48% 56%; }
}
@keyframes jiggle {
    0%,100% { transform: translateY(0) scale(1,1); }
    20% { transform: translateY(8px) scale(1.14,.86); }
    40% { transform: translateY(-14px) scale(.9,1.12); }
    60% { transform: translateY(2px) scale(1.06,.95); }
    80% { transform: translateY(-3px) scale(.98,1.03); }
}
.jelly-shadow { position: absolute; left: 30px; bottom: 6px; width: 70px; height: 10px; border-radius: 50%; background: rgba(255,255,255,.2); filter: blur(6px); animation: shadowPulse 1.3s ease-in-out infinite; }
@keyframes shadowPulse { 0%,100% { transform: scale(1); opacity: .6; } 40% { transform: scale(.6); opacity: .3; } 20% { transform: scale(1.15); opacity: .7; } }
.jelly-wrap .bubble { position: absolute; bottom: 70px; opacity: 0; animation: bubbleUp 2.6s ease-in infinite; }
.jelly-wrap .b1 { left: 8px;  width: 14px; height: 14px; }
.jelly-wrap .b2 { right: 6px; width: 9px;  height: 9px;  animation-delay: .9s; }
.jelly-wrap .b3 { left: 58px; width: 11px; height: 11px; animation-delay: 1.7s; }
@keyframes bubbleUp { 0% { transform: translateY(40px) scale(.4); opacity: 0; } 18% { opacity: .95; } 100% { transform: translateY(-70px) scale(1.15,1.3); opacity: 0; } }
.loader-text { font-size: .95rem; font-weight: 500; letter-spacing: .02em; color: #e5e5ea; animation: softPulse 1.6s ease-in-out infinite; }
.loader-bar { width: min(240px, 60vw); height: 5px; border-radius: 999px; background: rgba(255,255,255,.1); overflow: hidden; box-shadow: inset 0 1px 2px rgba(0,0,0,.5); }
.loader-bar i { display: block; height: 100%; width: 100%; border-radius: inherit; background: linear-gradient(90deg, #fff, #a1a1a6); transform-origin: left; }
.loader.in .loader-bar i { animation: loadFill 1s cubic-bezier(.4,0,.2,1) both; }
@keyframes loadFill { from { transform: scaleX(0); } to { transform: scaleX(1); } }

/* ---------- responsive ---------- */
@media (min-width: 1100px) { .block-container { width: min(100% - 5rem, 1380px); max-width: 1380px; } [class*="st-key-page-"], [class*="st-key-leave-"] { padding: 2.4rem 3rem; } .stage { min-height: 300px; } }
@media (min-width: 641px) and (max-width: 1100px) { .block-container { width: calc(100% - 2.5rem); max-width: 100%; padding-top: 1.4rem; } [class*="st-key-page-"], [class*="st-key-leave-"] { padding: 1.6rem; border-radius: 28px; } .stage { min-height: 260px; } .arm { width: min(270px, 42vw); } .grid3 { gap: .55rem; } .card { padding: .9rem .8rem; } }
@media (max-width: 640px) {
    .block-container { width: calc(100% - 1rem); padding: .7rem 0 1.5rem; }
    [class*="st-key-page-"], [class*="st-key-leave-"] { padding: 1.1rem .9rem; border-radius: 24px; }
    .grid3 { grid-template-columns: 1fr; }
    .navbar { margin-bottom: .8rem; } .stage { min-height: 300px; } .arm { width: min(230px, 66vw); } .r2 { width: min(330px, 96%); }
    .fb { font-size: .7rem; padding: .35rem .7rem; } .fb1 { left: 1%; } .fb2 { right: 1%; } .fb3 { left: 2%; }
    .title { font-size: clamp(2rem, 10vw, 2.8rem); } .lead { font-size: .95rem; padding: 0 .35rem; }
    .st-key-play_btn .stButton { width: min(100%, 380px); } .st-key-play_btn button { min-height: 3.9rem; } .st-key-play_btn button p { font-size: 1.1rem; }
}
@media (max-width: 420px) { .status { font-size: .64rem; padding: .3rem .6rem; } .stage { min-height: 260px; } .fb { font-size: .62rem; padding: .3rem .55rem; } .timer-box { font-size: 3.3rem; } }

@media (prefers-reduced-motion: reduce) {
    html { scroll-behavior: auto; }
    * { animation-duration: .01ms !important; animation-iteration-count: 1 !important; transition-duration: .01ms !important; }
    [data-testid="stAppViewContainer"]::before, [data-testid="stAppViewContainer"]::after { animation: none !important; }
}
"""

# Click / pointer effects. Runs once in the browser and attaches to the main page:
#  - a soft jelly glass orb follows the pointer, stretching as it moves and swelling over buttons
#  - glass bubbles trail behind the pointer and burst out of every click
#  - buttons squish like jelly when pressed; the panel dips slightly
#  - the specular highlight on glass follows the pointer
FX_JS = """
<script>
(function () {
  var P = window.parent, D = P.document;
  if (P.__glassFX) return;
  P.__glassFX = true;
  var reduce = P.matchMedia && P.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var layer = D.createElement('div'); layer.id = 'fx-layer'; D.body.appendChild(layer);
  var jelly = D.createElement('div'); jelly.id = 'fx-jelly'; layer.appendChild(jelly);
  var HOVER = '.stButton button,.card,.timer-card,.brief,.navbar,div[role="radiogroup"] label,[class*="st-key-page-"]';
  var BTN = '.stButton button, div[role="radiogroup"] label';
  var HOT = 'button, label, a, input, [role="slider"], [role="radio"]';
  var queued = false, last = null, running = false, seen = false;
  var tx = 0, ty = 0, x = 0, y = 0, lx = 0, ly = 0, travel = 0;

  function frame() {
    var dx = tx - x, dy = ty - y;
    x += dx * 0.2; y += dy * 0.2;
    var sp = Math.sqrt(dx * dx + dy * dy);
    var k = Math.min(sp / 90, 0.75);
    var ang = Math.atan2(dy, dx) * 57.2958;
    jelly.style.transform = 'translate3d(' + x + 'px,' + y + 'px,0) rotate(' + ang + 'deg) scale(' + (1 + k) + ',' + (1 - k * 0.45) + ')';
    if (sp > 0.2) P.requestAnimationFrame(frame); else running = false;
  }

  function hoverLight() {
    queued = false;
    var path = last.composedPath ? last.composedPath() : [];
    for (var i = 0; i < path.length; i++) {
      var el = path[i];
      if (el.matches && el.matches(HOVER)) {
        var r = el.getBoundingClientRect();
        el.style.setProperty('--mx', (last.clientX - r.left) + 'px');
        el.style.setProperty('--my', (last.clientY - r.top) + 'px');
      }
    }
  }

  function bubble(px, py, dx, dy, size, t) {
    if (layer.childElementCount > 90) return;
    var b = D.createElement('span');
    b.className = 'fx-bubble';
    b.style.cssText = 'left:' + px + 'px;top:' + py + 'px;width:' + size + 'px;height:' + size + 'px;--dx:' + dx + 'px;--dy:' + dy + 'px;--t:' + t + 's';
    layer.appendChild(b);
    setTimeout(function () { b.remove(); }, t * 1000 + 120);
  }

  function burst(px, py, big) {
    var n = big ? 12 : 7;
    for (var i = 0; i < n; i++) {
      var a = Math.PI * 2 * i / n + Math.random() * 0.5;
      var d = (big ? 70 : 44) + Math.random() * (big ? 70 : 40);
      bubble(px, py, Math.cos(a) * d, Math.sin(a) * d - 20, (big ? 8 : 5) + Math.random() * (big ? 14 : 8), 1 + Math.random() * 0.6);
    }
  }

  function ripple(px, py, big) {
    for (var i = 0; i < (big ? 2 : 1); i++) {
      var s = D.createElement('span');
      s.className = 'fx-ripple' + (big ? ' big' : '');
      s.style.left = px + 'px'; s.style.top = py + 'px';
      if (i) s.style.animationDelay = '.14s';
      layer.appendChild(s);
      setTimeout((function (el) { return function () { el.remove(); }; })(s), 1700);
    }
    if (big) {
      var b = D.createElement('div'); b.className = 'fx-bloom';
      b.style.setProperty('--bx', px + 'px'); b.style.setProperty('--by', py + 'px');
      layer.appendChild(b);
      setTimeout(function () { b.remove(); }, 1000);
    }
  }

  D.addEventListener('pointermove', function (e) {
    last = e;
    if (!queued) { queued = true; P.requestAnimationFrame(hoverLight); }
    if (e.pointerType === 'touch' || reduce) return;
    tx = e.clientX; ty = e.clientY;
    if (!seen) { seen = true; x = tx; y = ty; lx = tx; ly = ty; }
    jelly.classList.add('on');
    jelly.classList.toggle('hot', !!(e.target.closest && e.target.closest(HOT)));
    if (!running) { running = true; P.requestAnimationFrame(frame); }
    travel += Math.sqrt((tx - lx) * (tx - lx) + (ty - ly) * (ty - ly));
    lx = tx; ly = ty;
    if (travel > 38) {
      travel = 0;
      bubble(tx + (Math.random() - 0.5) * 10, ty + (Math.random() - 0.5) * 10,
             (Math.random() - 0.5) * 50, -(40 + Math.random() * 60), 6 + Math.random() * 12, 1.2 + Math.random() * 0.8);
    }
  }, { passive: true });

  D.documentElement.addEventListener('mouseleave', function () { jelly.classList.remove('on'); });

  D.addEventListener('pointerdown', function (e) {
    var btn = e.target.closest ? e.target.closest(BTN) : null;
    ripple(e.clientX, e.clientY, !!btn);
    if (reduce) return;
    jelly.classList.add('press');
    burst(e.clientX, e.clientY, !!btn);
    if (btn && btn.animate) {
      btn.animate([
        { transform: 'scale(1)' },
        { transform: 'scale(.93,.9)', offset: 0.18 },
        { transform: 'scale(1.07,1.1)', offset: 0.45 },
        { transform: 'scale(.98,.97)', offset: 0.7 },
        { transform: 'scale(1)' }
      ], { duration: 700, easing: 'cubic-bezier(.22,1,.36,1)' });
      var panel = btn.closest('[class*="st-key-page-"]');
      if (panel && panel.animate) {
        panel.animate([{ transform: 'scale(1)' }, { transform: 'scale(.992)' }, { transform: 'scale(1)' }],
                      { duration: 650, easing: 'cubic-bezier(.22,1,.36,1)' });
      }
    }
  }, true);
  D.addEventListener('pointerup', function () { jelly.classList.remove('press'); }, true);
})();
</script>
"""

# Styles, background video and the effects script are injected once per run.
st.markdown("<style>" + BACKGROUND_CSS + CSS + "</style>", unsafe_allow_html=True)
st.markdown(load_background_html(), unsafe_allow_html=True)
try:
    components.html(FX_JS, height=0)
except Exception:
    pass  # the app works fine without the click effects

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

ORDER = ["home", "setup", "game"]
if ss.page not in ORDER + ["leave"]:
    ss.page = "home"

# keep the setup choices alive while the setup widgets are not on screen
for _k in ("difficulty", "minutes", "seconds", "num_blocks"):
    ss[_k] = ss[_k]


def navigate(target: str):
    """Glide to another page.

    FIX: while a transition is running ss.page is "leave", which is not in ORDER, so a click
    during that moment raised ValueError. Clicks are now ignored mid-transition, and the script
    reruns immediately so the transition starts right away (before, the page only changed on the
    next interaction, which is how a second click on Play reached ORDER.index("leave")).
    """
    if ss.page == "leave" or target not in ORDER:
        return
    ss.direction = 1 if ORDER.index(target) > ORDER.index(ss.page) else -1
    ss.nav_from = ss.page
    ss.nav_to = target
    ss.page = target if ss.page == "game" else "leave"   # leaving the game skips the exit animation
    st.rerun()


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
# neutral greys (no blue cast) that are deliberately hard to tell apart
HARD_SHADES = ["#6a6a6a", "#717171", "#636363", "#787878", "#5d5d5d",
               "#7d7d7d", "#686868", "#737373", "#606060"]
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


def is_grounded(pos, taken):
    """True if the block rests on the floor, directly or through a stack of blocks reaching it."""
    x, y, z = pos
    while z > 0:
        z -= 1
        if (x, y, z) not in taken:
            return False
    return True


def is_valid_addition(p, taken):
    """Real magnetic blocks can hold only ONE hanging block, never a chain of them.

    A block is "hanging" when it is not grounded (nothing solid under it, so only a magnet
    holds it). Adding p is allowed unless p would be hanging while touching another hanging
    block. This also stops anything being stacked on a hanging block, because the block on
    top of it would be hanging too.
    """
    after = taken | {p}
    if is_grounded(p, after):
        return True
    for dx, dy, dz in DIRS:
        q = (p[0] + dx, p[1] + dy, p[2] + dz)
        if q in after and not is_grounded(q, after):
            return False
    return True


def build_structure(n: int, difficulty: str, seed: int):
    """Grow a connected structure of n blocks. Harder = taller and more 3D.

    Every hanging block is held by a grounded block; no two hanging blocks ever touch.
    """
    rng = random.Random(seed)
    max_z = MAX_HEIGHT[difficulty]
    blocks = [(0, 0, 0)]
    taken = {(0, 0, 0)}
    while len(blocks) < n:
        base = rng.choice(blocks)
        options = []
        for dx, dy, dz in DIRS:
            p = (base[0] + dx, base[1] + dy, base[2] + dz)
            if p in taken or not (0 <= p[2] <= max_z) or not is_valid_addition(p, taken):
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
                     line=dict(color="rgba(0,0,0,0.85)", width=3),
                     hoverinfo="skip", showlegend=False)
    )

    hidden = dict(visible=False)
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
# Crystal robot arm (inline SVG). No blank lines or indentation, so markdown leaves it alone.
ARM_SVG = (
    '<svg class="arm" viewBox="0 0 240 180" xmlns="http://www.w3.org/2000/svg">'
    '<defs>'
    '<linearGradient id="gl" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffffff" stop-opacity=".6"/><stop offset="1" stop-color="#ffffff" stop-opacity=".08"/></linearGradient>'
    '<linearGradient id="ac" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#9a9aa0"/></linearGradient>'
    '<filter id="bl" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="6"/></filter>'
    '</defs>'
    '<ellipse cx="120" cy="168" rx="78" ry="8" fill="url(#ac)" opacity=".4" filter="url(#bl)"/>'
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
        start_game()

    if st.button("Back", key="back_home_btn"):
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
        navigate("setup")


PAGES = {"home": page_home, "setup": page_setup, "game": page_game}


def set_direction():
    """Tells the CSS which way to glide (forward or back)."""
    st.markdown(f"<style>:root {{ --dir: {ss.direction}; }}</style>", unsafe_allow_html=True)


LOADER_TEXT = {"home": "Returning home", "setup": "Preparing your challenge", "game": "Building your 3D challenge"}


def loader_html(phase: str, text: str) -> str:
    """Full-screen glass loading screen with a wobbling jelly orb. phase: "in" fades in, "out" fades away."""
    return (
        f'<div class="loader {phase}"><div class="jelly-wrap">'
        '<span class="bubble b1"></span><span class="bubble b2"></span><span class="bubble b3"></span>'
        '<div class="jelly"></div><div class="jelly-shadow"></div></div>'
        f'<div class="loader-text">{text}</div><div class="loader-bar"><i></i></div></div>'
    )


if ss.page == "leave":
    # Phase 1: the loading screen fades in while the old page glides out.
    set_direction()
    st.markdown(loader_html("in", LOADER_TEXT[ss.nav_to]), unsafe_allow_html=True)
    with st.container(key=f"leave-{ss.nav_from}"):
        PAGES[ss.nav_from]()
    time.sleep(1.0)
    if ss.nav_to == "game":
        ss.end_ts = time.time() + ss.remaining   # start the clock when the game page arrives
    ss.arrived = ss.nav_to
    ss.page = ss.nav_to
    st.rerun()
else:
    # Phase 2: the new page glides in underneath while the loading screen fades away.
    set_direction()
    arrived = ss.pop("arrived", None)
    if arrived:
        st.markdown(loader_html("out", LOADER_TEXT[arrived]), unsafe_allow_html=True)
    with st.container(key=f"page-{ss.page}"):
        PAGES[ss.page]()
