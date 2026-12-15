-- Customer RFM metrics and segmentation
WITH customer_metrics AS (
    SELECT 
        CustomerID,
        Country,
        DATEDIFF('2011-12-10', MAX(InvoiceDate)) AS Recency,
        COUNT(DISTINCT Invoice) AS Frequency,
        ROUND(SUM(TotalAmount), 2) AS Monetary
    FROM cleaned_retail
    GROUP BY CustomerID, Country
),
rfm_scores AS (
    SELECT *,
        NTILE(5) OVER (ORDER BY Recency DESC) AS R_Score,
        NTILE(5) OVER (ORDER BY Frequency ASC) AS F_Score,
        NTILE(5) OVER (ORDER BY Monetary ASC) AS M_Score
    FROM customer_metrics
)
SELECT *,
    (R_Score + F_Score + M_Score) AS RFM_Total,
    CASE 
        WHEN R_Score >= 4 AND F_Score >= 4 AND M_Score >= 4 THEN 'Champions'
        WHEN R_Score >= 3 AND F_Score >= 3 THEN 'Loyal'
        WHEN R_Score <= 2 AND F_Score >= 3 THEN 'At Risk'
        WHEN R_Score <= 2 AND F_Score <= 2 THEN 'Lost'
        ELSE 'Potential'
    END AS Segment
FROM rfm_scores
ORDER BY Monetary DESC;

-- Segment-wise revenue contribution
SELECT 
    Segment,
    COUNT(CustomerID) AS Total_Customers,
    ROUND(SUM(Monetary), 2) AS Total_Revenue,
    ROUND(AVG(Recency), 1) AS Avg_Recency_Days
FROM rfm_segmented
GROUP BY Segment
ORDER BY Total_Revenue DESC;

-- Revenue Leakage & Cancellation Rate by Country
WITH order_summary AS (
    SELECT
        Country,
        InvoiceNo,
        SUM(ABS(Quantity * UnitPrice)) AS gross_value,
        MAX(CASE WHEN InvoiceNo LIKE 'C%' THEN 1 ELSE 0 END) AS is_cancelled
    FROM retail_transactions
    GROUP BY Country, InvoiceNo
)
SELECT
    Country,
    COUNT(InvoiceNo) AS total_orders,
    SUM(is_cancelled) AS cancelled_orders,
    ROUND(SUM(gross_value), 2) AS gross_revenue,
    ROUND(SUM(CASE WHEN is_cancelled = 1 THEN gross_value ELSE 0 END), 2) AS cancelled_loss,
    ROUND(100.0 * SUM(CASE WHEN is_cancelled = 1 THEN gross_value ELSE 0 END) / NULLIF(SUM(gross_value), 0), 2) AS leakage_rate_pct
FROM order_summary
GROUP BY Country
ORDER BY cancelled_loss DESC;