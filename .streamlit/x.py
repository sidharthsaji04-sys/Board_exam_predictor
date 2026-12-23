import tomllib
from urllib.parse import urlparse, unquote
import pg8000.dbapi

with open(".streamlit/secrets.toml", "rb") as f:
    url = tomllib.load(f)["DB_URL"]

u = urlparse(url)
conn = pg8000.dbapi.connect(
    user=unquote(u.username),
    password=unquote(u.password),
    host=u.hostname,
    port=u.port or 5432,
    database=u.path.lstrip("/"),
    ssl_context=True,           # Supabase requires an encrypted connection
)
cur = conn.cursor()
cur.execute("SELECT version()")
print(cur.fetchone())
conn.close()