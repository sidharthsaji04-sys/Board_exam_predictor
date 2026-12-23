import tomllib
import psycopg

with open(".streamlit/secrets.toml", "rb") as f:
    url = tomllib.load(f)["DB_URL"]

with psycopg.connect(url) as conn:
    print(conn.execute("SELECT version()").fetchone())