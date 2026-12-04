CREATE OR REFRESH MATERIALIZED VIEW gold.trips_by_pickup_zip
COMMENT 'Receita de tarifa e corridas por CEP de origem'
AS
SELECT pickup_zip, COUNT(*) AS trips, SUM(fare_amount) AS fare_revenue
FROM silver.trips
GROUP BY pickup_zip;
