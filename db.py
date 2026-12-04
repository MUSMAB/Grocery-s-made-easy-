"""Shared SQL Server connection helper."""

import os
import pyodbc


def get_connection(database="db_labdullah", *, autocommit=False):

    return pyodbc.connect(
        driver="ODBC Driver 18 for SQL Server",
        server="cosc304.ok.ubc.ca",
        database=database,
        uid=os.environ["DB_USER"],
        pwd=os.environ["DB_PASSWORD"],
        Encrypt="yes",
        TrustServerCertificate="yes",
        timeout=10,
        autocommit=autocommit,
    )