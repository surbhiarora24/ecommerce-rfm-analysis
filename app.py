import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(page_title="Quant Customer & Risk Suite", layout="wide")

@st.cache_data
def load_all_data():
    rfm = pd.read_csv("data/rfm_segmented.csv")
    monthly = pd.read_csv("data/monthly_trends.csv")
    cohort = pd.read_csv("data/cohort_retention.csv", index_col=0)
    leak_country = pd.read_csv("data/revenue_leakage_country.csv")
    leak_skus = pd.read_csv("data/top_cancelled_skus.csv")
    return rfm, monthly, cohort, leak_country, leak_skus

rfm, monthly, cohort, leak_country, leak_skus = load_all_data()

# Sidebar Global Filters
st.sidebar.header("Portfolio Filters")
countries = sorted(rfm["Country"].unique())
default_country = ["United Kingdom"] if "United Kingdom" in countries else [countries[0]]
selected_countries = st.sidebar.multiselect("Select Market (Country)", options=countries, default=default_country)

segments = sorted(rfm["Segment"].unique())
selected_segments = st.sidebar.multiselect("Select Cohort Segment", options=segments, default=segments)

filtered_rfm = rfm[
    (rfm["Country"].isin(selected_countries)) &
    (rfm["Segment"].isin(selected_segments))
]
filtered_monthly = monthly[monthly["Country"].isin(selected_countries)].groupby("InvoiceMonth", as_index=False).sum(numeric_only=True)
filtered_leak = leak_country[leak_country["Country"].isin(selected_countries)]

# Header
st.title("Quantitative Customer Valuation, Risk & Revenue Leakage Suite")
st.caption("BG/NBD + Gamma-Gamma Probabilistic CLV | 5,000-Run Monte Carlo Stress Testing | Operational Refund Leakage")

# Concentration Risk Calculation
if not filtered_rfm.empty:
    sorted_clv = filtered_rfm.sort_values(by="Prob_CLV_6M", ascending=False)
    top_15_count = max(1, int(len(sorted_clv) * 0.15))
    top_15_share = (sorted_clv.head(top_15_count)["Prob_CLV_6M"].sum() / max(sorted_clv["Prob_CLV_6M"].sum(), 1)) * 100
    champ_6m = filtered_rfm[filtered_rfm["Segment"] == "Champions"]["Prob_CLV_6M"].sum()
    st.warning(f"**Concentration Risk Alert:** Top **15%** of buyers account for **{top_15_share:.1f}%** of projected 6-month revenue. Champions segment projected 6M cash inflow: **${champ_6m:,.0f}**.")

# Top KPI Row
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Active Customers", f"{filtered_rfm['CustomerID'].nunique():,}")
k2.metric("Historical Net Rev", f"${filtered_rfm['Monetary'].sum():,.0f}")
k3.metric("Projected 6M CLV", f"${filtered_rfm['Prob_CLV_6M'].sum():,.0f}")
k4.metric("Avg P(Alive)", f"{filtered_rfm['P_Alive'].mean():.1f}%")
total_leak_loss = filtered_leak["CancelledLoss"].sum()
k5.metric("Cancelled Leakage", f"${total_leak_loss:,.0f}", delta=f"-{filtered_leak['LeakageRatePct'].mean():.1f}% Gross", delta_color="inverse")

st.divider()

# 4 Tabs
tab1, tab2, tab3, tab4 = st.tabs([
    "🔮 Probabilistic CLV (BG/NBD)",
    "🎲 Monte Carlo Risk Simulation",
    "🚨 Revenue Leakage & Returns",
    "📈 Cohort Retention & Export"
])

# TAB 1: BG/NBD + Gamma-Gamma CLV
with tab1:
    c1, c2 = st.columns(2)
    with c1:
        seg_clv = filtered_rfm.groupby("Segment", as_index=False).agg(
            Customers=("CustomerID", "count"),
            Historical_Rev=("Monetary", "sum"),
            Projected_6M_CLV=("Prob_CLV_6M", "sum"),
            Avg_P_Alive=("P_Alive", "mean")
        )
        fig_clv = px.bar(
            seg_clv, x="Segment", y=["Historical_Rev", "Projected_6M_CLV"],
            barmode="group", title="Historical Revenue vs. 6-Month Projected CLV ($)",
            template="plotly_dark"
        )
        st.plotly_chart(fig_clv, use_container_width=True)

    with c2:
        fig_alive = px.scatter(
            filtered_rfm, x="Recency", y="P_Alive", color="Segment",
            size="Prob_CLV_6M", hover_data=["CustomerID", "Exp_Purchases_6M", "Prob_CLV_6M"],
            title="Customer Survival Probability P(Alive) vs. Recency Days",
            template="plotly_dark"
        )
        st.plotly_chart(fig_alive, use_container_width=True)

# TAB 2: Monte Carlo Revenue Stress Testing
with tab2:
    st.subheader("12-Month Forward Revenue Monte Carlo Simulation (5,000 Runs)")
    col_ctrl1, col_ctrl2 = st.columns(2)
    ret_shock = col_ctrl1.slider("Retention Rate Stress Shock (%)", min_value=-15.0, max_value=15.0, value=0.0, step=1.0)
    aov_vol = col_ctrl2.slider("Order Value Volatility (% Std Dev)", min_value=5.0, max_value=30.0, value=12.0, step=1.0)

    # Base metrics from filtered data
    base_customers = max(1, filtered_rfm["CustomerID"].nunique())
    base_aov = max(10.0, filtered_rfm["Exp_AOV"].mean())
    base_monthly_freq = max(0.05, filtered_rfm["Exp_Purchases_6M"].mean() / 6.0)
    base_retention = np.clip(0.32 + (ret_shock / 100.0), 0.05, 0.95)

    # Run 5,000 simulations
    np.random.seed(42)
    n_sims = 5000
    sim_revenues = np.zeros(n_sims)

    for m in range(1, 13):
        active_factor = (base_retention ** (m / 3.0))
        monthly_orders = np.random.normal(loc=base_customers * base_monthly_freq * active_factor, scale=base_customers * 0.03, size=n_sims)
        monthly_orders = np.maximum(monthly_orders, 0)
        sim_aov = np.random.normal(loc=base_aov, scale=base_aov * (aov_vol / 100.0), size=n_sims)
        sim_revenues += monthly_orders * np.maximum(sim_aov, 1)

    p5, p50, p95 = np.percentile(sim_revenues, [5, 50, 95])

    m1, m2, m3 = st.columns(3)
    m1.metric("Worst-Case (5th Percentile)", f"${p5:,.0f}")
    m2.metric("Expected Median (50th Percentile)", f"${p50:,.0f}")
    m3.metric("Best-Case (95th Percentile)", f"${p95:,.0f}")

    fig_mc = px.histogram(
        x=sim_revenues, nbins=60,
        title=f"Distribution of Simulated 12-Month Revenue (Retention Shock: {ret_shock:+.0f}%)",
        labels={"x": "Projected 12-Month Revenue ($)", "y": "Simulation Frequency"},
        template="plotly_dark"
    )
    fig_mc.add_vline(x=p5, line_dash="dash", line_color="red", annotation_text="5% VaR")
    fig_mc.add_vline(x=p50, line_dash="solid", line_color="green", annotation_text="Median")
    fig_mc.add_vline(x=p95, line_dash="dash", line_color="cyan", annotation_text="95% Upside")
    st.plotly_chart(fig_mc, use_container_width=True)

# TAB 3: Cancelled Orders & Revenue Leakage
with tab3:
    st.subheader("Operational Return Risk & Margin Leakage Audit")
    l1, l2 = st.columns(2)
    with l1:
        top_countries_leak = leak_country.head(10)
        fig_leak_c = px.bar(
            top_countries_leak, x="Country", y=["NetRevenue", "CancelledLoss"],
            barmode="stack", title="Top 10 Markets: Net Revenue vs. Cancelled Leakage ($)",
            template="plotly_dark"
        )
        st.plotly_chart(fig_leak_c, use_container_width=True)

    with l2:
        fig_sku = px.bar(
            leak_skus.head(10), x="RevenueLost", y="Description", orientation="h",
            title="Top 10 High-Leakage Products (Cancelled Orders)",
            template="plotly_dark"
        )
        fig_sku.update_layout(yaxis=dict(autorange="reversed"))
        st.plotly_chart(fig_sku, use_container_width=True)

    st.dataframe(leak_country, use_container_width=True)

# TAB 4: Cohort Heatmap & Data Export
with tab4:
    st.subheader("Monthly Cohort Retention Heatmap (%)")
    cohort_display = cohort.iloc[-12:, :12]
    fig_heat = px.imshow(
        cohort_display, text_auto=".0f", aspect="auto",
        color_continuous_scale="Blues",
        labels=dict(x="Months Since First Purchase", y="Acquisition Cohort", color="Retention %")
    )
    st.plotly_chart(fig_heat, use_container_width=True)

    st.subheader("Customer Valuation & Risk Export Table")
    st.dataframe(
        filtered_rfm[["CustomerID", "Country", "Segment", "P_Alive", "Exp_Purchases_6M", "Exp_AOV", "Prob_CLV_6M", "Monetary"]]
        .sort_values(by="Prob_CLV_6M", ascending=False),
        use_container_width=True
    )
    csv_data = filtered_rfm.to_csv(index=False).encode("utf-8")
    st.download_button("Download Quant CLV & Risk Report (CSV)", data=csv_data, file_name="quant_clv_risk_report.csv", mime="text/csv")