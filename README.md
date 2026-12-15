# CMS Medicare Beneficiary Lakehouse

An end-to-end **Databricks** pipeline implementing the **medallion architecture** (Bronze → Silver → Gold) on **11 years (2015–2025) of CMS synthetic Medicare beneficiary data** (200+ columns per yearly file), with Unity Catalog naming and metadata, gated data-quality checks, a parameterized job definition, and a published AI/BI dashboard.

```mermaid
flowchart LR
    S[("Yearly CSVs<br/>beneficiary_YYYY.csv<br/>pipe-delimited")] --> B
    subgraph UC["Unity Catalog · catalog: cms_beneficiary"]
      direction LR
      B["<b>bronze</b><br/>cms_beneficiary_raw<br/>all strings + lineage<br/>partition: _ref_year"]
      B --> Si
      Si["<b>silver</b><br/>cms_beneficiary_core<br/>cms_beneficiary_monthly<br/>cms_beneficiary_dq"]
      Si --> G["<b>gold</b><br/>8 KPI tables"]
    end
    G --> D["AI/BI dashboard<br/>3 pages"]
```

## Pipeline

| Notebook | Produces | What it does |
|---|---|---|
| [`01_bronze_ingest`](01_bronze_ingest.ipynb) | `bronze.cms_beneficiary_raw` | Reads each year's CSV as strings, adds `_ingested_at` / `_source_file` / `_ref_year`, writes with `replaceWhere` (re-running a year replaces only that partition), fails on empty years, null `BENE_ID`s or corrupt records |
| [`02_silver_transform`](02_silver_transform.ipynb) | `silver.cms_beneficiary_core`, `…_monthly`, `…_dq` | Deterministic de-duplication (latest ingest wins), type casting, date parsing, `age_band` / `is_deceased`; reshapes **156 monthly columns** (13 metrics × 12 months) into a long table in a single scan; **DQ gate** stops the run before Silver is written if keys are null or duplicated |
| [`03_gold_kpis`](03_gold_kpis.ipynb) | 8 `gold.*` tables | KPI marts (below); every share is computed over *all* beneficiaries; a reconciliation step fails the run if marts disagree with `gold_enrollment_by_year` |

**Gold tables:** `gold_enrollment_by_year`, `gold_enrollment_by_state_year`, `gold_demographics_by_year`, `gold_dual_eligible_share`, `gold_ma_vs_ffs_penetration`, `gold_plan_contracts`, `gold_deceased_cohort`, `gold_state_year_kpis`.

**Dashboard:** [`Medicare Beneficiary Data Analysis.lvdash.json`](Medicare%20Beneficiary%20Data%20Analysis.lvdash.json) — Executive Summary, Plan & Coverage, and State-Level Insights pages, reading from the Gold tables.

## Engineering notes

* **Idempotent loads** – Bronze and Silver write with `replaceWhere` on `_ref_year`; Gold is a cheap full rebuild. Any layer can be re-run safely.
* **Single-scan reshape** – the wide-to-long step explodes an array of 12 per-month structs rather than 13 melts joined by 12 full outer joins.
* **Data quality is enforced, not just logged** – `silver.cms_beneficiary_dq` records row counts, null/duplicate keys, duplicates dropped and unparseable dates per run, with a `passed` flag that gates the write. Monthly duplicates are checked on `(BENE_ID, _ref_year, month_num)`.
* **Governance** – table comments and tags (`layer`, `domain`) on every table; optional `GRANT`s to a reader group via the `reader_group` parameter.
* **Parameterized** – catalog, source path and year range are notebook widgets / job parameters; nothing is hard-coded to one workspace.
* **Shared logic is testable** – constants and pure helpers live in [`cms_pipeline/helpers.py`](cms_pipeline/helpers.py) with unit tests; CI also compiles every notebook cell and checks that every Gold table the dashboard reads is written by the Gold notebook.

## Run it

**Interactively:** clone into a Databricks Git folder, then run `01` → `02` → `03`. Set the `source_path` widget in `01` to the folder holding `beneficiary_<year>.csv`.

**As a job (Databricks Asset Bundle):**

```bash
databricks bundle validate
databricks bundle deploy -t dev
databricks bundle run cms_medallion -t dev \
  --params source_path=s3://<your-bucket>/<folder>   # optional overrides
```

**Tests (no Spark needed):**

```bash
pip install -r requirements-dev.txt && python -m pytest -q
```

## Migrating from the earlier version

Bronze used to write 11 per-year tables plus a hand-maintained `cms_beneficiary_all` UNION view. These are replaced by the single `bronze.cms_beneficiary_raw` table; drop the old objects after re-running the pipeline. The Gold table names and columns are unchanged, so the dashboard keeps working. Two metric definitions changed on purpose:

* Dual-eligible, Medicare Advantage, HMO and Part D shares now divide by **all** beneficiaries in `silver.cms_beneficiary_core`. Previously the denominator only counted beneficiaries present in the monthly table, which overstated the shares.
* The Silver dual-share check now treats code `00` as not-dual, matching Gold.
* Medicare Advantage and Part D flags now require a real contract ID (`H1234`, `S4802`, …). The source files fill months without a contract with placeholders such as `N` or `0` rather than NULL, so the old `IS NOT NULL` test counted nearly every beneficiary. The HMO flag now uses the HMO membership codes (`1`, `2`, `A`, `B`, `C`); the old `= 'Y'` test never matched. Both code lists live in [`cms_pipeline/helpers.py`](cms_pipeline/helpers.py).

## Roadmap

* Incremental ingestion with Auto Loader and `MERGE` into Silver for late-arriving corrections
* Lakeflow Declarative Pipelines version with `EXPECT` constraints
* Liquid clustering on `BENE_ID` / `_ref_year` for point lookups
