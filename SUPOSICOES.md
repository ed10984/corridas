# Suposições a confirmar no workspace
| Suposição | Como confirmar |
|---|---|
| Colunas: tpep_pickup_datetime, tpep_dropoff_datetime, trip_distance, fare_amount, pickup_zip, dropoff_zip | `DESCRIBE TABLE samples.nyctaxi.trips;` |
| A fonte aceita leitura com STREAM | Primeira execução do pipeline em dev |
| "Receita" = soma de fare_amount (sem gorjetas e taxas) | Confirmar a regra de negócio |
| Os catálogos corridas_dev e corridas existem | `CREATE CATALOG IF NOT EXISTS corridas_dev;` |

## Conferência após rodar em dev
```sql
SELECT (SELECT COUNT(*) FROM samples.nyctaxi.trips) AS fonte,
       (SELECT COUNT(*) FROM corridas_dev.bronze.trips) AS bronze,
       (SELECT COUNT(*) FROM corridas_dev.silver.trips) AS silver,
       (SELECT SUM(trips) FROM corridas_dev.gold.daily_trips) AS gold_dia,
       (SELECT SUM(trips) FROM corridas_dev.gold.trips_by_pickup_zip) AS gold_cep;
```
Esperado: fonte = bronze; silver = gold_dia = gold_cep; a diferença bronze - silver são os descartes.


## Decisão: tarifas negativas (04/12/2026)

- **Regra:** a silver descarta linhas com `fare_amount` ou `trip_distance` negativos (`valores_validos`).
- **Resultado em dev:** 5 linhas descartadas de 21.932, todas por tarifa negativa, somando -23,50.
- **Decisão:** manter o descarte neste exemplo. Receita é a soma das tarifas válidas (`fare_amount >= 0`).
- **Hipótese não confirmada:** os negativos podem ser estornos ou ajustes. O dataset não tem campo que confirme.
- **Em projeto real:** confirmar com a área de negócio e avaliar uma tabela separada de estornos.