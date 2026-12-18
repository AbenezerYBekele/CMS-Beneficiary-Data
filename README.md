# CMS Medicare Beneficiary Analytics Platform

> An end-to-end **Databricks lakehouse** implementing the medallion architecture
> (Bronze → Silver → Gold) on **11 years (2015–2025) of CMS synthetic Medicare
> beneficiary data** — 50M+ records, 200+ columns — with Unity Catalog governance,
> data-quality observability, and a published AI/BI Dashboard.

---

## 📌 Table of Contents

- [Overview](#-overview)
- [Pipeline Layers](#-pipeline-layers)
  - [Bronze Layer](#1-bronze-layer--raw-ingestion) · [📓 Notebook](https://github.com/AbenezerYBekele/CMS-Beneficiary-Data/blob/main/Bronze%20Layer%20Cms.ipynb)
  - [Silver Layer](#2-silver-layer--cleansed--reshaped) · [📓 Notebook](https://github.com/AbenezerYBekele/CMS-Beneficiary-Data/blob/main/Silver%20Layer%20CMS.ipynb)
  - [Gold Layer](#3-gold-layer--business-kpis) · [📓 Notebook](https://github.com/AbenezerYBekele/CMS-Beneficiary-Data/blob/main/Gold%20Layer%20CMS.ipynb)
- [Dashboard](#-dashboard)
- [Repository Structure](#-repository-structure)
- [How to Run](#-how-to-run)
- [Tech Stack](#-tech-stack)

---

## 🎯 Overview

CMS (Centers for Medicare & Medicaid Services) publishes beneficiary data as
pipe-delimited CSVs where **200+ columns** include 12 monthly variants for each
of 13 metric groups (e.g., `HMO_IND_01` … `HMO_IND_12`). The raw shape is
impossible for BI tools to consume directly.

This project builds a **production-style lakehouse pipeline** that:

1. **Ingests** raw CSVs into a governed Bronze layer
2. **Reshapes** 156 monthly columns into a normalized long-format fact table
3. **Delivers** 8 business-ready KPI marts for analytics
4. **Monitors** data quality on every run
5. **Presents** insights through a 3-page AI/BI Dashboard

**Scale:** 11 years · 50M+ rows · 200+ raw columns · 23 Delta tables/views · 8 Gold KPI tables

---

## 🔄 Pipeline Layers

All layers live in a single Unity Catalog catalog, `cms_beneficiary`, with one schema per layer:

```
Raw CSVs (S3)  ──►  cms_beneficiary.bronze  ──►  cms_beneficiary.silver  ──►  cms_beneficiary.gold  ──►  AI/BI Dashboard
```

### 1. Bronze Layer — Raw Ingestion

📓 [`Bronze Layer Cms.ipynb`](Bronze%20Layer%20Cms.ipynb)

- Reads one pipe-delimited CSV per year (`beneficiary_<year>.csv`, 2015–2025) from S3
- Preserves raw values as **strings** (`inferSchema=false`, `ISO-8859-1` encoding, `PERMISSIVE` mode with `_corrupt_record` capture)
- Adds lineage columns: `_ingested_at`, `_source_file`, `_ref_year`
- Writes one Delta table per year, partitioned by `_ref_year`
- Exposes a unified view, `cms_beneficiary_all`, via `UNION ALL`
- Validates every table: minimum row count, no null `BENE_ID`, corrupt-record count

| Object | Type | Count |
|---|---|---|
| `cms_beneficiary.bronze.cms_beneficiary_<year>` | Delta table | 11 |
| `cms_beneficiary.bronze.cms_beneficiary_all` | View | 1 |

### 2. Silver Layer — Cleansed & Reshaped

📓 [`Silver Layer CMS.ipynb`](Silver%20Layer%20CMS.ipynb)

- Splits columns into **scalar** (demographics, enrollment totals) and **monthly** (13 groups × 12 months = 156 columns)
- **Core table:** trims strings, casts integer and date columns (`dd-MMM-yyyy`), derives `age_band` (`under_65`, `65_74`, `75_84`, `85_plus`) and `is_deceased`, and de-duplicates on `(BENE_ID, _ref_year)`
- **Monthly fact table:** melts the 12-month column groups into long format (`BENE_ID`, `_ref_year`, `month_num`, one column per metric)
- **Data-quality log:** appends row count, null-key and duplicate-key counts for each table on every run

| Table | Grain |
|---|---|
| `cms_beneficiary_core` | One row per beneficiary per year |
| `cms_beneficiary_monthly` | One row per beneficiary per month per year |
| `cms_beneficiary_dq` | One row per table per run |

Monthly metric groups: `hmo_ind`, `mdcr_status_code`, `mdcr_buyin_ind`, `dual_status_code`, `rds_ind`,
`cost_share_group`, `ptc_contract_id`, `ptc_pbp_id`, `ptc_plan_type`, `ptd_contract_id`, `ptd_pbp_id`,
`ptd_segment_id`, `state_county_fips`.

### 3. Gold Layer — Business KPIs

📓 [`Gold Layer CMS.ipynb`](Gold%20Layer%20CMS.ipynb)

Aggregated, dashboard-ready marts with decoded labels (sex, race, dual status):

| Table | What it answers |
|---|---|
| `gold_enrollment_by_year` | Beneficiaries, average age, deceased and ESRD counts/rates per year |
| `gold_enrollment_by_state_year` | Enrollment, average age and mortality by state and year |
| `gold_demographics_by_year` | Age band × sex × race distribution, with share of year |
| `gold_dual_eligible_share` | Share of beneficiaries dually eligible for Medicare and Medicaid |
| `gold_ma_vs_ffs_penetration` | Medicare Advantage, HMO and Part D penetration |
| `gold_plan_contracts` | Beneficiaries per Part C contract and plan type |
| `gold_deceased_cohort` | Mortality rate by age band and year |
| `gold_state_year_kpis` | Combined state-level KPIs (enrollment, dual %, MA %, mortality, ESRD) |

---

## 📊 Dashboard

[`Medicare Beneficiary Data Analysis.lvdash.json`](Medicare%20Beneficiary%20Data%20Analysis.lvdash.json) is an exported Databricks **AI/BI (Lakeview) Dashboard** with three pages:

| Page | Contents |
|---|---|
| **Executive Summary** | Total beneficiaries, average age, enrollment trend, ESRD trend |
| **Plan & Coverage** | MA penetration, HMO vs Part D, dual-eligible share, top 10 plan contracts |
| **State-Level Insights** | State enrollment ranking, dual share by state, MA share by state |

To use it, import the `.lvdash.json` file into your Databricks workspace (**Dashboards → Import**) and point it at the Gold tables.

---

## 📁 Repository Structure

```
.
├── Bronze Layer Cms.ipynb                          # Raw ingestion
├── Silver Layer CMS.ipynb                          # Cleansing and reshaping
├── Gold Layer CMS.ipynb                            # KPI marts
├── Medicare Beneficiary Data Analysis.lvdash.json  # AI/BI dashboard export
└── README.md
```

---

## 🚀 How to Run

1. Import the three notebooks into a Databricks workspace with **Unity Catalog** enabled.
2. Update `SOURCE_BUCKET` in the Bronze notebook to the location of your CMS beneficiary CSVs.
3. Run the notebooks in order: **Bronze → Silver → Gold**.
4. Import the dashboard JSON and attach it to the `cms_beneficiary.gold` tables.

> Note: the Silver notebook uses `DataFrame.melt`, which requires a recent Databricks Runtime (Spark 3.4+).

---

## 🛠 Tech Stack

Databricks · Apache Spark (PySpark & SQL) · Delta Lake · Unity Catalog · Databricks AI/BI Dashboards · Amazon S3
