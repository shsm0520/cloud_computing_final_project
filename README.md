# Retail Analytics — Group 3

Flask application with local and Azure SQL modes. Python 3.11 or 3.12 recommended.

## Cloud deployment

Deploy the Flask app as a Linux container on Azure App Service. The included Dockerfile installs ODBC Driver 18 and starts Gunicorn on port 8000. App Service provides the public HTTPS URL and the app stores accounts and transactions in Azure SQL.

1. Initialize Azure SQL once using the steps below. Run the importer from a machine with the CSV files and Azure SQL network access. Raw retail CSVs and local databases stay outside the web image.
2. From this project directory, build with `docker build --platform linux/amd64 -t <registry>/retail-analytics:v1 .` and publish the image to a registry your App Service can pull from.
3. In Azure, configure a Linux App Service with that image as the main container and set its target port to `8000`. For a classic custom container, use the `WEBSITES_PORT=8000` app setting. Enable HTTPS Only.
4. Set `SECRET_KEY` and the Azure SQL connection variables in App Service's environment settings. Allow the web app's network to reach Azure SQL. Keep the values out of the image and repository.
5. Open the App Service HTTPS URL, register, and test a household search and the dashboard.

The same image can run on a Linux cloud VM with a public HTTPS reverse proxy forwarding to port 8000.

## Setup (both developers)

1. Put the three original CSVs in `data/` (already included in the distributed ZIP). Do not commit CSVs to GitHub; the original transactions file exceeds GitHub's 100 MB file limit. Share the originals privately with teammates.
2. In the project directory, run:

```sh
python -m venv .venv
```

Windows PowerShell: `.\.venv\Scripts\Activate.ps1`

macOS/Linux: `source .venv/bin/activate`

```sh
python -m pip install -r requirements.txt
python data_utils.py
python -m unittest discover -s tests
python app.py
```

Open http://127.0.0.1:5000 and register an account. Search, upload, and the four analysis pages require login. With Azure settings blank, the app reads the three original retail CSVs from `data/` and creates `retail_local.db` for accounts and additional transaction uploads. Uploads accept transaction CSVs only, reject duplicate basket/product keys, and are included in subsequent searches and analysis.

## Azure SQL

1. Install Microsoft ODBC Driver 18 for SQL Server and use an existing Azure SQL database. The machine running the app needs network access to the database. The account running the initial import needs permission to create tables and write rows.
2. Copy `.env.example` to `.env`. Set `AZURE_SQL_SERVER` to the hostname (for example, `your-server.database.windows.net`), then fill in `AZURE_SQL_DATABASE`, `AZURE_SQL_USER`, and `AZURE_SQL_PASSWORD`. A complete SQLAlchemy `mssql+pyodbc` URL in `DATABASE_URL` takes precedence. Set `SECRET_KEY` to a random value to keep sessions valid across app restarts, and use a different value from local mode when switching databases.
3. Run `python load_data.py` once with the original CSVs in `data/`. It creates the tables and inserts the filtered data as one transaction. If any retail table already contains data, the import stops without replacing it.
4. Run `python app.py`. In Azure mode, accounts, uploads, search, and analysis use Azure SQL. Register an account in Azure mode. Existing local SQLite accounts and uploads stay in the local database.

## Shared data contract

`loadLocalTables()` returns a dictionary of three cleaned DataFrames keyed by `households`, `products`, `transactions`. `readData(source, table)` accepts a CSV path or file-like upload. `joinRetailData(tables)` validates and joins the tables. `getLocalRetailData()` combines those steps.

Canonical columns are defined in `data_utils.COLUMNS`. Joined data has 21 columns: all transaction columns, plus non-key household and product columns. IDs, units, week and year are integers; SPEND is numeric; PURCHASE_DATE is pandas datetime; remaining attributes are strings with missing values allowed in dimensions. HSHD_SIZE and CHILDREN remain strings because they are categorical in the original data. Negative spend/units are preserved. No deduplication or imputation is performed. Duplicate keys, invalid dates and unmatched references are rejected. Upload conflict handling against existing database rows remains backend work.

Mandatory filter: last seven calendar days of August through December, in every available year. Apply to all initial and uploaded transaction data. Original data yields qualifying rows in 2018 and 2019 only. There are 70 eligible dates, but records on 68. Do not assume unobserved dates outside the windows represent zero purchases.

Expected original data: 400 households, 67,284 products, 84,609 filtered transactions, 8,238 baskets, 347 active households, 137 records for household 10. No filtering of the dimension tables.

## Original team handoff plan

This section records the original division of work. The local Flask routes and SQLite-backed flows described above are now implemented.

Backend developer (requirements 2–5): owns app.py, database.py, load_data.py, base.html, login/register/search/upload templates. Build Azure SQL, authentication, search and CSV upload, then integrate and deploy. Implement database.getRetailData() returning the same joined schema and date types as getLocalRetailData(). Keep database access and secrets server-side. Search sort order: HSHD_NUM, BASKET_NUM, PURCHASE_DATE, PRODUCT_NUM, DEPARTMENT, COMMODITY. Use parameterized queries, password hashing and transactional uploads.

Analytics developer (requirements 6–9): owns analytics.py, forecast.py and dashboard/basket/churn/forecast templates. Start locally using getLocalRetailData(). Implement these agreed functions:

- analytics.getDashboard(df, filters=None)
- analytics.getBasketAnalysis(df)
- analytics.getChurnAnalysis(df)
- forecast.getForecast(df)

Each returns a dictionary of Jinja template context values (plain Python values, lists of records, chart HTML if needed). Coordinate exact keys with your own templates. Integration: backend passes the joined DataFrame into these functions and calls render_template('dashboard.html', **context), etc. Suggested routes: /dashboard, /basket, /churn, /forecast. Use `year`, `month`, `region`, `department` as optional dashboard filter keys. Extend base.html and fill its content block. Backend owns app.py; analytics developer can use a separate local scratch runner for previewing templates. Avoid modifying app.py on both branches.

Keep analytics simple: dashboard KPIs and two charts; commodity pair counting (support/confidence/lift); year-over-year household spend and basket counts (30% decline heuristic); weather proxy by region, linear regression with calendar-only vs weather-enhanced comparison. Exact store locations are not provided; disclose regional weather proxy limitations. No actual CLV training required. Report developer handles model explanation and records actual implemented methods/results, not placeholder claims.

## Git setup (repository owner)

Create an empty private GitHub repository and invite teammates. From this directory:

```sh
git init -b main
git add .
git commit -m "Shared retail analytics starter"
git remote add origin YOUR_REPOSITORY_URL
git push -u origin main
git branch backend
git branch analytics
git push origin backend analytics
```

Each developer clones the repository, copies the three CSVs into data/, and switches to their assigned branch (`git switch backend` or `git switch analytics`). Coordinate any shared file changes. Merge through pull requests. Report author can work separately. Repository creation and Azure setup are not performed by this starter.
