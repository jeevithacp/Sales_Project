import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import time
import os

# ─────────────────────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Sales Analytics Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ─────────────────────────────────────────────────────────────
# SESSION STATE INITIALISATION
# ─────────────────────────────────────────────────────────────
for key, default in {
    "page":         1,
    "analysis_opts": [],
    "visual_opts":  [],
    "df":           None,
    "date_choice":  "Order Date",
}.items():
    if key not in st.session_state:
        st.session_state[key] = default

# ─────────────────────────────────────────────────────────────
# LOAD DATA
# ─────────────────────────────────────────────────────────────
@st.cache_data
def load_data():
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    csv_path = os.path.join(BASE_DIR, "data", "Superstore.csv", "Sample - Superstore.csv")

    df = pd.read_csv(r"C:\Users\JEEVITHA\OneDrive\Desktop\Sales_Project\data\Sample - Superstore.csv", encoding="latin1")
    df.columns = df.columns.str.strip()

    # Parse Order Date and Ship Date — format MM/DD/YYYY
    for col in ["Order Date", "Ship Date"]:
        if col in df.columns:
            df[col] = pd.to_datetime(
                df[col],
                format="%m/%d/%Y",
                errors="coerce",
            )

    # Drop rows where Order Date could not be parsed
    if "Order Date" in df.columns:
        df = df.dropna(subset=["Order Date"])

    # ── NEW: Calculate shipping duration in days ──
    if "Order Date" in df.columns and "Ship Date" in df.columns:
        df["Ship Days"] = (df["Ship Date"] - df["Order Date"]).dt.days

    return df

# ─────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────
PALETTE = ["#1ed760", "#00b4d8", "#f4a261", "#e76f51",
           "#a78bfa", "#fb7185", "#34d399", "#fbbf24"]

def fmt_currency(val):
    if val >= 1_000_000: return f"${val/1_000_000:.1f}M"
    if val >= 1_000:     return f"${val/1_000:.1f}K"
    return f"${val:.0f}"

def fmt_number(val):
    if val >= 1_000_000: return f"{val/1_000_000:.1f}M"
    if val >= 1_000:     return f"{val/1_000:.0f}K"
    return str(int(val))

def find_col(candidates, pool):
    for c in candidates:
        for p in pool:
            if c.lower() in p.lower():
                return p
    return pool[0] if pool else None

def style_fig(fig, height=340):
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#cdd6f4", family="sans-serif", size=12),
        height=height,
        margin=dict(l=12, r=12, t=40, b=12),
        legend=dict(bgcolor="rgba(0,0,0,0)", bordercolor="rgba(0,0,0,0)"),
        title_font=dict(size=14, color="#e6edf3"),
    )
    fig.update_xaxes(
        gridcolor="rgba(255,255,255,0.05)",
        zerolinecolor="rgba(255,255,255,0.05)",
        color="#8b949e",
    )
    fig.update_yaxes(
        gridcolor="rgba(255,255,255,0.05)",
        zerolinecolor="rgba(255,255,255,0.05)",
        color="#8b949e",
    )
    return fig

# ─────────────────────────────────────────────────────────────
# SIDEBAR NAVIGATION
# ─────────────────────────────────────────────────────────────
def sidebar_nav():
    with st.sidebar:
        st.title("📊 Sales Analysis")
        st.markdown("---")
        st.markdown("**Navigation**")
        pages = {1: "🏠  Welcome", 2: "⚙️  Configure", 3: "📊  Dashboard"}
        for num, label in pages.items():
            if st.button(
                label,
                key=f"nav_{num}",
                use_container_width=True,
                disabled=(num == st.session_state.page),
            ):
                st.session_state.page = num
                st.rerun()
        st.markdown("---")
        st.caption(f"Current: {pages[st.session_state.page]}")


# ═══════════════════════════════════════════════════════════
# PAGE 1 — WELCOME
# ═══════════════════════════════════════════════════════════
def page_1():
    sidebar_nav()

    try:
        df = load_data()
        st.session_state.df = df
        data_ok = True
    except FileNotFoundError:
        data_ok = False
        df      = None

    st.title("🚀 Interactive Sales Analytics Dashboard")
    st.markdown("##### Explore Superstore data — categories, trends, regions & profitability")
    st.markdown("---")

    if not data_ok:
        st.error(
            "⚠️  CSV file not found!\n\n"
            "Make sure `Sample - Superstore.csv` is inside the `data/Superstore.csv/` folder."
        )
        st.stop()

    # ── Dataset overview ─────────────────────────────────
    st.subheader("📂 Dataset Overview")

    num_cols  = df.select_dtypes(include=np.number).columns.tolist()
    cat_cols  = df.select_dtypes(include="object").columns.tolist()
    date_cols = df.select_dtypes(include="datetime").columns.tolist()

    # 5 KPI tiles — includes Date Cols now
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total Rows",    f"{len(df):,}")
    c2.metric("Total Columns", str(df.shape[1]))
    c3.metric("Numeric Cols",  str(len(num_cols)))
    c4.metric("Category Cols", str(len(cat_cols)))
    c5.metric("Date Cols",     str(len(date_cols)))

    st.caption(f"✅ All {df.shape[1]} columns accounted for:  "
               f"**{len(num_cols)}** numeric  +  **{len(cat_cols)}** category  +  **{len(date_cols)}** date  =  **{df.shape[1]}**")

    st.markdown("---")

    # ── Date columns info ─────────────────────────────────
    st.subheader("📅 Date Columns Detected")
    dcol1, dcol2 = st.columns(2)
    with dcol1:
        st.info(
            f"**Order Date**\n\n"
            f"Range: {df['Order Date'].min().strftime('%d %b %Y')} → "
            f"{df['Order Date'].max().strftime('%d %b %Y')}"
        )
    with dcol2:
        if "Ship Date" in df.columns:
            st.info(
                f"**Ship Date**\n\n"
                f"Range: {df['Ship Date'].min().strftime('%d %b %Y')} → "
                f"{df['Ship Date'].max().strftime('%d %b %Y')}"
            )
    if "Ship Days" in df.columns:
        st.success(
            f"🚚 **Shipping Duration** column created automatically: "
            f"Average = **{df['Ship Days'].mean():.1f} days**, "
            f"Min = **{int(df['Ship Days'].min())} days**, "
            f"Max = **{int(df['Ship Days'].max())} days**"
        )

    st.markdown("---")

    # ── Feature highlights ───────────────────────────────
    st.subheader("✨ What you can explore")
    col1, col2 = st.columns(2)
    with col1:
        st.info("📊 **Sales & Profit Analysis**\n\nRevenue, profit margin and discount impact by category and region.")
        st.info("📅 **Time-Series Trends**\n\nMonthly trends using Order Date or Ship Date.")
    with col2:
        st.info("🗺️ **Regional Breakdown**\n\nCompare performance across regions, states and cities.")
        st.info("🚚 **Shipping Analysis**\n\nAverage shipping days by category, region and segment.")

    st.markdown("---")

    # ── Data preview ─────────────────────────────────────
    with st.expander("🔍 Preview your dataset"):
        st.dataframe(df.head(10), use_container_width=True)
        st.caption(
            f"Showing 10 of {len(df):,} rows  |  "
            f"Columns: {', '.join(df.columns.tolist())}"
        )

    # ── Start button ─────────────────────────────────────
    st.markdown("###")
    _, btn_col, _ = st.columns([3, 2, 3])
    with btn_col:
        if st.button("🚀  Start Analysis", use_container_width=True, type="primary"):
            with st.spinner("Preparing your workspace…"):
                time.sleep(0.4)
            st.session_state.page = 2
            st.rerun()


# ═══════════════════════════════════════════════════════════
# PAGE 2 — CONFIGURE
# ═══════════════════════════════════════════════════════════
def page_2():
    sidebar_nav()

    df = st.session_state.df
    if df is None:
        st.warning("Please go back to the Welcome page first.")
        st.stop()

    date_cols = df.select_dtypes(include="datetime").columns.tolist()
    has_dates = len(date_cols) > 0

    st.title("⚙️ Configure Your Analysis")
    st.markdown("##### Select the analyses and chart types for your dashboard")
    st.markdown("---")

    col1, col2 = st.columns(2, gap="large")

    # ── Analysis options ─────────────────────────────────
    with col1:
        st.subheader("📊 Analysis Options")
        st.caption("Choose what to analyse")

        do_desc     = st.checkbox("📋  Descriptive Statistics",   value=False)
        do_sales    = st.checkbox("💰  Sales by Category",        value=True)
        do_profit   = st.checkbox("🏆  Profit Analysis",          value=True)
        do_region   = st.checkbox("🗺️  Regional Performance",    value=True)
        do_top      = st.checkbox("🎯  Top Sub-Categories",       value=True)
        do_corr     = st.checkbox("🔗  Correlation Matrix",       value=False)
        do_shipping = st.checkbox("🚚  Shipping Duration Analysis",value=True,
                                   help="Uses Ship Days = Ship Date - Order Date")
        do_trend    = st.checkbox(
            "📅  Time-Series Trend",
            value=has_dates,
            disabled=not has_dates,
            help="Requires a date column",
        )

        # ── Date column selector ──────────────────────────
        if has_dates and do_trend:
            st.markdown("**Select date column for trend analysis:**")
            date_choice = st.selectbox(
                "Date Column",
                options=date_cols,
                index=0,
                help="Order Date = when order was placed | Ship Date = when order was shipped",
            )
            st.session_state.date_choice = date_choice
        else:
            st.session_state.date_choice = date_cols[0] if date_cols else None

    # ── Visual options ───────────────────────────────────
    with col2:
        st.subheader("🎨 Visualization Types")
        st.caption("Choose which charts to render")

        do_bar     = st.checkbox("📊  Bar Chart",          value=True)
        do_pie     = st.checkbox("🥧  Donut / Pie Chart",  value=True)
        do_line    = st.checkbox(
            "📈  Line / Area Chart",
            value=has_dates,
            disabled=not has_dates,
            help="Requires a date column",
        )
        do_treemap  = st.checkbox("🌳  Treemap",           value=True)
        do_scatter  = st.checkbox("🔵  Scatter Plot",      value=False)
        do_box      = st.checkbox("🎻  Box Plot",          value=False)
        do_hist     = st.checkbox("📉  Histogram",         value=False)
        do_heatmap  = st.checkbox("🌡️  Heatmap",          value=False)
        do_ship_bar = st.checkbox("🚚  Shipping Days Chart",value=True,
                                   help="Average shipping days by category")

    st.markdown("---")

    with st.expander(f"🔍  Preview data  ({len(df):,} rows × {df.shape[1]} cols)"):
        st.dataframe(df.head(20), use_container_width=True)

    st.markdown("###")
    nav1, nav2 = st.columns(2)

    with nav1:
        if st.button("← Back to Welcome", use_container_width=True):
            st.session_state.page = 1
            st.rerun()

    with nav2:
        if st.button("Generate Dashboard →", use_container_width=True, type="primary"):
            selected_analysis = []
            if do_desc:     selected_analysis.append("Descriptive Statistics")
            if do_sales:    selected_analysis.append("Sales by Category")
            if do_profit:   selected_analysis.append("Profit Analysis")
            if do_region:   selected_analysis.append("Regional Performance")
            if do_top:      selected_analysis.append("Top Products")
            if do_corr:     selected_analysis.append("Correlation Matrix")
            if do_trend:    selected_analysis.append("Time-Series Trend")
            if do_shipping: selected_analysis.append("Shipping Analysis")

            selected_viz = []
            if do_bar:      selected_viz.append("Bar Chart")
            if do_pie:      selected_viz.append("Pie Chart")
            if do_line:     selected_viz.append("Line Chart")
            if do_treemap:  selected_viz.append("Treemap")
            if do_scatter:  selected_viz.append("Scatter Plot")
            if do_box:      selected_viz.append("Box Plot")
            if do_hist:     selected_viz.append("Histogram")
            if do_heatmap:  selected_viz.append("Heatmap")
            if do_ship_bar: selected_viz.append("Shipping Bar")

            if not selected_analysis and not selected_viz:
                st.warning("⚠️  Please select at least one option.")
            else:
                st.session_state.analysis_opts = selected_analysis
                st.session_state.visual_opts   = selected_viz
                with st.spinner("Building your dashboard…"):
                    time.sleep(0.5)
                st.session_state.page = 3
                st.rerun()


# ═══════════════════════════════════════════════════════════
# PAGE 3 — DASHBOARD
# ═══════════════════════════════════════════════════════════
def page_3():
    sidebar_nav()

    df_raw        = st.session_state.df.copy()
    analysis_opts = st.session_state.analysis_opts
    visual_opts   = st.session_state.visual_opts

    if df_raw is None:
        st.warning("Please start from the Welcome page.")
        st.stop()

    # ── Column type detection ────────────────────────────
    num_cols  = df_raw.select_dtypes(include=np.number).columns.tolist()
    cat_cols  = df_raw.select_dtypes(include="object").columns.tolist()
    date_cols = df_raw.select_dtypes(include="datetime").columns.tolist()

    # Smart column matching
    sales_col    = find_col(["sales", "revenue", "amount"],                     num_cols)
    profit_col   = find_col(["profit", "margin", "income"],                     num_cols)
    qty_col      = find_col(["quantity", "qty", "units"],                       num_cols)
    discount_col = find_col(["discount", "disc"],                               num_cols)
    ship_days_col= "Ship Days" if "Ship Days" in num_cols else None
    cat_col      = find_col(["category"],                                       cat_cols)
    region_col   = find_col(["region", "area", "zone"],                         cat_cols)
    segment_col  = find_col(["segment", "seg"],                                 cat_cols)
    subcat_col   = find_col(["sub-category", "sub_category", "subcat"],         cat_cols)
    state_col    = find_col(["state", "province"],                              cat_cols)

    # Use user-selected date column
    date_col = st.session_state.get(
        "date_choice",
        "Order Date" if "Order Date" in date_cols else (date_cols[0] if date_cols else None)
    )

    st.title("📊 Sales Analytics Dashboard")
    st.markdown("---")

    # ── Filter bar ───────────────────────────────────────
    st.subheader("🔧 Filters")
    fc = st.columns(5)
    df = df_raw.copy()

    if cat_col:
        cats    = ["All"] + sorted(df[cat_col].dropna().unique().tolist())
        sel_cat = fc[0].selectbox("Category", cats)
        if sel_cat != "All":
            df = df[df[cat_col] == sel_cat]

    if region_col:
        regs    = ["All"] + sorted(df[region_col].dropna().unique().tolist())
        sel_reg = fc[1].selectbox("Region", regs)
        if sel_reg != "All":
            df = df[df[region_col] == sel_reg]

    if segment_col:
        segs    = ["All"] + sorted(df[segment_col].dropna().unique().tolist())
        sel_seg = fc[2].selectbox("Segment", segs)
        if sel_seg != "All":
            df = df[df[segment_col] == sel_seg]

    if date_col and date_col in df.columns:
        years  = ["All"] + sorted(
            df[date_col].dropna().dt.year.unique().astype(str).tolist()
        )
        sel_yr = fc[3].selectbox("Year", years)
        if sel_yr != "All":
            df = df[df[date_col].dt.year == int(sel_yr)]

    # Date column selector in filter bar
    if date_cols:
        selected_date = fc[4].selectbox(
            "Trend by Date",
            options=date_cols,
            index=date_cols.index(date_col) if date_col in date_cols else 0,
        )
        date_col = selected_date

    st.markdown("---")

    # ── KPI Metrics ──────────────────────────────────────
    st.subheader("📈 Key Performance Indicators")
    kpi_cols = st.columns(6)
    kpi_idx  = 0

    if sales_col and kpi_idx < 6:
        kpi_cols[kpi_idx].metric(
            "💵 Total Sales",
            fmt_currency(df[sales_col].sum()),
        )
        kpi_idx += 1

    if profit_col and kpi_idx < 6:
        margin = (
            df[profit_col].sum() / df[sales_col].sum() * 100
            if sales_col and df[sales_col].sum() != 0 else 0
        )
        kpi_cols[kpi_idx].metric(
            "💰 Total Profit",
            fmt_currency(df[profit_col].sum()),
            delta=f"{margin:.1f}% margin",
        )
        kpi_idx += 1

    if qty_col and kpi_idx < 6:
        kpi_cols[kpi_idx].metric(
            "📦 Units Sold",
            fmt_number(df[qty_col].sum()),
        )
        kpi_idx += 1

    if kpi_idx < 6:
        kpi_cols[kpi_idx].metric(
            "🧾 Orders",
            fmt_number(len(df)),
        )
        kpi_idx += 1

    if discount_col and kpi_idx < 6:
        kpi_cols[kpi_idx].metric(
            "🏷️ Avg Discount",
            f"{df[discount_col].mean() * 100:.1f}%",
        )
        kpi_idx += 1

    # NEW: Shipping Days KPI
    if ship_days_col and kpi_idx < 6:
        kpi_cols[kpi_idx].metric(
            "🚚 Avg Ship Days",
            f"{df[ship_days_col].mean():.1f} days",
        )
        kpi_idx += 1

    st.markdown("---")

    # ── Descriptive Statistics ───────────────────────────
    if "Descriptive Statistics" in analysis_opts:
        st.subheader("📋 Descriptive Statistics")
        st.dataframe(
            df[num_cols].describe().T.round(2),
            use_container_width=True,
        )
        st.markdown("---")

    # ── Build charts ─────────────────────────────────────
    charts = []   # (title, fig, height)

    # Sales by Category
    if "Sales by Category" in analysis_opts and cat_col and sales_col:
        grp = (df.groupby(cat_col)[sales_col]
                 .sum().reset_index()
                 .sort_values(sales_col, ascending=False))
        fig = px.bar(
            grp, x=cat_col, y=sales_col, color=cat_col,
            color_discrete_sequence=PALETTE,
            title=f"Sales by {cat_col}",
            text_auto=".2s",
        )
        fig.update_traces(textposition="outside")
        charts.append((f"📊 Sales by {cat_col}", fig, 380))

    # Profit Analysis
    if "Profit Analysis" in analysis_opts and cat_col and profit_col:
        grp = (df.groupby(cat_col)[profit_col]
                 .sum().reset_index()
                 .sort_values(profit_col, ascending=False))
        fig = px.bar(
            grp, x=cat_col, y=profit_col, color=cat_col,
            color_discrete_sequence=PALETTE,
            title=f"Profit by {cat_col}",
            text_auto=".2s",
        )
        charts.append((f"💰 Profit by {cat_col}", fig, 380))

    # Pie / Donut
    if "Pie Chart" in visual_opts and cat_col and sales_col:
        grp = df.groupby(cat_col)[sales_col].sum().reset_index()
        fig = px.pie(
            grp, names=cat_col, values=sales_col,
            hole=0.45,
            color_discrete_sequence=PALETTE,
            title=f"Sales Share — {cat_col}",
        )
        fig.update_traces(textposition="outside", textinfo="percent+label")
        charts.append((f"🥧 Sales Share by {cat_col}", fig, 380))

    # Time-Series Trend — uses selected date column
    if "Time-Series Trend" in analysis_opts and date_col and sales_col:
        agg_cols = [c for c in [sales_col, profit_col] if c]
        df_ts    = df.dropna(subset=[date_col])   # drop NaT — key fix
        ts = (
            df_ts
            .groupby(pd.Grouper(key=date_col, freq="ME"))[agg_cols]
            .sum()
            .reset_index()
        )
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=ts[date_col], y=ts[sales_col], name="Sales",
            fill="tozeroy", fillcolor="rgba(30,215,96,0.12)",
            line=dict(color="#1ed760", width=2.5),
        ))
        if profit_col in ts.columns:
            fig.add_trace(go.Scatter(
                x=ts[date_col], y=ts[profit_col], name="Profit",
                line=dict(color="#00b4d8", width=2, dash="dot"),
            ))
        fig.update_layout(title=f"Monthly Sales & Profit Trend (by {date_col})")
        charts.append(("📅 SUM Trend Analysis", fig, 400))

    elif "Line Chart" in visual_opts and date_col and sales_col:
        df_ts = df.dropna(subset=[date_col])   # drop NaT — key fix
        ts = (
            df_ts
            .groupby(pd.Grouper(key=date_col, freq="ME"))[sales_col]
            .sum()
            .reset_index()
        )
        fig = px.area(
            ts, x=date_col, y=sales_col,
            title=f"SUM Trend Analysis (by {date_col})",
            color_discrete_sequence=["#1ed760"],
        )
        fig.update_traces(fillcolor="rgba(30,215,96,0.1)")
        charts.append(("📈 SUM Trend Analysis", fig, 380))

    # Regional Performance
    if "Regional Performance" in analysis_opts and region_col and sales_col:
        grp = (df.groupby(region_col)[sales_col]
                 .sum().reset_index()
                 .sort_values(sales_col, ascending=False))
        fig = px.bar(
            grp, x=region_col, y=sales_col, color=region_col,
            color_discrete_sequence=PALETTE,
            title=f"Sales by {region_col}",
            text_auto=".2s",
        )
        charts.append(("🗺️ Regional Sales", fig, 380))

    # Top Sub-Categories
    if "Top Products" in analysis_opts and subcat_col and sales_col:
        grp = (df.groupby(subcat_col)[sales_col]
                 .sum().reset_index()
                 .sort_values(sales_col, ascending=False)
                 .head(12))
        fig = px.bar(
            grp, x=sales_col, y=subcat_col, orientation="h",
            color=sales_col, color_continuous_scale="Teal",
            title="Top Sub-Categories by Sales",
        )
        charts.append(("🏆 Top Sub-Categories", fig, 440))

    # NEW: Shipping Analysis — avg ship days by category
    if "Shipping Analysis" in analysis_opts and ship_days_col and cat_col:
        grp = (df.groupby(cat_col)[ship_days_col]
                 .mean().round(1).reset_index()
                 .sort_values(ship_days_col, ascending=False))
        fig = px.bar(
            grp, x=cat_col, y=ship_days_col, color=cat_col,
            color_discrete_sequence=PALETTE,
            title=f"Avg Shipping Days by {cat_col}",
            text_auto=".1f",
        )
        fig.update_traces(textposition="outside")
        charts.append(("🚚 Avg Shipping Days by Category", fig, 380))

    # NEW: Shipping Days Bar by Region
    if "Shipping Bar" in visual_opts and ship_days_col and region_col:
        grp = (df.groupby(region_col)[ship_days_col]
                 .mean().round(1).reset_index()
                 .sort_values(ship_days_col, ascending=False))
        fig = px.bar(
            grp, x=region_col, y=ship_days_col, color=region_col,
            color_discrete_sequence=PALETTE,
            title=f"Avg Shipping Days by {region_col}",
            text_auto=".1f",
        )
        fig.update_traces(textposition="outside")
        charts.append(("🚚 Avg Shipping Days by Region", fig, 380))

    # Generic Bar Chart
    if "Bar Chart" in visual_opts and cat_col and sales_col:
        if "Sales by Category" not in analysis_opts:
            grp = (df.groupby(cat_col)[sales_col]
                     .sum().reset_index()
                     .sort_values(sales_col, ascending=False))
            fig = px.bar(
                grp, x=cat_col, y=sales_col, color=cat_col,
                color_discrete_sequence=PALETTE,
                title=f"Sales by {cat_col}",
                text_auto=".2s",
            )
            charts.append((f"📊 Bar — Sales by {cat_col}", fig, 380))

    # Treemap
    if "Treemap" in visual_opts and cat_col and sales_col:
        path = [cat_col]
        if subcat_col and subcat_col != cat_col:
            path.append(subcat_col)
        grp = df.dropna(subset=path + [sales_col])
        fig = px.treemap(
            grp, path=path, values=sales_col,
            color=sales_col, color_continuous_scale="Teal",
            title="Sales Treemap",
        )
        charts.append(("🌳 Sales Treemap", fig, 440))

    # Scatter Plot
    if "Scatter Plot" in visual_opts and sales_col and profit_col:
        fig = px.scatter(
            df, x=sales_col, y=profit_col,
            color=cat_col if cat_col else None,
            color_discrete_sequence=PALETTE,
            opacity=0.7,
            size=qty_col if qty_col else None, size_max=18,
            title="Sales vs Profit",
        )
        charts.append(("🔵 Sales vs Profit", fig, 400))

    # Box Plot
    if "Box Plot" in visual_opts and cat_col and sales_col:
        fig = px.box(
            df, x=cat_col, y=sales_col, color=cat_col,
            color_discrete_sequence=PALETTE,
            title=f"{sales_col} Distribution by {cat_col}",
        )
        charts.append(("🎻 Box Plot", fig, 380))

    # Histogram
    if "Histogram" in visual_opts and sales_col:
        fig = px.histogram(
            df, x=sales_col, nbins=35,
            color_discrete_sequence=["#1ed760"],
            title=f"{sales_col} Distribution",
            marginal="rug",
        )
        charts.append(("📉 Histogram", fig, 380))

    # Heatmap / Correlation
    if ("Heatmap" in visual_opts or "Correlation Matrix" in analysis_opts) and len(num_cols) >= 2:
        corr = df[num_cols].corr().round(2)
        fig  = px.imshow(
            corr, text_auto=True,
            color_continuous_scale="RdBu_r",
            aspect="auto",
            title="Correlation Heatmap",
        )
        charts.append(("🌡️ Correlation Heatmap", fig, 460))

    # ── Render charts in 2-column grid ───────────────────
    if charts:
        st.subheader("🎨 Visualizations")
        for i in range(0, len(charts), 2):
            col_a, col_b = st.columns(2, gap="medium")
            for col, idx in [(col_a, i), (col_b, i + 1)]:
                if idx < len(charts):
                    title, fig, height = charts[idx]
                    with col:
                        st.subheader(title)
                        st.plotly_chart(
                            style_fig(fig, height),
                            use_container_width=True,
                        )
    else:
        st.info("No charts to display. Go back and select at least one visualization.")

    # ── Key Insights ─────────────────────────────────────
    st.markdown("---")
    st.subheader("🧠 Key Insights")

    if sales_col:
        st.success(
            f"💵 **Total Sales** in current view: **{fmt_currency(df[sales_col].sum())}**"
            f" across **{len(df):,}** transactions."
        )

    if profit_col and sales_col and df[sales_col].sum():
        margin = df[profit_col].sum() / df[sales_col].sum() * 100
        best   = (
            df.groupby(cat_col)[profit_col].sum().idxmax()
            if cat_col else "N/A"
        )
        st.info(
            f"💰 Overall **profit margin**: **{margin:.1f}%**. "
            f"Best performing category: **{best}**."
        )

    if cat_col and sales_col:
        top_cat = df.groupby(cat_col)[sales_col].sum().idxmax()
        top_val = df.groupby(cat_col)[sales_col].sum().max()
        st.info(
            f"🏆 **{top_cat}** leads all categories with "
            f"**{fmt_currency(top_val)}** in sales."
        )

    if region_col and sales_col:
        top_reg = df.groupby(region_col)[sales_col].sum().idxmax()
        st.info(f"🗺️ **{top_reg}** is the top-performing region by revenue.")

    if subcat_col and sales_col:
        top_sub     = df.groupby(subcat_col)[sales_col].sum().idxmax()
        top_sub_val = df.groupby(subcat_col)[sales_col].sum().max()
        st.info(
            f"🎯 Top sub-category: **{top_sub}** with "
            f"**{fmt_currency(top_sub_val)}** in sales."
        )

    # NEW: Shipping insight
    if ship_days_col:
        avg_ship = df[ship_days_col].mean()
        if cat_col:
            slowest_cat = df.groupby(cat_col)[ship_days_col].mean().idxmax()
            fastest_cat = df.groupby(cat_col)[ship_days_col].mean().idxmin()
            st.info(
                f"🚚 Average shipping time: **{avg_ship:.1f} days**.  "
                f"Slowest category: **{slowest_cat}** | "
                f"Fastest category: **{fastest_cat}**."
            )
        else:
            st.info(f"🚚 Average shipping time: **{avg_ship:.1f} days**.")

    if discount_col and profit_col:
        corr_dp   = df[discount_col].corr(df[profit_col])
        direction = "negatively" if corr_dp < 0 else "positively"
        note      = (
            "Higher discounts are eroding profit margins."
            if corr_dp < 0
            else "Discounting is supporting volume growth."
        )
        st.warning(
            f"🏷️ Discount & Profit are **{direction} correlated** "
            f"(r = {corr_dp:.2f}). {note}"
        )

    # ── Footer navigation ─────────────────────────────────
    st.markdown("---")
    nav1, nav2 = st.columns(2)
    with nav1:
        if st.button("⚙️  Reconfigure", use_container_width=True):
            st.session_state.page = 2
            st.rerun()
    with nav2:
        if st.button("🔄  Start Over", use_container_width=True):
            for k in ["page", "analysis_opts", "visual_opts", "df", "date_choice"]:
                st.session_state.pop(k, None)
            st.rerun()


# ─────────────────────────────────────────────────────────────
# ROUTER
# ─────────────────────────────────────────────────────────────
page = st.session_state.page
if   page == 1: page_1()
elif page == 2: page_2()
elif page == 3: page_3()