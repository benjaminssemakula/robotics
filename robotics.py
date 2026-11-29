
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
    st.button("Start game", on_click=start_game, disabled=no_time, key="start_btn")
    st.button("Back", on_click=navigate, args=("home",), key="back_home_btn")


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

    st.button("Back to setup", on_click=navigate, args=("setup",), key="back_setup_btn")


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
