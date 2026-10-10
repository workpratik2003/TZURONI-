"""
analytics/app/app.py
────────────────────────────────────────────────────────────────────────
CrowdWisdomTrading — Market Data Analytics & Intelligence Dashboard
Power BI Alternative (Streamlit + Plotly)

Features:
- Live DB connection or automatic fallback to local CSV (sample dataset)
- Explicit data source tagging (LIVE vs SAMPLE)
- Overview & Trends tab (Volume, Deal counts, Bulk vs Block splits)
- Stock Analysis tab (Top traded symbols, price distributions, deal sizes)
- Data Quality & Audit log tab (Ingestion history, missing field metrics)
"""

import sys
import os
from pathlib import Path
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# Add repository root to path for imports
ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

try:
    from analytics.pipeline.db import AnalyticsDB
    from analytics.pipeline.config import DB_CONFIG
    HAS_DB_MODULE = True
except ImportError:
    HAS_DB_MODULE = False

# Page Configuration
st.set_page_config(
    page_title="CrowdWisdomTrading | Market Intelligence",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS styling for polished UI
st.markdown("""
<style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        color: #1E293B;
        margin-bottom: 0px;
    }
    .sub-header {
        font-size: 1.0rem;
        color: #64748B;
        margin-bottom: 20px;
    }
    .badge-live {
        background-color: #059669;
        color: white;
        padding: 4px 12px;
        border-radius: 12px;
        font-size: 0.85rem;
        font-weight: 600;
    }
    .badge-sample {
        background-color: #D97706;
        color: white;
        padding: 4px 12px;
        border-radius: 12px;
        font-size: 0.85rem;
        font-weight: 600;
    }
    .metric-card {
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 8px;
        padding: 16px;
        text-align: center;
    }
</style>
""", unsafe_allow_html=True)


@st.cache_data(ttl=300)
def load_data():
    """Load dataset from PostgreSQL if available, otherwise fallback to local CSV."""
    df = pd.DataFrame()
    source_tag = "SAMPLE"
    db_connected = False

    if HAS_DB_MODULE:
        try:
            db = AnalyticsDB(DB_CONFIG)
            if db.connect():
                deals = db.fetch_all("SELECT * FROM market_deals ORDER BY deal_date DESC, created_at DESC")
                db.close()
                if deals:
                    df = pd.DataFrame(deals)
                    db_connected = True
                    # Check source_type column
                    if "source_type" in df.columns and (df["source_type"] == "LIVE").any():
                        source_tag = "LIVE"
                    else:
                        source_tag = "SAMPLE (PostgreSQL)"
        except Exception:
            db_connected = False

    if df.empty:
        # Fallback to local sample CSV via ingestion pipeline
        csv_path = ROOT_DIR / "analytics" / "data" / "sample_nse_deals.csv"
        if csv_path.exists():
            from analytics.pipeline.ingest import ingest_from_sample
            df, _ = ingest_from_sample(str(csv_path))
            source_tag = "SAMPLE (Local CSV Fallback)"
        else:
            # Generate mock empty structure if nothing exists
            df = pd.DataFrame(columns=[
                "deal_date", "symbol", "security_name", "client_name", 
                "deal_type", "transaction_type", "quantity", "trade_price", "source_type"
            ])
            source_tag = "NO DATA FOUND"

    # Preprocess date
    if not df.empty and "deal_date" in df.columns:
        df["deal_date"] = pd.to_datetime(df["deal_date"]).dt.date

    # Fill default deal_type if missing
    if "deal_type" in df.columns:
        df["deal_type"] = df["deal_type"].fillna("BULK").str.upper()

    return df, source_tag, db_connected


# Header section
df_raw, source_tag, db_connected = load_data()

col_title, col_badge = st.columns([4, 1])
with col_title:
    st.markdown('<div class="main-header">CrowdWisdomTrading Analytics Platform</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">NSE Bulk & Block Deal Market Intelligence & Data Quality Suite</div>', unsafe_allow_html=True)

with col_badge:
    st.markdown("<br>", unsafe_allow_html=True)
    if "LIVE" in source_tag:
        st.markdown(f'<span class="badge-live">● System Status: {source_tag}</span>', unsafe_allow_html=True)
    else:
        st.markdown(f'<span class="badge-sample">▲ Data Status: {source_tag}</span>', unsafe_allow_html=True)

st.divider()

if df_raw.empty:
    st.warning("No deal records available. Run `python analytics/data/generate_sample.py` or ingest live data using `python analytics/pipeline/ingest.py`.")
    st.stop()

# Sidebar Filters
st.sidebar.header("🔍 Filter Dashboard")

min_date = df_raw["deal_date"].min()
max_date = df_raw["deal_date"].max()

date_range = st.sidebar.date_input(
    "Select Date Range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

deal_types = ["ALL"] + sorted(list(df_raw["deal_type"].unique()))
selected_type = st.sidebar.selectbox("Deal Type", deal_types)

transaction_opts = ["ALL"] + sorted(list(df_raw["transaction_type"].dropna().unique()))
selected_tx = st.sidebar.selectbox("Transaction Type (BUY/SELL)", transaction_opts)

symbols = sorted(list(df_raw["symbol"].dropna().unique()))
selected_symbols = st.sidebar.multiselect("Search / Filter Stock Symbol", symbols, default=[])

# Apply filters
df_filtered = df_raw.copy()

if isinstance(date_range, tuple) and len(date_range) == 2:
    df_filtered = df_filtered[
        (df_filtered["deal_date"] >= date_range[0]) & 
        (df_filtered["deal_date"] <= date_range[1])
    ]

if selected_type != "ALL":
    df_filtered = df_filtered[df_filtered["deal_type"] == selected_type]

if selected_tx != "ALL":
    df_filtered = df_filtered[df_filtered["transaction_type"] == selected_tx]

if selected_symbols:
    df_filtered = df_filtered[df_filtered["symbol"].isin(selected_symbols)]

# Top KPI Summary Cards
kpi1, kpi2, kpi3, kpi4, kpi5 = st.columns(5)

total_deals = len(df_filtered)
total_qty = df_filtered["quantity"].sum() if "quantity" in df_filtered.columns else 0
bulk_deals = len(df_filtered[df_filtered["deal_type"] == "BULK"])
block_deals = len(df_filtered[df_filtered["deal_type"] == "BLOCK"])
unique_stocks = df_filtered["symbol"].nunique() if "symbol" in df_filtered.columns else 0

with kpi1:
    st.metric("Total Deals", f"{total_deals:,}")
with kpi2:
    st.metric("Total Quantity Traded", f"{total_qty:,.0f}")
with kpi3:
    st.metric("Bulk Deals", f"{bulk_deals:,}")
with kpi4:
    st.metric("Block Deals", f"{block_deals:,}")
with kpi5:
    st.metric("Unique Stocks", f"{unique_stocks:,}")

st.write("")

# Main Dashboard Navigation Tabs
tab_overview, tab_stocks, tab_quality = st.tabs([
    "📊 Overview & Market Trends", 
    "📈 Stock & Client Analysis", 
    "🛡️ Data Quality & Audit"
])

# ==========================================
# TAB 1: OVERVIEW & TRENDS
# ==========================================
with tab_overview:
    st.subheader("Daily Deal Activity & Volume Trends")
    
    col_chart1, col_chart2 = st.columns([2, 1])

    with col_chart1:
        daily_trends = df_filtered.groupby(["deal_date", "deal_type"]).size().reset_index(name="deal_count")
        fig_trend = px.bar(
            daily_trends,
            x="deal_date",
            y="deal_count",
            color="deal_type",
            title="Daily Deal Counts (Bulk vs Block)",
            labels={"deal_date": "Date", "deal_count": "Number of Deals", "deal_type": "Type"},
            barmode="stack",
            color_discrete_map={"BULK": "#2563EB", "BLOCK": "#7C3AED"}
        )
        fig_trend.update_layout(height=400, margin=dict(l=20, r=20, t=40, b=20))
        st.plotly_chart(fig_trend, use_container_width=True)

    with col_chart2:
        tx_dist = df_filtered["transaction_type"].value_counts().reset_index()
        tx_dist.columns = ["Type", "Count"]
        fig_pie = px.pie(
            tx_dist,
            values="Count",
            names="Type",
            title="BUY vs SELL Transaction Breakdown",
            color_discrete_sequence=["#10B981", "#EF4444", "#F59E0B"]
        )
        fig_pie.update_layout(height=400, margin=dict(l=20, r=20, t=40, b=20))
        st.plotly_chart(fig_pie, use_container_width=True)

    st.subheader("Monthly Activity Snapshot")
    if not df_filtered.empty:
        df_filtered["year_month"] = pd.to_datetime(df_filtered["deal_date"]).dt.to_period("M").astype(str)
        monthly_summary = df_filtered.groupby("year_month").agg(
            total_deals=("symbol", "count"),
            unique_symbols=("symbol", "nunique"),
            total_quantity=("quantity", "sum"),
            avg_price=("trade_price", "mean")
        ).reset_index()
        st.dataframe(monthly_summary, use_container_width=True)


# ==========================================
# TAB 2: STOCK & CLIENT ANALYSIS
# ==========================================
with tab_stocks:
    st.subheader("Top Traded Symbols & Deal Distribution")

    col_sym1, col_sym2 = st.columns(2)

    with col_sym1:
        top_syms = df_filtered["symbol"].value_counts().head(10).reset_index()
        top_syms.columns = ["Symbol", "Deal Count"]
        fig_top_sym = px.bar(
            top_syms,
            x="Deal Count",
            y="Symbol",
            orientation="h",
            title="Top 10 Most Active Symbols (by Deal Count)",
            color="Deal Count",
            color_continuous_scale="Blues"
        )
        fig_top_sym.update_layout(yaxis=dict(autorange="reversed"), height=400)
        st.plotly_chart(fig_top_sym, use_container_width=True)

    with col_sym2:
        if "trade_price" in df_filtered.columns:
            fig_price_dist = px.histogram(
                df_filtered,
                x="trade_price",
                color="deal_type",
                nbins=30,
                title="Trade Price Distribution (INR)",
                labels={"trade_price": "Execution Price (₹)"},
                barmode="overlay",
                opacity=0.75
            )
            fig_price_dist.update_layout(height=400)
            st.plotly_chart(fig_price_dist, use_container_width=True)

    st.markdown("##### Detailed Deals Ledger")
    st.dataframe(
        df_filtered[[
            "deal_date", "symbol", "company_name", "client_name", 
            "deal_type", "transaction_type", "quantity", "trade_price"
        ]].sort_values("deal_date", ascending=False),
        use_container_width=True,
        height=300
    )


# ==========================================
# TAB 3: DATA QUALITY & AUDIT
# ==========================================
with tab_quality:
    st.subheader("Data Pipeline Quality & Health Check")

    dq1, dq2, dq3 = st.columns(3)
    
    missing_clients = df_filtered["client_name"].isna().sum()
    missing_prices = df_filtered["trade_price"].isna().sum() if "trade_price" in df_filtered.columns else 0
    total_records = len(df_filtered)

    with dq1:
        st.metric("Total Records Filtered", f"{total_records:,}")
    with dq2:
        st.metric("Missing Client Names", f"{missing_clients} ({missing_clients/max(total_records,1):.1%})")
    with dq3:
        st.metric("Missing Trade Prices", f"{missing_prices} ({missing_prices/max(total_records,1):.1%})")

    st.write("")
    st.markdown("#### Data Ingestion & Governance Notes")
    st.info("""
    - **Database Mode:** Connected via PostgreSQL (`AnalyticsDB`). Parameterised queries & `ON CONFLICT DO NOTHING` natural deduplication key (`deal_date`, `symbol`, `client_name`, `quantity`, `trade_price`, `deal_type`).
    - **Source Tagging:** All ingested data carries explicit `source_type` (`LIVE` from NSE API connector vs `SAMPLE` from synthetic data generator).
    - **Market Integrity Notice:** High transaction volume or large block deals reflect institutional portfolio reshuffling or liquidity transfers and should not be interpreted as guaranteed bullish/bearish directional signals.
    """)

    if HAS_DB_MODULE and db_connected:
        st.markdown("#### Ingestion Audit Log (PostgreSQL)")
        try:
            db = AnalyticsDB(DB_CONFIG)
            if db.connect():
                logs = db.fetch_all("SELECT * FROM ingestion_log ORDER BY run_timestamp DESC LIMIT 10")
                db.close()
                if logs:
                    st.dataframe(pd.DataFrame(logs), use_container_width=True)
                else:
                    st.caption("No ingestion logs recorded yet.")
        except Exception as e:
            st.caption(f"Could not load audit log: {e}")
    else:
        st.caption("Running in Fallback CSV mode. Ingestion audit log available when PostgreSQL database is connected.")

st.sidebar.divider()
st.sidebar.caption("CrowdWisdomTrading AI Platform v2.0-analytics")
