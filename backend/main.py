import psycopg
import os
from fastapi import FastAPI,File,UploadFile,HTTPException
from uuid import UUID
import hashlib

app = FastAPI()

conn = psycopg.connect("postgresql://sherag:sherag@localhost:5432/sherag",
    autocommit=True,
)

@app.get("/health")
def health():
    conn.execute("SELECT 1")
    return {"status":"ok"}

@app.post("/documents",status_code=202)
async def upload(file:UploadFile = File(...)):
    if not (file.filename.lower().endswith(".pdf")):
        raise HTTPException(status_code=400,detail="Only PDF files are allowed")
    
    #reading the file and making its hash
    #in bytes
    data = await file.read()

    fingerprint = hashlib.sha256(data).hexdigest()

    #now checking if the fingerprint matches or not(already present or not)
    row = conn.execute(
        'SELECT id,status FROM documents WHERE content_hash=%s',(fingerprint)
    ).fetchone()

    if row:
        return {"id":str(row[0]),"status":row[1],"duplicate":True}
    #copy the contents of the file into another and adding it to db
    os.makedirs("uploads",exist_ok=True)
    with open(f"uploads/{fingerprint}.pdf","wb") as f:
        f.write(data)

    row = conn.execute(
        'INSERT INTO documents (filename,content_hash) VALUES (%s,%s) RETURING id,status',
        (file.filename,fingerprint)
    )
    return {"id":str(row[0]),"status":row[1],"duplicate":False}

    
