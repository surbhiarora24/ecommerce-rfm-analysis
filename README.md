# Quantitative Customer Valuation, Risk & Revenue Leakage Suite

An end-to-end quantitative analytics and financial risk modeling application built on **~1M+ e-commerce retail transactions** using **Python, SQL, and Streamlit**. Unlike standard historical reporting dashboards, this suite models forward-looking customer cash flows, revenue concentration risk, downside revenue Value-at-Risk (VaR), and operational refund leakage.

🔗 **Live Interactive App:** [https://ecommerce-rfm-analysis-x3inue3v24zehelgojhtfp.streamlit.app]  
💻 **GitHub Repository:** [https://github.com/surbhiarora24/ecommerce-rfm-analysis](https://github.com/surbhiarora24/ecommerce-rfm-analysis)

---

## Core Architecture & Modules

### 1. SQL Cohort & RFM Segmentation Engine (`sql/rfm_queries.sql`)
- Cleaned raw transaction logs and engineered monetary, frequency, and recency features across ~1M+ records.
- Implemented **CTEs (`WITH`)** and **`NTILE(5)` window functions** to classify buyers into 5 behavioral tiers (*Champions, Loyal, Potential, At Risk, Lost*).
- Built a **Month-over-Month Cohort Retention Matrix** (`notebooks/01_data_cleaning.ipynb`) to track repeat purchase decay across acquisition cohorts.

### 2. Probabilistic CLV & Concentration Risk (BG/NBD + Gamma-Gamma)
- Replaced backward-looking historical spend with probabilistic forward modeling (**BG/NBD** for transaction frequency via Maximum Likelihood Estimation in `SciPy` and **Gamma-Gamma** shrinkage for expected monetary value).
- Computes individual customer **`P(Alive)`** (probability of still being active) and **6-Month Projected CLV**.
- Quantifies **Revenue Concentration Risk** (% of projected 6-month cash flow dependent on the top 15% customer group).

### 3. 5,000-Run Monte Carlo Revenue Stress-Testing
- Simulated **5,000 stochastic 12-month revenue trajectories** incorporating user-adjustable stress shocks in cohort retention rates (`-15%` to `+15%`) and Average Order Value (AOV) volatility.
- Outputs a forward-looking risk distribution featuring **Worst-Case Downside (5% VaR)**, **Expected Median (50th Percentile)**, and **Best-Case Upside (95th Percentile)** bounds.

### 4. Operational Revenue Leakage Audit (`'C'` Invoices)
- Isolated cancelled transactions (`'C'` invoices) rather than dropping them during data cleaning.
- Quantified **Gross-to-Net Revenue Leakage** across geographies and product SKUs to pinpoint margin erosion and return anomalies.

### 5. Interactive 4-Tab Streamlit & Plotly Decision App (`app.py`)
- Deployed an interactive web application with market/segment filters, KPI scorecards, Plotly visualizations, and **one-click CSV export** for retention and risk teams to extract high-CLV / high-churn-risk cohorts.

---

## Project Structure
```text
ecommerce-rfm-analysis/
├── data/
│   ├── rfm_segmented.csv            # Customer-level RFM segments & 6M Probabilistic CLV
│   ├── monthly_trends.csv           # Country-wise monthly revenue & order volume
│   ├── cohort_retention.csv         # Month-over-month retention matrix
│   ├── revenue_leakage_country.csv  # Gross vs. cancelled leakage by country
│   └── top_cancelled_skus.csv       # Top 15 high-leakage product SKUs
├── notebooks/
│   └── 01_data_cleaning.ipynb       # Data cleaning, BG/NBD MLE modeling & cohort generation
├── sql/
│   └── rfm_queries.sql              # SQL CTE & NTILE(5) window function queries
├── app.py                           # 4-tab Streamlit & Plotly decision dashboard
├── requirements.txt                 # Python dependencies
└── README.md