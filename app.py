import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Customer RFM Analysis", layout="wide")
st.title("E-Commerce Customer Segmentation & Retention Dashboard")

@st.cache_data
def load_data():
    return pd.read_csv("data/rfm_segmented.csv")

rfm = load_data()

# sidebar filters
st.sidebar.header("Filter Options")
countries = sorted(rfm["Country"].unique())
default_country = ["United Kingdom"] if "United Kingdom" in countries else [countries[0]]
selected_countries = st.sidebar.multiselect("Country", options=countries, default=default_country)

segments = sorted(rfm["Segment"].unique())
selected_segments = st.sidebar.multiselect("Customer Segment", options=segments, default=segments)

filtered_df = rfm[
    (rfm["Country"].isin(selected_countries)) & 
    (rfm["Segment"].isin(selected_segments))
]

# top KPI cards
c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Customers", f"{filtered_df['CustomerID'].nunique():,}")
c2.metric("Total Revenue", f"${filtered_df['Monetary'].sum():,.0f}")
c3.metric("Avg Order Frequency", f"{filtered_df['Frequency'].mean():.1f}")
at_risk = len(filtered_df[filtered_df['Segment'] == 'At Risk'])
c4.metric("At-Risk Customers", f"{at_risk:,}")

st.divider()

# charts row
col1, col2 = st.columns(2)

with col1:
    seg_counts = filtered_df['Segment'].value_counts().reset_index()
    seg_counts.columns = ['Segment', 'Customers']
    fig_bar = px.bar(
        seg_counts, x='Segment', y='Customers', color='Segment',
        title="Customer Count by Segment", text_auto=True
    )
    st.plotly_chart(fig_bar, use_container_width=True)

with col2:
    seg_rev = filtered_df.groupby('Segment')['Monetary'].sum().reset_index()
    fig_pie = px.pie(
        seg_rev, names='Segment', values='Monetary', hole=0.45,
        title="Revenue Contribution by Segment"
    )
    st.plotly_chart(fig_pie, use_container_width=True)

# scatter plot
fig_scatter = px.scatter(
    filtered_df, x='Recency', y='Monetary', color='Segment',
    size='Frequency', hover_data=['CustomerID', 'Country'],
    title="Recency vs. Monetary Value (Bubble Size = Order Frequency)"
)
st.plotly_chart(fig_scatter, use_container_width=True)

# data table + export
with st.expander("View & Export Filtered Customer Data"):
    st.dataframe(filtered_df.sort_values(by="Monetary", ascending=False), use_container_width=True)
    csv_data = filtered_df.to_csv(index=False).encode('utf-8')
    st.download_button("Download CSV Report", data=csv_data, file_name="filtered_rfm_customers.csv", mime="text/csv")