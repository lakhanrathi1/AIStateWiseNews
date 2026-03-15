from __future__ import annotations

from datetime import datetime, timezone

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from statewise_news.config import CACHE_TTL_MINUTES, DB_PATH, SOURCES_PATH, STATES_PATH
from statewise_news.pipeline import refresh_pipeline
from statewise_news.sources import load_sources, load_state_rules
from statewise_news.storage import ArticleStore, build_state_metrics


def inject_styles() -> None:
    st.markdown(
        """
        <style>
        :root {
            --bg-0: #030712;
            --bg-1: #081226;
            --panel: rgba(8, 15, 32, 0.78);
            --panel-strong: rgba(5, 10, 24, 0.92);
            --border: rgba(94, 234, 212, 0.18);
            --text: #e2e8f0;
            --muted: #8ea0ba;
            --cyan: #22d3ee;
            --teal: #2dd4bf;
            --amber: #f59e0b;
            --red: #fb7185;
        }
        .stApp {
            background:
                radial-gradient(circle at 20% 10%, rgba(34,211,238,0.18), transparent 20%),
                radial-gradient(circle at 80% 15%, rgba(251,113,133,0.12), transparent 18%),
                radial-gradient(circle at 50% 85%, rgba(45,212,191,0.08), transparent 28%),
                linear-gradient(180deg, var(--bg-0) 0%, var(--bg-1) 60%, #020617 100%);
            color: var(--text);
        }
        .stApp::before {
            content: "";
            position: fixed;
            inset: 0;
            pointer-events: none;
            background-image:
                radial-gradient(2px 2px at 8% 14%, rgba(255,255,255,0.75), transparent 45%),
                radial-gradient(1.5px 1.5px at 24% 72%, rgba(255,255,255,0.6), transparent 45%),
                radial-gradient(1.5px 1.5px at 42% 24%, rgba(255,255,255,0.55), transparent 45%),
                radial-gradient(2px 2px at 68% 16%, rgba(255,255,255,0.7), transparent 45%),
                radial-gradient(1.5px 1.5px at 84% 78%, rgba(255,255,255,0.55), transparent 45%),
                radial-gradient(1.5px 1.5px at 92% 42%, rgba(255,255,255,0.45), transparent 45%);
            opacity: 0.55;
        }
        .block-container {
            padding-top: 2rem;
            padding-bottom: 3rem;
            max-width: 1380px;
        }
        [data-testid="stHeader"] {
            background: rgba(0,0,0,0);
        }
        .hero {
            position: relative;
            overflow: hidden;
            padding: 1.7rem 1.8rem 1.55rem;
            border-radius: 30px;
            background:
                linear-gradient(135deg, rgba(5,10,24,0.98), rgba(8,15,32,0.92)),
                radial-gradient(circle at top right, rgba(34,211,238,0.18), transparent 30%);
            color: white;
            box-shadow: 0 30px 80px rgba(0, 0, 0, 0.34);
            margin-bottom: 1.35rem;
            border: 1px solid rgba(45,212,191,0.14);
        }
        .hero::before {
            content: "";
            position: absolute;
            inset: 0;
            pointer-events: none;
            background:
                radial-gradient(circle at 18% 18%, rgba(34,211,238,0.14), transparent 22%),
                radial-gradient(circle at 78% 12%, rgba(245,158,11,0.1), transparent 18%);
        }
        .hero h1 {
            font-size: 3.1rem;
            margin: 0;
            letter-spacing: -0.035em;
            line-height: 0.98;
        }
        .hero p {
            margin: 0.7rem 0 0;
            color: rgba(226,232,240,0.78);
            max-width: 54rem;
            font-size: 1.04rem;
        }
        .metric-row {
            display: flex;
            gap: 0.75rem;
            margin-top: 1rem;
            flex-wrap: wrap;
        }
        .metric-chip {
            background: rgba(15, 23, 42, 0.55);
            border: 1px solid rgba(94,234,212,0.18);
            border-radius: 999px;
            padding: 0.45rem 0.8rem;
            font-size: 0.9rem;
            color: #d8e4f3;
            box-shadow: inset 0 0 20px rgba(34,211,238,0.06);
        }
        .live-chip {
            display: inline-flex;
            align-items: center;
            gap: 0.45rem;
            padding: 0.38rem 0.8rem;
            border-radius: 999px;
            border: 1px solid rgba(34,197,94,0.28);
            background: rgba(6, 78, 59, 0.28);
            color: #86efac;
            font-size: 0.9rem;
            letter-spacing: 0.08em;
            text-transform: uppercase;
        }
        .live-dot {
            width: 0.48rem;
            height: 0.48rem;
            border-radius: 999px;
            background: #22c55e;
            box-shadow: 0 0 18px rgba(34,197,94,0.85);
        }
        .panel {
            background: var(--panel);
            border: 1px solid rgba(56,189,248,0.14);
            border-radius: 28px;
            padding: 1.1rem 1.2rem;
            box-shadow: 0 24px 60px rgba(0, 0, 0, 0.32);
            backdrop-filter: blur(18px);
        }
        .state-card {
            border-radius: 22px;
            padding: 1rem 1rem 0.95rem;
            background: linear-gradient(180deg, rgba(10,20,38,0.95), rgba(7,14,28,0.9));
            border: 1px solid rgba(56,189,248,0.12);
            margin-bottom: 0.9rem;
            box-shadow: 0 14px 34px rgba(0,0,0,0.2);
        }
        .map-shell {
            position: relative;
            overflow: hidden;
            background:
                radial-gradient(circle at 22% 26%, rgba(34,211,238,0.16), transparent 26%),
                radial-gradient(circle at 82% 18%, rgba(251,113,133,0.14), transparent 24%),
                linear-gradient(180deg, rgba(6,11,26,0.95), rgba(4,9,20,0.94));
            min-height: 44rem;
        }
        .map-shell::before {
            content: "";
            position: absolute;
            inset: 0;
            pointer-events: none;
            background:
                linear-gradient(115deg, rgba(255,255,255,0.04), transparent 40%),
                linear-gradient(180deg, transparent, rgba(15,23,42,0.28));
        }
        .orbit {
            position: absolute;
            border-radius: 999px;
            border: 1px solid rgba(45,212,191,0.16);
            pointer-events: none;
        }
        .orbit-a {
            width: 23rem;
            height: 23rem;
            right: 1.8rem;
            top: 3rem;
            transform: rotate(16deg);
        }
        .orbit-b {
            width: 18rem;
            height: 18rem;
            right: 4rem;
            top: 5.5rem;
            border-color: rgba(245,158,11,0.16);
            transform: rotate(-18deg);
        }
        .orbit-c {
            width: 27rem;
            height: 12rem;
            right: 2.6rem;
            top: 9rem;
            border-color: rgba(251,113,133,0.18);
            transform: rotate(24deg);
        }
        .hud-strip {
            position: absolute;
            top: 1rem;
            left: 1rem;
            right: 1rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            pointer-events: none;
            z-index: 2;
        }
        .hud-tag {
            border-radius: 999px;
            padding: 0.35rem 0.8rem;
            border: 1px solid rgba(56,189,248,0.22);
            background: rgba(2, 6, 23, 0.6);
            color: #cbd5e1;
            font-size: 0.9rem;
            backdrop-filter: blur(12px);
        }
        .map-footer {
            position: absolute;
            left: 50%;
            bottom: 1.2rem;
            transform: translateX(-50%);
            border-radius: 999px;
            padding: 0.7rem 1.2rem;
            border: 1px solid rgba(56,189,248,0.18);
            background: rgba(2,6,23,0.72);
            color: #cbd5e1;
            font-size: 0.95rem;
            backdrop-filter: blur(10px);
            z-index: 2;
            min-width: 22rem;
            text-align: center;
        }
        .spotlight {
            border-radius: 22px;
            padding: 1rem;
            background: linear-gradient(145deg, rgba(3, 7, 18, 0.98), rgba(8, 15, 32, 0.92));
            color: #fff;
            margin-bottom: 1rem;
            box-shadow: 0 22px 50px rgba(0,0,0,0.28);
            border: 1px solid rgba(56,189,248,0.14);
        }
        .spotlight h3 {
            margin: 0;
            font-size: 1.3rem;
        }
        .spotlight p {
            margin: 0.35rem 0 0;
            color: rgba(226,232,240,0.72);
        }
        .trend-card {
            border-radius: 18px;
            padding: 0.85rem 0.9rem;
            background: rgba(8, 15, 32, 0.86);
            border: 1px solid rgba(56,189,248,0.12);
            box-shadow: 0 12px 28px rgba(0,0,0,0.24);
            margin-top: 0.9rem;
            margin-bottom: 0.25rem;
        }
        .trend-card strong {
            display: block;
            font-size: 1rem;
            color: #e2e8f0;
        }
        .trend-card span {
            color: #7dd3fc;
            font-size: 0.82rem;
        }
        .state-card h4 {
            margin: 0 0 0.25rem;
            font-size: 1.05rem;
            color: #f8fafc;
        }
        .meta {
            color: #7c8ea8;
            font-size: 0.88rem;
            margin-bottom: 0.55rem;
        }
        .pill {
            display: inline-block;
            border-radius: 999px;
            background: rgba(34,211,238,0.12);
            color: #67e8f9;
            font-size: 0.78rem;
            padding: 0.18rem 0.55rem;
            margin-right: 0.35rem;
            margin-bottom: 0.35rem;
            border: 1px solid rgba(34,211,238,0.18);
        }
        .empty-state {
            border-radius: 22px;
            padding: 1.1rem;
            border: 1px dashed rgba(45,212,191,0.35);
            background: rgba(8,15,32,0.76);
            color: #cbd5e1;
        }
        a.article-link {
            color: #67e8f9;
            text-decoration: none;
            font-weight: 600;
        }
        p, label, .stCaption, .stMarkdown {
            color: inherit;
        }
        [data-testid="stMarkdownContainer"] p {
            color: inherit;
        }
        .stSelectbox label, .stTextInput label {
            color: #cbd5e1;
        }
        [data-baseweb="select"] > div,
        .stTextInput input {
            background: rgba(8, 15, 32, 0.82);
            border-color: rgba(56,189,248,0.16);
            color: #e2e8f0;
        }
        .stButton button {
            background: linear-gradient(135deg, #06b6d4, #0f766e);
            color: white;
            border: 0;
            border-radius: 999px;
            box-shadow: 0 12px 28px rgba(6, 182, 212, 0.22);
        }
        .stToggle label {
            color: #cbd5e1;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def format_dt(value: datetime | None) -> str:
    if not value:
        return "Never"
    return value.astimezone().strftime("%d %b %Y, %I:%M %p")


def ensure_state() -> None:
    defaults = {
        "selected_state": None,
        "refresh_notice": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def refresh_data(store: ArticleStore) -> None:
    sources = load_sources(SOURCES_PATH)
    state_rules = load_state_rules(STATES_PATH)
    articles, errors = refresh_pipeline(sources, state_rules)
    store.store_articles(articles)
    if errors:
        st.session_state["refresh_notice"] = (
            "Partial refresh completed. Some feeds failed: " + " | ".join(errors[:3])
        )
    else:
        st.session_state["refresh_notice"] = f"Refresh completed with {len(articles)} articles."


def maybe_refresh(store: ArticleStore) -> None:
    last_fetch, count = store.get_metadata()
    if count == 0:
        refresh_data(store)
        return
    if not last_fetch:
        return
    age_minutes = (datetime.now(timezone.utc) - last_fetch.astimezone(timezone.utc)).total_seconds() / 60
    if age_minutes > CACHE_TTL_MINUTES:
        refresh_data(store)


def build_map(metrics: list[dict], selected_state: str | None):
    frame = pd.DataFrame(metrics)
    frame["size"] = frame["article_count"].apply(lambda value: 12 + min(value * 1.8, 24))
    frame["shadow_size"] = frame["size"] * 1.45
    frame["glow_size"] = frame["size"] * 1.2
    frame["selected"] = frame["state"].eq(selected_state)
    frame["label"] = frame.apply(
        lambda row: f"{row['state']}<br>{row['article_count']} stories",
        axis=1,
    )
    colors = [
        "#14304B" if count == 0 else "#1D9BF0" if count < 3 else "#16C79A" if count < 8 else "#FFB703"
        for count in frame["article_count"]
    ]

    fig = go.Figure()
    fig.add_trace(
        go.Scattergeo(
            lat=frame["centroid_lat"] - 0.28,
            lon=frame["centroid_lon"] + 0.18,
            mode="markers",
            marker=dict(
                size=frame["shadow_size"],
                color="rgba(0,0,0,0.34)",
                line=dict(width=0),
            ),
            hoverinfo="skip",
            showlegend=False,
        )
    )
    fig.add_trace(
        go.Scattergeo(
            lat=frame["centroid_lat"],
            lon=frame["centroid_lon"],
            mode="markers",
            marker=dict(
                size=frame["glow_size"],
                color="rgba(34,211,238,0.14)",
                line=dict(width=0),
            ),
            hoverinfo="skip",
            showlegend=False,
        )
    )
    fig.add_trace(
        go.Scattergeo(
            lat=frame["centroid_lat"],
            lon=frame["centroid_lon"],
            mode="markers+text",
            text=frame["code"],
            textposition="middle center",
            textfont=dict(color="#ecfeff", size=10, family="Georgia, serif"),
            customdata=frame[["state", "article_count", "top_sources_label"]],
            hovertemplate=(
                "<b>%{customdata[0]}</b><br>"
                "Stories: %{customdata[1]}<br>"
                "Top sources: %{customdata[2]}<extra></extra>"
            ),
            marker=dict(
                size=frame["size"],
                color=colors,
                line=dict(color="rgba(125,211,252,0.92)", width=1.3),
                opacity=0.96,
                symbol="circle",
            ),
            showlegend=False,
        )
    )
    if selected_state:
        selected_rows = frame[frame["selected"]]
        if not selected_rows.empty:
            fig.add_scattergeo(
                lat=selected_rows["centroid_lat"],
                lon=selected_rows["centroid_lon"],
                mode="markers",
                marker=dict(size=selected_rows["size"] * 1.85, color="rgba(15,23,42,0)", line=dict(color="#67e8f9", width=2.2)),
                hoverinfo="skip",
                showlegend=False,
            )
            fig.add_scattergeo(
                lat=selected_rows["centroid_lat"] + 0.75,
                lon=selected_rows["centroid_lon"],
                mode="text",
                text=selected_rows["label"],
                textfont=dict(color="#e2e8f0", size=12, family="Georgia, serif"),
                hoverinfo="skip",
                showlegend=False,
            )
    fig.update_layout(
        height=560,
        margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        geo=dict(
            scope="asia",
            lataxis_range=[6, 38],
            lonaxis_range=[67, 98],
            showland=True,
            landcolor="#07162d",
            showcountries=True,
            countrycolor="rgba(125,211,252,0.4)",
            countrywidth=0.7,
            showocean=True,
            oceancolor="#020b1d",
            coastlinecolor="rgba(125,211,252,0.26)",
            coastlinewidth=0.6,
            showlakes=True,
            lakecolor="#041225",
            bgcolor="rgba(0,0,0,0)",
        ),
    )
    return fig


def render_top_states(metric_rows: list[dict]) -> None:
    leaders = sorted(metric_rows, key=lambda row: row["article_count"], reverse=True)[:3]
    if not leaders:
        return
    columns = st.columns(len(leaders))
    for column, row in zip(columns, leaders):
        with column:
            st.markdown(
                f"""
                <div class="trend-card">
                    <strong>{row["state"]}</strong>
                    <span>{row["article_count"]} stories</span>
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_spotlight(metric_rows: list[dict], selected_state: str, articles_for_panel: list) -> None:
    target = next((row for row in metric_rows if row["state"] == selected_state), None)
    if not target:
        st.markdown(
            """
            <div class="spotlight">
                <h3>Pan-India pulse</h3>
                <p>Select a state to see a focused activity summary and latest headlines.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return
    latest = max((article.published_at for article in articles_for_panel), default=None)
    st.markdown(
        f"""
        <div class="spotlight">
            <h3>{selected_state}</h3>
            <p>{target["article_count"]} mapped stories in the current window.</p>
            <div class="metric-row">
                <span class="metric-chip">Latest: {format_dt(latest)}</span>
                <span class="metric-chip">Top sources: {target["top_sources_label"]}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_hero(last_fetch: datetime | None, total_count: int) -> None:
    st.markdown(
        f"""
        <div class="hero">
            <div class="live-chip"><span class="live-dot"></span>Live signal</div>
            <h1>India News Command Center</h1>
            <p>Track statewise headlines through a cinematic intelligence-style interface built entirely on free RSS feeds, local Python processing, and Streamlit.</p>
            <div class="metric-row">
                <span class="metric-chip">Cached signals: {total_count}</span>
                <span class="metric-chip">Last sync: {format_dt(last_fetch)}</span>
                <span class="metric-chip">Mode: Local / zero API keys</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_map_stage_header(metric_rows: list[dict]) -> None:
    active_states = sum(1 for row in metric_rows if row["article_count"] > 0)
    hottest = max(metric_rows, key=lambda row: row["article_count"], default=None)
    st.markdown(
        f"""
        <div class="hud-strip">
            <div class="hud-tag">LIVE • {active_states} active states</div>
            <div class="hud-tag">Peak: {hottest["state"] if hottest else "N/A"} {hottest["article_count"] if hottest else 0}</div>
        </div>
        <div class="orbit orbit-a"></div>
        <div class="orbit orbit-b"></div>
        <div class="orbit orbit-c"></div>
        """,
        unsafe_allow_html=True,
    )


def render_map_footer() -> None:
    st.markdown(
        """
        <div class="map-footer">Hover any state signal to inspect intensity. Use the selector to lock focus on a state.</div>
        """,
        unsafe_allow_html=True,
    )


def render_article_cards(articles):
    if not articles:
        st.markdown(
            """
            <div class="empty-state">
                <strong>No recent state-mapped stories for this selection.</strong><br/>
                Try widening the date range, choosing another source, or refreshing the feeds.
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    for article in articles:
        states_markup = "".join(
            f'<span class="pill">{state}</span>' for state in article.detected_states[:4]
        ) or '<span class="pill">Unmapped</span>'
        st.markdown(
            f"""
            <div class="state-card">
                <h4>{article.title}</h4>
                <div class="meta">{article.source_name} • {format_dt(article.published_at)} • {article.language}</div>
                <div>{states_markup}</div>
                <p>{article.summary[:260] or "No summary available."}</p>
                <a class="article-link" href="{article.url}" target="_blank">Open article</a>
            </div>
            """,
            unsafe_allow_html=True,
        )


def main() -> None:
    st.set_page_config(
        page_title="India Statewise News Map",
        page_icon="🗺️",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    inject_styles()
    ensure_state()

    store = ArticleStore(DB_PATH)
    maybe_refresh(store)

    last_fetch, total_count = store.get_metadata()
    if st.session_state["refresh_notice"]:
        st.info(st.session_state["refresh_notice"])

    render_hero(last_fetch, total_count)

    top_bar = st.columns([1.5, 1.3, 1.2, 1.2, 1.0, 1.0])
    days = top_bar[0].selectbox("Time window", [1, 3, 7, 14, 30], index=2)
    language = top_bar[1].selectbox("Language", ["all", "en", "mixed"])
    include_unmapped = top_bar[2].toggle("Include unmapped", value=False)
    search = top_bar[3].text_input("Search", placeholder="State, city, issue...")
    source_names = sorted({article.source_name for article in store.query_articles(days=30, include_unmapped=True)})
    source_name = top_bar[4].selectbox("Source", ["all"] + source_names)
    refresh_clicked = top_bar[5].button("Refresh feeds", use_container_width=True)

    if refresh_clicked:
        refresh_data(store)
        st.rerun()

    state_rules = load_state_rules(STATES_PATH)
    filtered_articles = store.query_articles(
        days=days,
        language=language,
        source_name=source_name,
        search=search,
        include_unmapped=include_unmapped,
    )
    metrics = build_state_metrics(filtered_articles, state_rules)
    metric_rows = [
        {
            "state": metric.state,
            "code": metric.code,
            "article_count": metric.article_count,
            "top_sources_label": ", ".join(metric.top_sources) if metric.top_sources else "No recent sources",
            "centroid_lat": metric.centroid_lat,
            "centroid_lon": metric.centroid_lon,
        }
        for metric in metrics
    ]

    active_states = [row["state"] for row in metric_rows if row["article_count"] > 0]
    state_options = ["All states"] + active_states + ["Unmapped"]
    selected_state = st.selectbox(
        "Selected state",
        state_options,
        index=0 if st.session_state["selected_state"] not in state_options else state_options.index(st.session_state["selected_state"]),
    )
    st.session_state["selected_state"] = selected_state

    left, right = st.columns([1.25, 0.95], gap="large")
    with left:
        st.markdown('<div class="panel map-shell">', unsafe_allow_html=True)
        render_map_stage_header(metric_rows)
        st.subheader("India signal field")
        st.caption("A dark, radar-style stage for state activity. Marker glow and scale reflect the recent volume of mapped stories.")
        render_top_states(metric_rows)
        st.plotly_chart(build_map(metric_rows, None if selected_state == "All states" else selected_state), use_container_width=True)
        render_map_footer()
        st.markdown('</div>', unsafe_allow_html=True)

    with right:
        if selected_state == "Unmapped":
            articles_for_panel = [
                article for article in filtered_articles if not article.primary_state
            ]
            panel_title = "Unmapped national or regional stories"
        elif selected_state == "All states":
            articles_for_panel = filtered_articles[:25]
            panel_title = "Top stories across mapped states"
        else:
            articles_for_panel = [
                article for article in filtered_articles if article.primary_state == selected_state
            ]
            panel_title = f"{selected_state} headlines"

        st.markdown('<div class="panel">', unsafe_allow_html=True)
        if selected_state not in {"All states", "Unmapped"}:
            render_spotlight(metric_rows, selected_state, articles_for_panel)
        st.subheader(panel_title)
        if selected_state not in {"All states", "Unmapped"}:
            top_sources = sorted({article.source_name for article in articles_for_panel})[:3]
            latest = max((article.published_at for article in articles_for_panel), default=None)
            st.caption(
                f"{len(articles_for_panel)} stories • Latest: {format_dt(latest)} • Top sources: {', '.join(top_sources) or 'None'}"
            )
        render_article_cards(articles_for_panel[:20])
        st.markdown('</div>', unsafe_allow_html=True)
