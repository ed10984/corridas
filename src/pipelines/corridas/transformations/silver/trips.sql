CREATE OR REFRESH STREAMING TABLE silver.trips (
  CONSTRAINT horario_valido EXPECT (tpep_pickup_datetime IS NOT NULL AND tpep_dropoff_datetime >= tpep_pickup_datetime) ON VIOLATION DROP ROW,
  CONSTRAINT valores_validos EXPECT (fare_amount >= 0 AND trip_distance >= 0) ON VIOLATION DROP ROW,
  CONSTRAINT cep_origem EXPECT (pickup_zip IS NOT NULL) ON VIOLATION DROP ROW
)
COMMENT 'Corridas validadas'
AS
SELECT
  tpep_pickup_datetime,
  tpep_dropoff_datetime,
  CAST(tpep_pickup_datetime AS DATE) AS pickup_date,
  trip_distance,
  fare_amount,
  pickup_zip,
  dropoff_zip
FROM STREAM(bronze.trips);
