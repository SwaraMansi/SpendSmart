# SpendSmart

**Live app:** [Open the SpendSmart dashboard](https://spendsmartanalytics.streamlit.app/)

SpendSmart is a Streamlit dashboard with two separate analyses:

1. **Synthetic demo** — business-card spend segments, an application funnel, and an A/B form comparison on generated data.
2. **Real transaction analysis** — customer spend, revenue segments, and monthly revenue using UCI's Online Retail II workbook.

The datasets are stored in separate SQLite tables and are **never joined**. The synthetic data is for demonstration only; it is not evidence of real business impact.

## What the dashboard does

### Synthetic demo

- Groups 500 generated businesses into three spend tiers with SQL `NTILE(3)`.
- Shows funnel counts and the largest relative drop between consecutive stages.
- Compares A and B form submission rates with a two-sided, two-proportion z-test.
- Provides a sidebar industry filter that applies only to this tab.
- Displays computed targeting, funnel, and A/B insights.

### Real transaction analysis

- Reads both workbook sheets, applies the cleaning rules below, and loads the resulting rows into the separate SQLite table `retail_transactions`.
- Uses SQL to calculate each customer's total spend, distinct invoice count, last purchase date, and High/Medium/Low spend tier.
- Summarizes customer counts and share of revenue by tier, plus monthly revenue and a year-over-year monthly comparison. Monetary amounts are in GBP.
- Shows a customer-retention heatmap by first-purchase month, including months with no repeat purchases.
- Shows the cleaning row counts, KPI cards, and interactive charts with hover details.
- If the workbook is not present locally or on the host, offers to download it directly from the UCI repository.

## UCI Online Retail II dataset

The real-data tab uses the UCI Machine Learning Repository's **Online Retail II** dataset by Daqing Chen (2012). It contains transactions from a UK-based online retailer across two Excel sheets:

| Sheet | Source rows |
| --- | ---: |
| `Year 2009-2010` | 525,461 |
| `Year 2010-2011` | 541,910 |
| **Total** | **1,067,371** |

Both sheets contain the same columns: `Invoice`, `StockCode`, `Description`, `Quantity`, `InvoiceDate`, `Price`, `Customer ID`, and `Country`.

### Cleaning applied

Rules run sequentially across both sheets. A row removed by an earlier rule is not counted again by a later rule.

| Step | Rows removed |
| --- | ---: |
| Missing customer ID | 243,007 |
| Cancelled invoice (invoice starts with `C`) | 18,744 |
| Zero or negative quantity | 0 |
| Zero or negative price | 71 |
| Exact duplicate | 26,124 |
| **Rows loaded into SQLite** | **779,425** |

These counts are from the workbook used during development; the app reports counts for the workbook it loads. The source workbook is not committed to this repository. The app can download it on demand from UCI, or you can download it manually and place it at `data/online_retail_II.xlsx`.

### Attribution and license

Chen, D. (2012). *Online Retail II* [Dataset]. UCI Machine Learning Repository. [https://doi.org/10.24432/C5CG6D](https://doi.org/10.24432/C5CG6D). Licensed under [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/).

## Run locally

From the project directory, run:

```powershell
python -m pip install -r requirements.txt
streamlit run app.py
```

The app automatically creates `spendsmart.db` with 500 seeded synthetic businesses if the `businesses` table is missing. You can also generate or recreate that table manually with `python make_data.py`. In the **Real transaction analysis** tab, choose **Download workbook from UCI** if the workbook is not already available. The first dashboard load imports and cleans it into `retail_transactions`; that import is reused while the workbook file remains unchanged. To import the workbook from the command line and print the removal counts, first download it from UCI to `data/online_retail_II.xlsx`, then run:

```powershell
python retail_analysis.py
```

`spendsmart.db` and `data/*.xlsx` are git-ignored. The dashboard can fetch the workbook on demand; the local command-line importer needs the workbook at the path above.

## Tests

```powershell
python -m pytest
```

Tests cover synthetic database initialization, SQL filters and totals, p-value and confidence-interval edge cases, retail cleaning rules, and SQL customer, revenue, year-over-year, and cohort-retention summaries.

## Limitations

- Synthetic results use a fixed seed, and the generator deliberately gives group B a higher submission probability. They do not predict or prove real-world outcomes.
- The A/B p-value uses a normal-approximation two-proportion z-test, and the displayed difference interval uses Newcombe's approximate 95% Wilson-score method. These are sample-based approximations; assumptions and sample size matter, and neither statistical significance nor the interval measures business value or causality.
- Spend tiers are relative thirds based on customer spend, not fixed business-defined thresholds; customers with equal spend can fall on different tier boundaries.
- Online Retail II is historical data from one retailer (2009–2011), not representative of current customers or other businesses.
- Revenue is calculated as `Quantity × Price` after cleaning. It is not profit and has no additional tax, cost, or discount adjustments.
- No production authentication, persistent hosting database, or real-time data pipeline is included.
