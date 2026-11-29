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
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ----------------------------------------------------------------------------
# >>> PUT YOUR BACKGROUND HERE <<<
# Replace the line inside .stApp with your own image or video styling, e.g.
#   .stApp { background: url("https://your-link/bg.jpg") center / cover fixed no-repeat; }
# The glass panels blur whatever is behind them, so any picture works.
# ----------------------------------------------------------------------------
BACKGROUND_CSS = """
.stApp { background: #060913; }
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
