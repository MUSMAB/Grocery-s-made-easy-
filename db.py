import os
import pyodbc


def get_connection(database=None, *, autocommit=False):

    return pyodbc.connect(
        driver="ODBC Driver 18 for SQL Server",
        server=os.environ["DB_HOST"],
        database=database or os.environ["DB_NAME"],
        uid=os.environ["DB_USER"],
        pwd=os.environ["DB_PASSWORD"],
        Encrypt="yes",
        TrustServerCertificate="yes",
        timeout=10,
        autocommit=autocommit,
    )