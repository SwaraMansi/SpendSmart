import calendar
import sqlite3
from contextlib import closing
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from analytics import (
    biggest_funnel_drop,
    proportion_difference_ci,
    p_value,
    run_queries,
    target_segment,
)
from make_data import ensure_database
from retail_analysis import download_workbook, load_transactions, run_retail_queries


PROJECT_DIR = Path(__file__).parent
DATABASE_PATH = PROJECT_DIR / "spendsmart.db"
WORKBOOK_PATH = PROJECT_DIR / "data" / "online_retail_II.xlsx"

ensure_database(DATABASE_PATH)

st.set_page_config(
    page_title="SpendSmart | Business insights",
    page_icon="S",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_data(show_spinner=False)
def cached_retail_import(workbook_path, database_path, modified_ns, file_size):
    return load_transactions(Path(workbook_path), Path(database_path))


def chart_theme(chart):
    return (
        chart.configure(background="transparent")
        .configure_view(stroke=None)
        .configure_axis(
            domain=False,
            gridColor="#E8EDF2",
            labelColor="#637381",
            tickColor="#E8EDF2",
            titleColor="#34495E",
            labelFont="sans-serif",
            titleFont="sans-serif",
        )
        .configure_legend(
            labelColor="#475569",
            titleColor="#34495E",
            labelFont="sans-serif",
            titleFont="sans-serif",
        )
    )


st.markdown(
    """
    <style>
    :root {
        --ink: #172B3A;
        --muted: #64748B;
        --teal: #0E9F8A;
        --blue: #5269D8;
        --canvas: #F4F7FA;
        --line: #E4EAF0;
    }
    .stApp { background: var(--canvas); color: var(--ink); }
    [data-testid="stAppViewContainer"] > .main { background: var(--canvas); }
    [data-testid="stHeader"] { background: rgba(244, 247, 250, 0.88); }
    .block-container {
        max-width: 1360px;
        padding-top: 1.6rem;
        padding-bottom: 3rem;
    }
    [data-testid="stSidebar"] {
        background: #EDF2F6;
        border-right: 1px solid var(--line);
    }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
        color: var(--muted);
    }
    .hero {
        position: relative;
        overflow: hidden;
        padding: 2rem 2.2rem;
        margin: 0.3rem 0 1.25rem;
        color: white;
        border-radius: 22px;
        background: linear-gradient(112deg, #142F43 0%, #1B5966 58%, #168C80 100%);
        box-shadow: 0 14px 32px rgba(24, 66, 82, 0.16);
    }
    .hero:after {
        content: "";
        position: absolute;
        width: 250px;
        height: 250px;
        right: -55px;
        top: -135px;
        border: 1px solid rgba(255,255,255,0.18);
        border-radius: 50%;
        box-shadow: 0 0 0 28px rgba(255,255,255,0.04),
                    0 0 0 58px rgba(255,255,255,0.035);
    }
    .hero-kicker {
        margin-bottom: 0.55rem;
        color: #A8E5D8;
        font-size: 0.72rem;
        font-weight: 750;
        letter-spacing: 0.13em;
        text-transform: uppercase;
    }
    .hero h1 {
        margin: 0;
        color: white;
        font-size: clamp(2rem, 3.2vw, 2.8rem);
        letter-spacing: -0.045em;
        line-height: 1.1;
    }
    .hero p {
        max-width: 720px;
        margin: 0.7rem 0 0;
        color: #D8E9ED;
        font-size: 1rem;
        line-height: 1.6;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 0.55rem;
        border-bottom: 1px solid var(--line);
    }
    .stTabs [data-baseweb="tab"] {
        height: 3rem;
        padding: 0 1.1rem;
        color: #526170;
        background: rgba(255,255,255,0.55);
        border: 1px solid transparent;
        border-radius: 11px 11px 0 0;
        font-weight: 650;
    }
    .stTabs [aria-selected="true"] {
        color: var(--ink);
        background: white;
        border-color: var(--line);
        border-bottom-color: white;
    }
    div[data-testid="stMetric"] {
        min-height: 116px;
        padding: 1rem 1.15rem;
        background: white;
        border: 1px solid var(--line);
        border-radius: 16px;
        box-shadow: 0 5px 16px rgba(29, 55, 74, 0.045);
    }
    div[data-testid="stMetric"] label {
        color: var(--muted);
        font-size: 0.78rem;
        font-weight: 650;
    }
    div[data-testid="stMetric"] [data-testid="stMetricValue"] {
        color: var(--ink);
        font-size: 1.55rem;
        font-weight: 750;
    }
    .section-note {
        margin: -0.5rem 0 0.8rem;
        color: var(--muted);
        font-size: 0.9rem;
    }
    .insight-card {
        padding: 1.2rem 1.4rem;
        margin: 0.5rem 0 0.8rem;
        background: linear-gradient(110deg, #E8F6F2, #F1F8F9);
        border: 1px solid #D3EBE5;
        border-left: 5px solid var(--teal);
        border-radius: 14px;
        color: #23464A;
        line-height: 1.65;
    }
    .insight-card strong { color: #11695F; }
    [data-testid="stDataFrame"] {
        overflow: hidden;
        background: white;
        border: 1px solid var(--line);
        border-radius: 13px;
    }
    [data-testid="stExpander"] {
        background: rgba(255,255,255,0.72);
        border: 1px solid var(--line);
        border-radius: 13px;
    }
    h2, h3 { color: var(--ink); letter-spacing: -0.025em; }
    hr { border-color: var(--line); }
    </style>
    """,
    unsafe_allow_html=True,
)

synthetic_tab, retail_tab = st.tabs(
    ["Synthetic demo", "Real transaction analysis"]
)

with synthetic_tab:
    st.markdown(
        """
        <div class="hero">
          <div class="hero-kicker">SpendSmart / Synthetic demo</div>
          <h1>Find the signal in your funnel.</h1>
          <p>Explore spend segments, application completion, and a form experiment.
          All figures below come from generated sample data, not real businesses.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        industries = pd.read_sql_query(
            "SELECT DISTINCT industry FROM businesses ORDER BY industry",
            connection,
        )["industry"].tolist()
        selected_industry = st.sidebar.selectbox(
            "Synthetic demo industry",
            ["All industries"] + industries,
            help="This filter applies to the synthetic demo only.",
        )
        industry = (
            None if selected_industry == "All industries" else selected_industry
        )
        data = run_queries(connection, industry)

    segments = data["segments"]
    funnel = data["funnel"]
    ab = data["ab_test"]
    businesses = int(segments["businesses"].sum()) if not segments.empty else 0
    approval_rate = (
        segments["approved"].sum() / businesses if businesses else None
    )
    funnel_drop = biggest_funnel_drop(funnel)

    groups = {row["ab_group"]: row for _, row in ab.iterrows()}
    if "A" in groups and "B" in groups:
        group_a, group_b = groups["A"], groups["B"]
        p = p_value(
            int(group_a["submitted"]),
            int(group_a["started"]),
            int(group_b["submitted"]),
            int(group_b["started"]),
        )
        confidence_interval = proportion_difference_ci(
            int(group_a["submitted"]),
            int(group_a["started"]),
            int(group_b["submitted"]),
            int(group_b["started"]),
        )
        submit_gap = (
            group_b["submit_pct"] - group_a["submit_pct"]
            if pd.notna(group_a["submit_pct"]) and pd.notna(group_b["submit_pct"])
            else None
        )
    else:
        p = None
        confidence_interval = None
        submit_gap = None

    metric_columns = st.columns(4)
    metric_columns[0].metric("Businesses in view", f"{businesses:,}")
    metric_columns[1].metric(
        "Overall approval",
        f"{approval_rate:.1%}" if approval_rate is not None else "—",
    )
    metric_columns[2].metric(
        "Largest funnel drop",
        f"{funnel_drop[2]:.0%}" if funnel_drop else "—",
        help=(
            f"{funnel_drop[0]} to {funnel_drop[1]}"
            if funnel_drop
            else "Not enough funnel data"
        ),
    )
    metric_columns[3].metric(
        "B vs A submission gap",
        f"{submit_gap:+.1f} pp" if submit_gap is not None else "—",
        help="Difference in submission rates, in percentage points.",
    )

    st.divider()
    segment_column, recommendation_column = st.columns([1.45, 1])
    with segment_column:
        st.subheader("Spend segment performance")
        st.markdown(
            '<p class="section-note">Average monthly spend and approval rate by '
            "relative spend tier.</p>",
            unsafe_allow_html=True,
        )
        if segments.empty:
            st.info("No businesses match this industry filter.")
        else:
            chart_data = segments.copy()
            chart_data["segment"] = chart_data["segment"].str.replace(
                r"^\d+\s+", "", regex=True
            )
            segment_chart = (
                alt.Chart(chart_data)
                .mark_bar(cornerRadiusEnd=6, size=34)
                .encode(
                    y=alt.Y(
                        "segment:N",
                        sort=["High", "Medium", "Low"],
                        title=None,
                        axis=alt.Axis(labelFontSize=13),
                    ),
                    x=alt.X(
                        "avg_spend:Q",
                        title="Average monthly spend (INR)",
                        axis=alt.Axis(format="~s"),
                    ),
                    color=alt.Color(
                        "segment:N",
                        scale=alt.Scale(
                            domain=["High", "Medium", "Low"],
                            range=["#0E9F8A", "#5269D8", "#E6A23C"],
                        ),
                        legend=None,
                    ),
                    tooltip=[
                        alt.Tooltip("segment:N", title="Segment"),
                        alt.Tooltip(
                            "avg_spend:Q",
                            title="Average spend (INR)",
                            format=",.0f",
                        ),
                        alt.Tooltip(
                            "approval_pct:Q",
                            title="Approval rate (%)",
                            format=".1f",
                        ),
                        alt.Tooltip("businesses:Q", title="Businesses"),
                    ],
                )
                .properties(height=220)
            )
            st.altair_chart(chart_theme(segment_chart), width="stretch")
            st.dataframe(
                segments.drop(columns="approved").rename(
                    columns={
                        "segment": "Spend tier",
                        "businesses": "Businesses",
                        "avg_spend": "Average spend (INR)",
                        "approval_pct": "Approval (%)",
                    }
                ),
                hide_index=True,
                width="stretch",
            )

    with recommendation_column:
        st.subheader("Targeting insight")
        target = target_segment(segments)
        if target is None:
            st.info("No segment can be recommended for this filter.")
        else:
            segment, total_approval = target
            label = segment["segment"].split(" ", 1)[-1]
            st.markdown(
                f"""
                <div class="insight-card">
                  Consider the <strong>{label}</strong> segment: it has the
                  highest average spend among tiers with approval at or above
                  the filtered overall rate of <strong>{total_approval:.1%}</strong>.
                  <br><br>
                  Average spend: <strong>INR {segment['avg_spend']:,.0f}</strong>
                  <br>
                  Approval rate: <strong>{segment['approval_pct']:.1f}%</strong>
                </div>
                """,
                unsafe_allow_html=True,
            )
        if funnel_drop:
            st.markdown(
                f"""
                <div class="insight-card">
                  The largest observed drop is <strong>{funnel_drop[2]:.1%}</strong>,
                  from <strong>{funnel_drop[0]}</strong> to
                  <strong>{funnel_drop[1]}</strong>.
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.divider()
    funnel_column, experiment_column = st.columns(2)
    with funnel_column:
        st.subheader("Application funnel")
        st.markdown(
            '<p class="section-note">Businesses reaching each stage.</p>',
            unsafe_allow_html=True,
        )
        if funnel.empty or funnel["users"].sum() == 0:
            st.info("No funnel events match this industry filter.")
        else:
            funnel_chart_data = funnel.copy()
            funnel_chart_data["stage"] = funnel_chart_data["stage"].str.replace(
                r"^\d+\s+", "", regex=True
            )
            funnel_chart = (
                alt.Chart(funnel_chart_data)
                .mark_bar(cornerRadiusEnd=6, size=30)
                .encode(
                    y=alt.Y(
                        "stage:N",
                        sort=["Visited", "Started", "Submitted", "Approved"],
                        title=None,
                    ),
                    x=alt.X(
                        "users:Q",
                        title="Businesses",
                        axis=alt.Axis(format="~s"),
                    ),
                    color=alt.Color(
                        "stage:N",
                        scale=alt.Scale(
                            domain=["Visited", "Started", "Submitted", "Approved"],
                            range=["#AAB8C5", "#6F8BC7", "#5269D8", "#0E9F8A"],
                        ),
                        legend=None,
                    ),
                    tooltip=[
                        alt.Tooltip("stage:N", title="Stage"),
                        alt.Tooltip("users:Q", title="Businesses", format=","),
                    ],
                )
                .properties(height=245)
            )
            st.altair_chart(chart_theme(funnel_chart), width="stretch")

    with experiment_column:
        st.subheader("Form experiment")
        st.markdown(
            '<p class="section-note">Submission rate among businesses that started.</p>',
            unsafe_allow_html=True,
        )
        if ab.empty:
            st.info("No A/B observations match this industry filter.")
        else:
            ab_chart = (
                alt.Chart(ab)
                .mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6, size=54)
                .encode(
                    x=alt.X("ab_group:N", title=None, axis=alt.Axis(labelAngle=0)),
                    y=alt.Y(
                        "submit_pct:Q",
                        title="Submission rate (%)",
                        scale=alt.Scale(domain=[0, 100]),
                        axis=alt.Axis(format=".0f"),
                    ),
                    color=alt.Color(
                        "ab_group:N",
                        scale=alt.Scale(domain=["A", "B"], range=["#78879A", "#0E9F8A"]),
                        legend=None,
                    ),
                    tooltip=[
                        alt.Tooltip("ab_group:N", title="Form"),
                        alt.Tooltip(
                            "submit_pct:Q",
                            title="Submission rate (%)",
                            format=".1f",
                        ),
                        alt.Tooltip("started:Q", title="Started", format=","),
                        alt.Tooltip("submitted:Q", title="Submitted", format=","),
                    ],
                )
                .properties(height=245)
            )
            st.altair_chart(chart_theme(ab_chart), width="stretch")
            if p is None:
                st.info(
                    "The A/B result is not assessable for this filter "
                    "(insufficient observations or no rate variation)."
                )
            else:
                significance = (
                    "statistically significant"
                    if p < 0.05
                    else "not statistically significant"
                )
                st.metric(
                    "Two-sided p-value",
                    f"{p:.4f}",
                    delta=significance,
                    delta_color="off",
                    help=(
                        "Using a 0.05 threshold. Statistical significance does "
                        "not show business impact."
                    ),
                )
            if confidence_interval is not None:
                st.caption(
                    "Approx. 95% CI for B - A (Newcombe/Wilson): "
                    f"{confidence_interval[0] * 100:+.1f} to "
                    f"{confidence_interval[1] * 100:+.1f} percentage points. "
                    "If the interval includes 0, the data are compatible with "
                    "no rate difference."
                )
    st.caption(
        "Synthetic results demonstrate analysis only; they are not evidence "
        "of real-world business impact."
    )

with retail_tab:
    st.markdown(
        """
        <div class="hero">
          <div class="hero-kicker">SpendSmart / Real transaction analysis</div>
          <h1>Understand customer value.</h1>
          <p>Explore customer spend tiers and revenue patterns in UCI Online Retail II.
          This historical transaction dataset is kept separate from the synthetic demo.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if not WORKBOOK_PATH.exists():
        st.info(
            "The UCI workbook is not bundled with this app. Download it from "
            "UCI to enable real transaction analysis (about 44 MB)."
        )
        if st.button(
            "Download workbook from UCI",
            type="primary",
            key="download_uci_workbook",
        ):
            try:
                with st.spinner("Downloading the Online Retail II workbook..."):
                    download_workbook(WORKBOOK_PATH)
                st.success("Workbook downloaded. Preparing the analysis...")
                st.rerun()
            except (OSError, ValueError) as error:
                st.error(f"Could not download the UCI workbook: {error}")
    else:
        workbook_stat = WORKBOOK_PATH.stat()
        try:
            with st.spinner("Loading and preparing the transaction workbook..."):
                removal_counts = cached_retail_import(
                    str(WORKBOOK_PATH),
                    str(DATABASE_PATH),
                    workbook_stat.st_mtime_ns,
                    workbook_stat.st_size,
                )
            with closing(sqlite3.connect(DATABASE_PATH)) as connection:
                results = run_retail_queries(connection)

            segment_summary = results["segments"]
            customer_metrics = results["customers"]
            monthly_revenue = results["monthly_revenue"]
            yearly_revenue = results["monthly_revenue_by_year"]
            cohort_retention = results["cohort_retention"]
            total_revenue = (
                float(segment_summary["revenue_gbp"].sum())
                if not segment_summary.empty
                else 0.0
            )
            top_segment = (
                segment_summary.sort_values("revenue_gbp", ascending=False).iloc[0]
                if not segment_summary.empty
                else None
            )

            st.caption(
                "Monetary values are in GBP. Cleaning removes rows with no customer "
                "ID, cancelled invoices, non-positive quantity or price, and exact duplicates."
            )
            retail_metrics = st.columns(4)
            retail_metrics[0].metric(
                "Clean transactions", f"{removal_counts['Rows loaded']:,}"
            )
            retail_metrics[1].metric(
                "Customers", f"{len(customer_metrics):,}"
            )
            retail_metrics[2].metric("Total revenue", f"£{total_revenue:,.0f}")
            retail_metrics[3].metric(
                "Top revenue tier",
                (
                    f"{top_segment['segment']} · "
                    f"{top_segment['revenue_share_pct']:.1f}%"
                    if top_segment is not None
                    else "—"
                ),
            )

            with st.expander("Cleaning audit — rows removed", expanded=False):
                st.dataframe(
                    pd.DataFrame(
                        [
                            {"Cleaning rule": step, "Rows removed": count}
                            for step, count in removal_counts.items()
                            if step != "Rows loaded"
                        ]
                    ),
                    hide_index=True,
                    width="stretch",
                )

            st.divider()
            revenue_column, segment_column = st.columns([1.45, 1])
            with revenue_column:
                st.subheader("Monthly revenue")
                st.markdown(
                    '<p class="section-note">Revenue from cleaned transactions over time.</p>',
                    unsafe_allow_html=True,
                )
                if monthly_revenue.empty:
                    st.info("No monthly revenue to display.")
                else:
                    month_data = monthly_revenue.copy()
                    month_data["month"] = pd.to_datetime(
                        month_data["month"] + "-01"
                    )
                    month_x = alt.X(
                        "month:T",
                        title=None,
                        axis=alt.Axis(format="%b %y", labelAngle=-35, tickCount=8),
                    )
                    revenue_y = alt.Y(
                        "revenue_gbp:Q",
                        title="Revenue (GBP)",
                        axis=alt.Axis(format="~s"),
                    )
                    revenue_area = alt.Chart(month_data).mark_area(
                        color="#0E9F8A", opacity=0.13
                    ).encode(
                        x=month_x,
                        y=revenue_y,
                        tooltip=[
                            alt.Tooltip("month:T", title="Month", format="%B %Y"),
                            alt.Tooltip(
                                "revenue_gbp:Q",
                                title="Revenue (GBP)",
                                format=",.2f",
                            ),
                        ],
                    )
                    revenue_line = alt.Chart(month_data).mark_line(
                        color="#0E9F8A", strokeWidth=3, point=True
                    ).encode(
                        x=month_x,
                        y=revenue_y,
                        tooltip=[
                            alt.Tooltip("month:T", title="Month", format="%B %Y"),
                            alt.Tooltip(
                                "revenue_gbp:Q",
                                title="Revenue (GBP)",
                                format=",.2f",
                            ),
                        ],
                    )
                    monthly_chart = (revenue_area + revenue_line).properties(
                        height=320
                    )
                    st.altair_chart(chart_theme(monthly_chart), width="stretch")

            with segment_column:
                st.subheader("Revenue share by spend tier")
                st.markdown(
                    '<p class="section-note">Customers are ranked by total spend and split into three tiers.</p>',
                    unsafe_allow_html=True,
                )
                if segment_summary.empty:
                    st.info("No transactions remain after cleaning.")
                else:
                    share_chart = (
                        alt.Chart(segment_summary)
                        .mark_bar(cornerRadiusEnd=6, size=32)
                        .encode(
                            y=alt.Y(
                                "segment:N",
                                sort=["High", "Medium", "Low"],
                                title=None,
                                axis=alt.Axis(labelFontSize=13),
                            ),
                            x=alt.X(
                                "revenue_share_pct:Q",
                                title="Revenue share (%)",
                                axis=alt.Axis(format=".0f"),
                            ),
                            color=alt.Color(
                                "segment:N",
                                scale=alt.Scale(
                                    domain=["High", "Medium", "Low"],
                                    range=["#0E9F8A", "#5269D8", "#E6A23C"],
                                ),
                                legend=None,
                            ),
                            tooltip=[
                                alt.Tooltip("segment:N", title="Spend tier"),
                                alt.Tooltip(
                                    "revenue_share_pct:Q",
                                    title="Revenue share (%)",
                                    format=".2f",
                                ),
                                alt.Tooltip(
                                    "customers:Q", title="Customers", format=","
                                ),
                                alt.Tooltip(
                                    "revenue_gbp:Q",
                                    title="Revenue (GBP)",
                                    format=",.2f",
                                ),
                            ],
                        )
                        .properties(height=230)
                    )
                    st.altair_chart(chart_theme(share_chart), width="stretch")
                    st.dataframe(
                        segment_summary.rename(
                            columns={
                                "segment": "Spend tier",
                                "customers": "Customers",
                                "revenue_gbp": "Revenue (GBP)",
                                "revenue_share_pct": "Revenue share (%)",
                            }
                        ),
                        hide_index=True,
                        width="stretch",
                    )

            st.divider()
            st.subheader("Year-over-year monthly revenue")
            st.markdown(
                '<p class="section-note">Compare each calendar month across years; '
                "the first and last years in the source period may be partial.</p>",
                unsafe_allow_html=True,
            )
            if yearly_revenue.empty:
                st.info("No year-over-year revenue to display.")
            else:
                yearly_data = yearly_revenue.copy()
                yearly_data["month"] = yearly_data["month_number"].map(
                    lambda month: calendar.month_abbr[int(month)]
                )
                month_order = list(calendar.month_abbr)[1:]
                yearly_chart = (
                    alt.Chart(yearly_data)
                    .mark_line(point=True, strokeWidth=2.5)
                    .encode(
                        x=alt.X(
                            "month:N",
                            sort=month_order,
                            title="Month",
                            axis=alt.Axis(labelAngle=0),
                        ),
                        y=alt.Y(
                            "revenue_gbp:Q",
                            title="Revenue (GBP)",
                            axis=alt.Axis(format="~s"),
                        ),
                        color=alt.Color(
                            "year:N",
                            title="Year",
                            scale=alt.Scale(scheme="tableau10"),
                        ),
                        tooltip=[
                            alt.Tooltip("year:O", title="Year"),
                            alt.Tooltip("month:N", title="Month"),
                            alt.Tooltip(
                                "revenue_gbp:Q",
                                title="Revenue (GBP)",
                                format=",.2f",
                            ),
                        ],
                    )
                    .properties(height=300)
                )
                st.altair_chart(chart_theme(yearly_chart), width="stretch")

            st.divider()
            st.subheader("Customer cohort retention")
            st.markdown(
                '<p class="section-note">Each row groups customers by their first '
                "purchase month. Month 0 is their first month; later cells show the "
                "percentage who purchased again.</p>",
                unsafe_allow_html=True,
            )
            if cohort_retention.empty:
                st.info("Not enough transaction history to calculate retention.")
            else:
                cohort_data = cohort_retention.copy()
                cohort_data["cohort_label"] = pd.to_datetime(
                    cohort_data["cohort_month"]
                ).dt.strftime("%b %Y")
                cohort_order = (
                    cohort_data[["cohort_month", "cohort_label"]]
                    .drop_duplicates()
                    .sort_values("cohort_month")["cohort_label"]
                    .tolist()
                )
                cohort_chart = (
                    alt.Chart(cohort_data)
                    .mark_rect(stroke="white", strokeWidth=1)
                    .encode(
                        x=alt.X(
                            "month_number:O",
                            title="Months since first purchase",
                            axis=alt.Axis(labelAngle=0),
                        ),
                        y=alt.Y(
                            "cohort_label:N",
                            title="First purchase month",
                            sort=list(reversed(cohort_order)),
                        ),
                        color=alt.Color(
                            "retention_pct:Q",
                            title="Returning customers (%)",
                            scale=alt.Scale(
                                domain=[0, 100],
                                range=["#F1F5F9", "#B7E3D8", "#0E9F8A", "#14532D"],
                            ),
                        ),
                        tooltip=[
                            alt.Tooltip("cohort_label:N", title="Cohort"),
                            alt.Tooltip("month_number:O", title="Month number"),
                            alt.Tooltip(
                                "active_customers:Q",
                                title="Active customers",
                                format=",",
                            ),
                            alt.Tooltip(
                                "cohort_customers:Q",
                                title="Customers in cohort",
                                format=",",
                            ),
                            alt.Tooltip(
                                "retention_pct:Q",
                                title="Retention (%)",
                                format=".1f",
                            ),
                        ],
                    )
                    .properties(height=max(300, min(600, len(cohort_order) * 22)))
                )
                st.altair_chart(chart_theme(cohort_chart), width="stretch")

            with st.expander("Customer-level metrics", expanded=False):
                st.dataframe(
                    customer_metrics.rename(
                        columns={
                            "customer_id": "Customer ID",
                            "total_spend": "Total spend (GBP)",
                            "order_count": "Order count",
                            "last_purchase_date": "Last purchase date",
                            "segment": "Spend tier",
                        }
                    ),
                    hide_index=True,
                    width="stretch",
                )
            st.caption(
                "Source: UCI Online Retail II, Daqing Chen (2012), CC BY 4.0. "
                "Historical retailer transactions are descriptive and not a "
                "forecast or guarantee of future performance."
            )
        except (OSError, ValueError, sqlite3.Error) as error:
            st.error(f"Could not load or analyze the retail workbook: {error}")
