CREATE OR REFRESH STREAMING TABLE bronze.trips
COMMENT 'Corridas brutas de samples.nyctaxi.trips'
AS
SELECT *, current_timestamp() AS _ingested_at
FROM STREAM(samples.nyctaxi.trips);
