import psycopg
from fastapi import FastAPI

app = FastAPI()

conn = psycopg.connect("postgresql://sherag:sherag@localhost:5432/sherag",
    autocommit=True,
)

@app.get("/health")
def health():
    conn.execute("SELECT 1")
    return {"status":"ok"}