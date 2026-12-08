# SpendSmart

SpendSmart has two independent analyses in separate dashboard tabs:

- **Synthetic demo:** seeded business-card spend segments, an application funnel, and an A/B comparison. This data is synthetic and does not demonstrate real business outcomes or impact.
- **Real transaction analysis:** customer spend metrics, spend segments, revenue share, and monthly revenue from the UCI Online Retail II workbook. This historic transaction dataset is not joined to the synthetic demo.

## Features

- The synthetic tab groups businesses into spend tiers with SQL `NTILE(3)`, shows funnel drop-off, and compares A/B submission rates with a two-sided two-proportion z-test.
- Both tabs use responsive KPI cards and interactive charts with hover details to make the main comparisons easier to scan.
- The synthetic-only industry filter updates only the synthetic tab.
- The real-data tab cleans both workbook sheets, reports removed rows for each rule, and loads the cleaned transactions into the separate `retail_transactions` SQLite table.
- SQL computes each real customer's total spend, distinct order count, and last purchase date, then assigns High/Medium/Low spend tiers with `NTILE(3)`.
- Shows real-data segment customer counts and revenue share, customer metrics, and monthly revenue. Monetary amounts are in GBP.
- Handles empty filters, missing A/B groups, zero denominators, and zero-variance samples in the synthetic analysis.

## Run

From this directory, place the UCI workbook at `data/online_retail_II.xlsx`, then run:

```powershell
python -m pip install -r requirements.txt
python make_data.py
streamlit run app.py
```

Open **Real transaction analysis** to import the workbook into `spendsmart.db`; the first load reports the number of rows removed by each cleaning rule. The import is cached while the workbook file remains unchanged. To load it outside the dashboard and print the cleaning counts, run `python retail_analysis.py`. The synthetic generator writes the `businesses` table; the retail importer writes a separate `retail_transactions` table. Neither analysis joins the two.

## Test

```powershell
python -m pytest
```

## Real-data source and attribution

The workbook is UCI Machine Learning Repository's **Online Retail II** dataset by Daqing Chen (2012): [dataset record](https://doi.org/10.24432/C5CG6D). It is licensed under [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/). The dashboard uses the workbook's two sheets and applies the cleaning rules below.

## Limitations

- The 500 businesses and outcomes are synthetic, generated with a fixed random seed. The generator intentionally gives group B a higher submission probability; this is a demonstration input, not evidence that a shorter form works in practice.
- The p-value uses a normal-approximation two-proportion z-test. Its result depends on test assumptions and sample size; it is not a measure of business value or causation.
- No real user data, eligibility rules, deployment controls, or user research are included. The proposed pre-application eligibility check in the PRD is an **untested idea**.
- Spend tiers are based on relative rank, not business-defined thresholds; equal spend values can be split across tier boundaries.
- Online Retail II describes a particular retailer during 2009–2011; it is historical, not representative of current or other businesses, and is not connected to the synthetic data.
- The real-data analysis removes rows without a customer ID, cancelled invoice IDs starting with `C`, non-positive quantities or prices, and exact duplicates. Segment revenue and monthly revenue therefore describe only the remaining rows. Revenue is calculated as `Quantity × Price` in the source currency (GBP); this is not profit and includes no additional adjustments.
