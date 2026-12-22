# Grocery Delivery Analytics Pipeline

SYST52461 Big Data Storage and Analysis term project built with Databricks, PySpark, Delta tables, the Bronze-Silver-Gold medallion architecture, exploratory analysis, and a native Databricks dashboard.

## Public grocery basket study

[Open Basket Clock](https://hazimali07.github.io/grocery-delivery-analytics-pipeline/) to compare checkout volume, average basket size and reorder share by day and hour. The source is **The Instacart Online Grocery Shopping Dataset 2017**, used here for non-commercial analysis. It contains **3,421,083 order headers**, including 75,000 held-out orders with no public item lists. The explorer uses **3,346,083 baskets and 33,819,106 item lines** from the prior and training files. Overall, 59.0% of those item lines were flagged as previously purchased by the same anonymous user.

The pipeline checks cart positions, duplicated item keys, order and product references, and source totals. Only aggregate data and checksums are published. The source includes order timing and basket contents. Prices, delivery times and service performance are outside its scope. [Instacart source and terms](https://tech.instacart.com/3-million-instacart-orders-open-sourced-d40d29ead6f2) · [Aggregate evidence](docs/basket/evidence.json)

Rebuild with Python 3.12 or later and DuckDB 1.5.6. The original Instacart download is unavailable. Two public archives provide the original files:

```bash
python -m pip install duckdb==1.5.6
curl --fail --location https://codeload.github.com/subwaymatch/instacart-dataset-2017/tar.gz/refs/heads/main -o instacart-core.tar.gz
tar -xf instacart-core.tar.gz
unzip instacart-dataset-2017-main/orders.csv.zip -d instacart-dataset-2017-main
curl --fail --location https://media.githubusercontent.com/media/tiepvupsu/tabml_data/master/instacart/order_products__prior.csv -o order_products__prior.csv
python scripts/build_basket_clock.py instacart-dataset-2017-main order_products__prior.csv
```

## Original team project dashboard

Open the [dashboard screenshot](report/assets/dashboard_published.jpg) and [five-page report](report/SYST52461_Term_Project_Report.pdf). Start with the **27.14% on-time delivery rate**, then look at delivery distance and the way the dashboard defines completed orders. The [team contribution record](docs/TEAM_CONTRIBUTIONS.md) identifies the owners of each analysis. I owned customer analysis and final integration.

The dataset represents a fictional business. The dashboard numbers describe that synthetic scenario.

## Business question

FreshRoute needs a repeatable view of customers, orders, stores, products, discounts, and deliveries so stakeholders can identify revenue drivers, customer patterns, and operational bottlenecks.

## Tools

Databricks · PySpark · Delta Lake · Spark SQL · Bronze-Silver-Gold architecture · GitHub · PDF reporting

## Project at a glance

- **Scenario:** FreshRoute, a fictional grocery-delivery company operating 25 stores across five Ontario cities.
- **Databricks location:** catalog `workspace`, schema `analytics`.
- **Reproducible source data:** six related synthetic tables generated with seed `52461`.
- **Dashboard evidence:** [public dashboard preview](https://github.com/HazimAli07/grocery-delivery-analytics-pipeline/blob/main/report/assets/dashboard_published.jpg) · [term-project report](https://github.com/HazimAli07/grocery-delivery-analytics-pipeline/blob/main/report/SYST52461_Term_Project_Report.pdf).
- **Interactive Databricks dashboard:** workspace access required; the preview and report above are the recruiter-facing evidence.
- **Final report:** [`report/SYST52461_Term_Project_Report.pdf`](report/SYST52461_Term_Project_Report.pdf), exactly five letter-size pages.

## My contribution

My documented ownership was **customer analysis and final integration**. The project is a six-person team build using synthetic data; the other analytical workstreams and their owners are listed below. Review the [contribution record](docs/TEAM_CONTRIBUTIONS.md), [public dashboard preview](report/assets/dashboard_published.jpg) and [final report](report/SYST52461_Term_Project_Report.pdf) for the implementation and team evidence.

## Visual evidence

![Published dashboard preview](report/assets/dashboard_published.jpg)

The [public dashboard preview](https://github.com/HazimAli07/grocery-delivery-analytics-pipeline/blob/main/report/assets/dashboard_published.jpg) and [five-page report](https://github.com/HazimAli07/grocery-delivery-analytics-pipeline/blob/main/report/SYST52461_Term_Project_Report.pdf) are the recruiter-facing evidence. The interactive Databricks dashboard requires workspace sign-in.

## Team and ownership

| Member | GitHub account | Primary ownership |
|---|---|---|
| Hazim Ali | [`HazimAli07`](https://github.com/HazimAli07) | Customers and final integration |
| Mannan | [`Mannan1398`](https://github.com/Mannan1398) | Store performance |
| Maheshwar | [`maheshwartandon`](https://github.com/maheshwartandon) | Product and category performance |
| Sweta | [`shwetachd1`](https://github.com/shwetachd1) | Order and monthly trends |
| Omar Leopoldo | [`OmarLeoR`](https://github.com/OmarLeoR) | Discount and revenue analysis |
| Shreyansh Pankaj | [`ShreyanshJoshi4444`](https://github.com/ShreyanshJoshi4444) | Delivery performance |

## Run in Databricks

1. `notebooks/01_bronze_generation.ipynb` creates deliberately imperfect Bronze Delta tables for customers, stores, products, orders, order items, and deliveries.
2. `notebooks/02_silver_processing.ipynb` parses, cleans, validates, deduplicates, and enforces primary-key and foreign-key integrity.
3. `notebooks/03_gold_eda.ipynb` produces analysis-ready sales-line, order, store, product, customer, monthly, category, discount, distance, loyalty, and executive-KPI tables.
4. Run the read-only owner validation notebooks `04` through `09` after Gold. Each reads the final tables and ends with a clearly named `*_VALIDATION_PASSED` marker. None of these notebooks writes or replaces tables.
5. Refresh the published dashboard datasets and confirm the KPI cards and global Month filter.

The three pipeline notebooks must be run in numeric order. The owner notebooks can then be run independently in any order.

## Verified Gold results

| KPI | Result |
|---|---:|
| Total net revenue | $172,835.74 |
| Completed orders | 3,636 |
| Average order value | $47.53 |
| On-time delivery rate | 27.14% |
| Repeat-customer rate | 83.32% |

The leading category is **Meat & Seafood** with 2,710 units, $50,649.02 net revenue, and $15,531.76 gross profit. The leading store is **FreshRoute Oakville 1** with 171 completed orders, 154 unique customers, and $9,477.16 net revenue.

## Data relationships

- `customers.CustomerID -> orders.CustomerID`
- `stores.StoreID -> orders.StoreID`
- `stores.StoreID -> products.StoreID`
- `orders.OrderID -> order_items.OrderID`
- `products.ProductID -> order_items.ProductID`
- `orders.OrderID -> deliveries.OrderID`

## Limitations and evidence boundary

- FreshRoute is a fictional Ontario grocery-delivery scenario using deterministic synthetic data; the KPIs are not real company performance.
- The interactive dashboard is workspace-authenticated. Use the public preview and report when reviewing the project outside Databricks.
- The reported KPIs reflect the verified Gold snapshot; rerunning the pipeline can produce a new snapshot that should be rechecked before publication.

## Repository structure

```text
notebooks/   3 pipeline notebooks and 6 read-only owner validations
dashboard/   Databricks SQL queries and dashboard build/verification guide
report/      final five-page PDF, report source notes, and chart assets
docs/        data dictionary, contribution record, reviews, and checklist
data/        reproducible preview tables matching the verified Gold output
```

All six teammates contributed through their own GitHub accounts. The merged pull requests and final integration record are documented in [`docs/TEAM_CONTRIBUTIONS.md`](docs/TEAM_CONTRIBUTIONS.md).
