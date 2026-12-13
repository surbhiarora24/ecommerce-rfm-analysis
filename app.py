import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Customer Intelligence & RFM Suite", layout="wide")

@st.cache_data
def load_data():
    rfm = pd.read_csv("data/rfm_segmented.csv")
    monthly = pd.read_csv("data/monthly_trends.csv")
    cohort = pd.read_csv("data/cohort_retention.csv", index_col=0)
    return rfm, monthly, cohort

rfm, monthly, cohort = load_data()

# Calculate Avg Order Value & Simple Historical CLV
rfm["AvgOrderValue"] = (rfm["Monetary"] / rfm["Frequency"]).round(2)
rfm["Est_CLV"] = (rfm["AvgOrderValue"] * rfm["Frequency"] * 1.2).round(2)

# Sidebar Filters
st.sidebar.header("Global Filters")
countries = sorted(rfm["Country"].unique())
default_country = ["United Kingdom"] if "United Kingdom" in countries else [countries[0]]
selected_countries = st.sidebar.multiselect("Select Country", options=countries, default=default_country)

segments = sorted(rfm["Segment"].unique())
selected_segments = st.sidebar.multiselect("Select Segment", options=segments, default=segments)

filtered_rfm = rfm[
    (rfm["Country"].isin(selected_countries)) &
    (rfm["Segment"].isin(selected_segments))
]
filtered_monthly = monthly[monthly["Country"].isin(selected_countries)].groupby("InvoiceMonth", as_index=False).sum(numeric_only=True)

# Header & Business Summary Banner
st.title("E-Commerce Customer Intelligence & Retention Suite")
st.caption("RFM Behavioral Segmentation, Cohort Retention Matrix & Customer Lifetime Value (CLV) Analytics")

if not filtered_rfm.empty:
    top_seg = filtered_rfm.groupby("Segment")["Monetary"].sum().idxmax()
    at_risk_rev = filtered_rfm[filtered_rfm["Segment"] == "At Risk"]["Monetary"].sum()
    st.info(f"**Executive Takeaway:** **{top_seg}** drives the highest revenue in the selected region, while **${at_risk_rev:,.0f}** in historical revenue sits with **At-Risk** customers who need immediate win-back campaigns.")

# Top KPI Row
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Active Customers", f"{filtered_rfm['CustomerID'].nunique():,}")
k2.metric("Total Revenue", f"${filtered_rfm['Monetary'].sum():,.0f}")
k3.metric("Avg Order Value", f"${filtered_rfm['AvgOrderValue'].mean():,.1f}")
k4.metric("Avg Est. CLV", f"${filtered_rfm['Est_CLV'].mean():,.0f}")
at_risk_cnt = len(filtered_rfm[filtered_rfm["Segment"] == "At Risk"])
k5.metric("At-Risk Buyers", f"{at_risk_cnt:,}")

st.divider()

# Multi-Tab Layout
tab1, tab2, tab3 = st.tabs(["📊 Segment Overview", "📈 Revenue Trends & Cohort Retention", "🎯 Action Engine & Export"])

with tab1:
    c1, c2 = st.columns(2)
    with c1:
        seg_summary = filtered_rfm.groupby("Segment", as_index=False).agg(
            Customers=("CustomerID", "count"),
            Revenue=("Monetary", "sum"),
            Avg_CLV=("Est_CLV", "mean")
        )
        fig_bar = px.bar(
            seg_summary, x="Segment", y="Customers", color="Segment",
            text_auto=True, title="Customer Headcount by RFM Segment",
            template="plotly_dark"
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    with c2:
        fig_donut = px.pie(
            seg_summary, names="Segment", values="Revenue", hole=0.5,
            title="Revenue Concentration by Segment",
            template="plotly_dark"
        )
        st.plotly_chart(fig_donut, use_container_width=True)

    fig_scatter = px.scatter(
        filtered_rfm, x="Recency", y="Monetary", color="Segment",
        size="Frequency", hover_data=["CustomerID", "AvgOrderValue", "Est_CLV"],
        title="Recency vs. Monetary Value (Bubble Size = Purchase Frequency)",
        template="plotly_dark"
    )
    st.plotly_chart(fig_scatter, use_container_width=True)

with tab2:
    st.subheader("Monthly Revenue & Order Volume Trend")
    fig_line = px.area(
        filtered_monthly, x="InvoiceMonth", y="Revenue",
        markers=True, title="Monthly Sales Trajectory ($)",
        template="plotly_dark"
    )
    st.plotly_chart(fig_line, use_container_width=True)

    st.subheader("Monthly Cohort Retention Heatmap (%)")
    st.caption("Percentage of first-time buyers returning in subsequent months (Global Dataset)")
    cohort_display = cohort.iloc[-12:, :12]  # Last 12 cohorts for clean visual readability
    fig_heat = px.imshow(
        cohort_display,
        text_auto=".0f",
        aspect="auto",
        color_continuous_scale="Blues",
        labels=dict(x="Months Since First Purchase", y="Acquisition Cohort", color="Retention %")
    )
    st.plotly_chart(fig_heat, use_container_width=True)

with tab3:
    st.subheader("Recommended Retention Playbook")
    col_a, col_b, col_c = st.columns(3)
    col_a.success("**Champions & Loyal**\n\nOffer early access to new collections and VIP loyalty tiers rather than heavy discounts to protect profit margins.")
    col_b.warning("**At-Risk High Value**\n\nTrigger automated 15% win-back email/SMS coupons within 45 days of inactivity before churn becomes permanent.")
    col_c.error("**Potential & Lost**\n\nBundle top-selling items with free shipping thresholds to increase order frequency on second purchase.")

    st.subheader("Target Customer Export List")
    st.dataframe(
        filtered_rfm[["CustomerID", "Country", "Segment", "Recency", "Frequency", "Monetary", "AvgOrderValue", "Est_CLV"]]
        .sort_values(by="Monetary", ascending=False),
        use_container_width=True
    )
    csv_export = filtered_rfm.to_csv(index=False).encode("utf-8")
    st.download_button("Download Segmented Lead List (CSV)", data=csv_export, file_name="rfm_target_list.csv", mime="text/csv")