"""Database configuration and local storage."""

import os
import sqlite3
from contextlib import closing, contextmanager
from functools import lru_cache
from pathlib import Path


def loadSettings():
    env_file = Path(__file__).with_name('.env')
    if not env_file.is_file():
        return
    try:
        from dotenv import load_dotenv
    except ModuleNotFoundError as error:
        raise RuntimeError('Install python-dotenv to load the .env file.') from error
    load_dotenv(env_file, interpolate=False)


def azureConfigured():
    return any(os.getenv(key, '').strip() for key in (
        'DATABASE_URL', 'AZURE_SQL_SERVER', 'AZURE_SQL_DATABASE', 'AZURE_SQL_USER', 'AZURE_SQL_PASSWORD',
    ))


@lru_cache(maxsize=1)
def getAzureEngine():
    from sqlalchemy import create_engine
    from sqlalchemy.engine import URL

    url = os.getenv('DATABASE_URL', '').strip()
    if not url:
        settings = {
            'host': os.getenv('AZURE_SQL_SERVER', '').strip(),
            'database': os.getenv('AZURE_SQL_DATABASE', '').strip(),
            'username': os.getenv('AZURE_SQL_USER', '').strip(),
            'password': os.getenv('AZURE_SQL_PASSWORD', ''),
        }
        if not all(settings.values()):
            raise ValueError('Set DATABASE_URL or all four AZURE_SQL connection settings.')
        url = URL.create('mssql+pyodbc', **settings, port=1433, query={
            'driver': 'ODBC Driver 18 for SQL Server',
            'Encrypt': 'yes',
            'TrustServerCertificate': 'no',
        })
    return create_engine(url, pool_pre_ping=True, hide_parameters=True, connect_args={'timeout': 10})


@contextmanager
def localDatabase(path):
    with closing(sqlite3.connect(path)) as connection, connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY,
                password_hash TEXT NOT NULL
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS uploads (
                basket INTEGER NOT NULL,
                product INTEGER NOT NULL,
                transaction_data TEXT NOT NULL,
                PRIMARY KEY (basket, product)
            )
        """)
        yield connection
