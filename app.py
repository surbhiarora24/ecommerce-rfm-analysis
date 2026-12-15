import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px

st.set_page_config(page_title="Customer Valuation & Risk Analytics", layout="wide")

@st.cache_data
def load_data():
    rfm = pd.read_csv("data/rfm_segmented.csv")
    monthly = pd.read_csv("data/monthly_trends.csv")
    cohort = pd.read_csv("data/cohort_retention.csv", index_col=0)
    leak_country = pd.read_csv("data/revenue_leakage_country.csv")
    leak_skus = pd.read_csv("data/top_cancelled_skus.csv")
    return rfm, monthly, cohort, leak_country, leak_skus

rfm, monthly, cohort, leak_country, leak_skus = load_data()

# Sidebar filters
st.sidebar.header("Filters")
countries = sorted(rfm["Country"].unique())
default_country = ["United Kingdom"] if "United Kingdom" in countries else [countries[0]]
selected_countries = st.sidebar.multiselect("Country", options=countries, default=default_country)

segments = sorted(rfm["Segment"].unique())
selected_segments = st.sidebar.multiselect("Customer Segment", options=segments, default=segments)

if not selected_countries or not selected_segments:
    st.warning("Select at least one country and one segment from the sidebar to view metrics.")
    st.stop()

filtered_rfm = rfm[
    (rfm["Country"].isin(selected_countries)) &
    (rfm["Segment"].isin(selected_segments))
]
filtered_leak = leak_country[leak_country["Country"].isin(selected_countries)]

st.title("Customer Valuation, Risk & Revenue Leakage Dashboard")
st.caption("BG/NBD & Gamma-Gamma CLV | Monte Carlo Revenue Simulation | Order Cancellation Audit")

# Top 15% concentration check
sorted_clv = filtered_rfm.sort_values(by="Prob_CLV_6M", ascending=False)
top_15_n = max(1, int(len(sorted_clv) * 0.15))
total_proj_clv = max(sorted_clv["Prob_CLV_6M"].sum(), 1.0)
top_15_share = (sorted_clv.head(top_15_n)["Prob_CLV_6M"].sum() / total_proj_clv) * 100
champ_6m = filtered_rfm[filtered_rfm["Segment"] == "Champions"]["Prob_CLV_6M"].sum()

st.info(
    f"Top 15% of customers drive {top_15_share:.1f}% of projected 6-month revenue. "
    f"Champions segment projected 6M inflow: ${champ_6m:,.0f}."
)

# Summary metrics
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Active Customers", f"{filtered_rfm['CustomerID'].nunique():,}")
k2.metric("Historical Net Revenue", f"${filtered_rfm['Monetary'].sum():,.0f}")
k3.metric("Projected 6M CLV", f"${filtered_rfm['Prob_CLV_6M'].sum():,.0f}")
k4.metric("Avg P(Alive)", f"{filtered_rfm['P_Alive'].mean():.1f}%")

total_leak_loss = filtered_leak["CancelledLoss"].sum()
gross_rev = max(filtered_leak["GrossRevenue"].sum(), 1.0)
leak_pct = (total_leak_loss / gross_rev) * 100
k5.metric("Cancelled Order Loss", f"${total_leak_loss:,.0f}", delta=f"-{leak_pct:.1f}% of gross", delta_color="inverse")

st.divider()

tab1, tab2, tab3, tab4 = st.tabs([
    "Probabilistic CLV",
    "Monte Carlo Simulation",
    "Revenue Leakage",
    "Cohort Retention & Data"
])

with tab1:
    c1, c2 = st.columns(2)
    with c1:
        seg_clv = filtered_rfm.groupby("Segment", as_index=False).agg(
            Customers=("CustomerID", "count"),
            Historical_Rev=("Monetary", "sum"),
            Projected_6M_CLV=("Prob_CLV_6M", "sum")
        )
        fig_clv = px.bar(
            seg_clv, x="Segment", y=["Historical_Rev", "Projected_6M_CLV"],
            barmode="group", title="Historical Revenue vs 6-Month Projected CLV ($)",
            template="plotly_dark"
        )
        st.plotly_chart(fig_clv, width="stretch")

    with c2:
        fig_alive = px.scatter(
            filtered_rfm, x="Recency", y="P_Alive", color="Segment",
            size="Prob_CLV_6M", hover_data=["CustomerID", "Exp_Purchases_6M", "Prob_CLV_6M"],
            title="P(Alive) Probability vs Days Since Last Order",
            template="plotly_dark"
        )
        st.plotly_chart(fig_alive, width="stretch")

with tab2:
    st.subheader("12-Month Revenue Stress Test (5,000 Runs)")
    col1, col2 = st.columns(2)
    ret_shock = col1.slider("Retention Shock (%)", min_value=-15.0, max_value=15.0, value=0.0, step=1.0)
    aov_vol = col2.slider("Order Value Volatility (%)", min_value=5.0, max_value=30.0, value=12.0, step=1.0)

    # Pull baseline retention directly from cohort matrix and scale by active segment P(Alive)
    hist_m1_ret = cohort.iloc[:, 1].dropna().mean() / 100.0 if cohort.shape[1] > 1 else 0.30
    seg_ratio = filtered_rfm["P_Alive"].mean() / max(rfm["P_Alive"].mean(), 1.0)
    baseline_ret = np.clip(hist_m1_ret * seg_ratio, 0.05, 0.95)
    sim_retention = np.clip(baseline_ret + (ret_shock / 100.0), 0.05, 0.95)

    # Active-buyer monthly order rate (decoupled from P_Alive to avoid double-counting churn)
    avg_p_alive = max(filtered_rfm["P_Alive"].mean() / 100.0, 0.05)
    active_monthly_rate = (filtered_rfm["Exp_Purchases_6M"].mean() / avg_p_alive) / 6.0
    base_customers = filtered_rfm["CustomerID"].nunique()
    base_aov = filtered_rfm["Exp_AOV"].mean()

    np.random.seed(42)
    n_sims = 5000
    sim_revenues = np.zeros(n_sims)

    for m in range(1, 13):
        survival_curve = sim_retention ** (m / 3.0)
        expected_orders = base_customers * active_monthly_rate * survival_curve
        monthly_orders = np.maximum(np.random.normal(loc=expected_orders, scale=max(expected_orders * 0.08, 1.0), size=n_sims), 0)
        sim_aov = np.maximum(np.random.normal(loc=base_aov, scale=base_aov * (aov_vol / 100.0), size=n_sims), 1.0)
        sim_revenues += monthly_orders * sim_aov

    p5, p50, p95 = np.percentile(sim_revenues, [5, 50, 95])

    st.caption(f"Data-driven baseline Month-1 retention: {baseline_ret*100:.1f}% | Simulated retention: {sim_retention*100:.1f}%")
    m1, m2, m3 = st.columns(3)
    m1.metric("Downside (5% VaR)", f"${p5:,.0f}")
    m2.metric("Expected Median", f"${p50:,.0f}")
    m3.metric("Upside (95th Percentile)", f"${p95:,.0f}")

    fig_mc = px.histogram(
        x=sim_revenues, nbins=60,
        title=f"12-Month Revenue Distribution (Retention Shock: {ret_shock:+.0f}%)",
        labels={"x": "Projected 12-Month Revenue ($)", "y": "Simulations"},
        template="plotly_dark"
    )
    fig_mc.add_vline(x=p5, line_dash="dash", line_color="red", annotation_text="5% VaR")
    fig_mc.add_vline(x=p50, line_dash="solid", line_color="green", annotation_text="Median")
    fig_mc.add_vline(x=p95, line_dash="dash", line_color="cyan", annotation_text="95% Upside")
    st.plotly_chart(fig_mc, width="stretch")

with tab3:
    st.subheader("Cancelled Orders & Gross-to-Net Leakage")
    l1, l2 = st.columns(2)
    with l1:
        fig_leak_c = px.bar(
            filtered_leak.head(10), x="Country", y=["NetRevenue", "CancelledLoss"],
            barmode="stack", title="Selected Markets: Net Revenue vs Cancelled Loss ($)",
            template="plotly_dark"
        )
        st.plotly_chart(fig_leak_c, width="stretch")

    with l2:
        fig_sku = px.bar(
            leak_skus.head(10), x="RevenueLost", y="Description", orientation="h",
            title="Top 10 Cancelled Products (Global Dataset)",
            template="plotly_dark"
        )
        fig_sku.update_layout(yaxis=dict(autorange="reversed"))
        st.plotly_chart(fig_sku, width="stretch")

    st.dataframe(filtered_leak, width="stretch")

with tab4:
    st.subheader("Monthly Cohort Retention (%)")
    cohort_display = cohort.iloc[-12:, :12]
    fig_heat = px.imshow(
        cohort_display, text_auto=".0f", aspect="auto",
        color_continuous_scale="Blues",
        labels=dict(x="Months Since First Purchase", y="Cohort Month", color="Retention %")
    )
    st.plotly_chart(fig_heat, width="stretch")

    st.subheader("Customer Valuation Table")
    display_cols = ["CustomerID", "Country", "Segment", "P_Alive", "Exp_Purchases_6M", "Exp_AOV", "Prob_CLV_6M", "Monetary"]
    st.dataframe(
        filtered_rfm[display_cols].sort_values(by="Prob_CLV_6M", ascending=False),
        width="stretch"
    )
    csv_data = filtered_rfm.to_csv(index=False).encode("utf-8")
    st.download_button("Export Filtered Data (CSV)", data=csv_data, file_name="customer_valuation_export.csv", mime="text/csv")