CREATE OR REFRESH MATERIALIZED VIEW gold.daily_trips
COMMENT 'Receita de tarifa e corridas por dia'
AS
SELECT pickup_date, COUNT(*) AS trips, SUM(fare_amount) AS fare_revenue
FROM silver.trips
GROUP BY pickup_date;
