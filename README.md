# Corridas

Pipeline de dados em arquitetura medalhão (bronze → silver → gold) no Databricks, construído com **Lakeflow Declarative Pipelines** (SQL) e **Databricks Asset Bundles**. Usa as corridas de táxi de NYC do dataset de exemplo `samples.nyctaxi.trips` como fonte.

## Arquitetura

```
samples.nyctaxi.trips
        │
        ▼
  bronze.trips          cópia bruta (streaming) + _ingested_at
        │
        ▼
  silver.trips          corridas validadas (linhas inválidas descartadas)
        │
        ├──▶ gold.daily_trips             corridas e receita de tarifa por dia
        └──▶ gold.trips_by_pickup_zip     corridas e receita de tarifa por CEP de origem
```

| Camada | Tabela | Tipo | Descrição |
|---|---|---|---|
| bronze | `trips` | Streaming table | Cópia bruta da fonte, com timestamp de ingestão |
| silver | `trips` | Streaming table | Colunas selecionadas com regras de qualidade (`EXPECT ... ON VIOLATION DROP ROW`) |
| gold | `daily_trips` | Materialized view | Total de corridas e soma de `fare_amount` por `pickup_date` |
| gold | `trips_by_pickup_zip` | Materialized view | Total de corridas e soma de `fare_amount` por `pickup_zip` |

### Regras de qualidade na silver

Uma linha é descartada se:

- `tpep_pickup_datetime` for nulo, ou `tpep_dropoff_datetime` for anterior à partida;
- `fare_amount` ou `trip_distance` for negativo;
- `pickup_zip` for nulo.

Decisões e suposições de negócio estão documentadas em [`SUPOSICOES.md`](SUPOSICOES.md). Em resumo: "receita" é a soma de `fare_amount`, sem gorjetas nem taxas.

## Estrutura do repositório

```
.
├── databricks.yml                 # bundle e alvos (dev / prod)
├── resources/
│   ├── schemas.yml                # schemas bronze, silver e gold
│   ├── pipeline.yml               # pipeline Lakeflow (serverless)
│   └── job.yml                    # job que executa o pipeline
├── src/pipelines/corridas/
│   └── transformations/
│       ├── bronze/trips.sql
│       ├── silver/trips.sql
│       └── gold/
│           ├── daily_trips.sql
│           └── trips_by_pickup_zip.sql
├── tests/test_transformations.py  # testes estáticos (sem Spark nem workspace)
├── .github/workflows/databricks.yml
├── SUPOSICOES.md
├── pyproject.toml
└── uv.lock
```

## Pré-requisitos

- [uv](https://docs.astral.sh/uv/) para gerenciar o Python (versão 3.10 a 3.12).
- [Databricks CLI](https://docs.databricks.com/dev-tools/cli/index.html) instalada e autenticada no workspace.
- Os catálogos `corridas_dev` e `corridas` precisam existir no Unity Catalog antes do deploy:

  ```sql
  CREATE CATALOG IF NOT EXISTS corridas_dev;
  CREATE CATALOG IF NOT EXISTS corridas;
  ```

## Como rodar

### 1. Preparar o ambiente Python

```bash
uv sync --dev
```

### 2. Rodar as verificações locais

```bash
uv run ruff check .
uv run pytest -v
```

Os testes são estáticos: verificam que cada SQL está na pasta da sua camada, que os placeholders estão declarados no pipeline e que não há nome de catálogo fixo no código.

### 3. Validar e publicar o bundle em dev

```bash
databricks bundle validate -t dev
databricks bundle deploy -t dev
databricks bundle run -t dev medallion_job
```

O alvo `dev` usa o catálogo `corridas_dev` e o modo `development`, que prefixa os recursos com o nome do usuário.

### 4. Conferir o resultado

Após a execução em dev, compare as contagens entre as camadas:

```sql
SELECT (SELECT COUNT(*) FROM samples.nyctaxi.trips)                AS fonte,
       (SELECT COUNT(*) FROM corridas_dev.bronze.trips)            AS bronze,
       (SELECT COUNT(*) FROM corridas_dev.silver.trips)            AS silver,
       (SELECT SUM(trips) FROM corridas_dev.gold.daily_trips)      AS gold_dia,
       (SELECT SUM(trips) FROM corridas_dev.gold.trips_by_pickup_zip) AS gold_cep;
```

Resultado esperado: `fonte = bronze`; `silver = gold_dia = gold_cep`; a diferença entre bronze e silver são as linhas descartadas pelas regras de qualidade.

## Ambientes

| Alvo | Catálogo | Modo | Observação |
|---|---|---|---|
| `dev` (padrão) | `corridas_dev` | development | Deploy manual pela CLI |
| `prod` | `corridas` | production | Executa como service principal; deploy automatizado pelo CI após aprovação |

## CI/CD

O workflow `.github/workflows/databricks.yml` roda em cada pull request e push para `main`:

1. **test**: `ruff check` e `pytest`.
2. **validate**: `databricks bundle validate -t prod`.
3. **deploy**: `databricks bundle deploy -t prod`, somente em push para `main`, no ambiente `prod`, que exige aprovação.

As credenciais são lidas dos secrets `DATABRICKS_CLIENT_ID` e `DATABRICKS_CLIENT_SECRET`.

## Adicionando uma nova transformação

1. Crie o arquivo `.sql` na pasta da camada correta em `src/pipelines/corridas/transformations/`.
2. Use nomes qualificados pela camada, por exemplo `gold.minha_tabela`. O teste `test_pasta_define_a_camada` falha se a pasta e o schema não baterem.
3. Não escreva o nome do catálogo no SQL. Use o schema e deixe o bundle definir o catálogo por alvo.
4. Rode `uv run pytest` e `uv run ruff check .` antes de abrir o pull request.
