from pathlib import Path
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent / 'data'
COLUMNS = {
    'households': ['HSHD_NUM', 'LOYALTY_FLAG', 'AGE_RANGE', 'MARITAL_STATUS', 'INCOME_RANGE', 'HOMEOWNER_DESC', 'HSHD_COMPOSITION', 'HSHD_SIZE', 'CHILDREN'],
    'products': ['PRODUCT_NUM', 'DEPARTMENT', 'COMMODITY', 'BRAND_TYPE', 'NATURAL_ORGANIC_FLAG'],
    'transactions': ['BASKET_NUM', 'HSHD_NUM', 'PURCHASE_DATE', 'PRODUCT_NUM', 'SPEND', 'UNITS', 'STORE_REGION', 'WEEK_NUM', 'YEAR'],
}
ALIASES = {'L': 'LOYALTY_FLAG', 'MARITAL': 'MARITAL_STATUS', 'HOMEOWNER': 'HOMEOWNER_DESC', 'HH_SIZE': 'HSHD_SIZE', 'BRAND_TY': 'BRAND_TYPE', 'PURCHASE_': 'PURCHASE_DATE', 'DATE': 'PURCHASE_DATE', 'STORE_R': 'STORE_REGION'}
KEYS = {'households': ['HSHD_NUM'], 'products': ['PRODUCT_NUM'], 'transactions': ['BASKET_NUM', 'PRODUCT_NUM']}


def filterTransactions(df):
    dates = df['PURCHASE_DATE']
    return df.loc[dates.dt.month.isin([8, 9, 10, 11, 12]) & (dates.dt.day > dates.dt.days_in_month - 7)].copy()


def cleanData(df, table):
    df = df.copy()
    df.columns = df.columns.str.strip().str.upper()
    df = df.rename(columns=ALIASES)
    if df.columns.duplicated().any() or set(df.columns) != set(COLUMNS[table]):
        raise ValueError(f'{table}: expected columns {COLUMNS[table]}')
    df = df[COLUMNS[table]]
    for col in df.columns:
        if pd.api.types.is_object_dtype(df[col]) or pd.api.types.is_string_dtype(df[col]):
            df[col] = df[col].astype('string').str.strip().replace(r'(?i)^(null|nan|none)?$', pd.NA, regex=True)
    for col in ['HSHD_NUM', 'PRODUCT_NUM', 'BASKET_NUM', 'WEEK_NUM', 'YEAR', 'UNITS']:
        if col in df:
            df[col] = pd.to_numeric(df[col], errors='raise').astype('int64')
    if table == 'transactions':
        df['SPEND'] = pd.to_numeric(df['SPEND'], errors='raise').astype(float)
        # Original CSV uses DD-MON-YY; ISO dates also accepted in uploads.
        raw = df['PURCHASE_DATE']
        dates = pd.to_datetime(raw, format='%d-%b-%y', errors='coerce')
        df['PURCHASE_DATE'] = dates.fillna(pd.to_datetime(raw.where(dates.isna()), format='%Y-%m-%d', errors='coerce'))
        if df.isna().any().any() or df['SPEND'].isin([float('inf'), float('-inf')]).any():
            raise ValueError('Invalid or missing transaction values')
        if not df['YEAR'].eq(df['PURCHASE_DATE'].dt.year).all():
            raise ValueError('YEAR must match PURCHASE_DATE')
        df = filterTransactions(df)
    if df[KEYS[table]].isna().any().any() or df.duplicated(KEYS[table]).any():
        raise ValueError(f'{table}: missing or duplicate key')
    return df.reset_index(drop=True)


def readData(source, table):
    return cleanData(pd.read_csv(source, dtype=str), table)


def loadLocalTables(dataDir=DATA_DIR):
    return {table: readData(Path(dataDir) / f'400_{table}.csv', table) for table in COLUMNS}


def joinRetailData(tables):
    transactions = tables['transactions'].copy()
    transactions['PURCHASE_DATE'] = pd.to_datetime(transactions['PURCHASE_DATE'])
    transactions = filterTransactions(transactions)
    df = transactions.merge(tables['households'], on='HSHD_NUM', how='left', validate='many_to_one', indicator=True)
    if not df['_merge'].eq('both').all():
        raise ValueError('Transactions reference unknown households')
    df = df.drop(columns='_merge').merge(tables['products'], on='PRODUCT_NUM', how='left', validate='many_to_one', indicator=True)
    if not df['_merge'].eq('both').all():
        raise ValueError('Transactions reference unknown products')
    return df.drop(columns='_merge')


def getLocalRetailData(dataDir=DATA_DIR):
    return joinRetailData(loadLocalTables(dataDir))


if __name__ == '__main__':
    tables = loadLocalTables()
    df = joinRetailData(tables)
    print({name: len(table) for name, table in tables.items()})
    print('Joined rows:', len(df), '| Baskets:', df.BASKET_NUM.nunique(), '| Active households:', df.HSHD_NUM.nunique())
    print('Household 10:', len(df[df.HSHD_NUM == 10]))
    print(df.groupby('YEAR').agg(rows=('BASKET_NUM', 'size'), dates=('PURCHASE_DATE', 'nunique'), spend=('SPEND', 'sum')))
