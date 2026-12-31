import psycopg
import os
from fastapi import FastAPI,File,UploadFile,HTTPException
from uuid import UUID
import hashlib

from rag import generate_embeddings,embed_question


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
        'SELECT id,status FROM documents WHERE content_hash=%s',(fingerprint,)
    ).fetchone()

    #DO NOT FORGET TO USE row[0] ,row is a tuple
    if row:
        return {"id":str(row[0]),"status":row[1],"duplicate":True}
    #copy the contents of the file into another and adding it to db
    os.makedirs("uploads",exist_ok=True)
    with open(f"uploads/{fingerprint}.pdf","wb") as f:
        f.write(data)

    row = conn.execute(
        'INSERT INTO documents (filename,content_hash) VALUES (%s,%s) RETURNING id,status',
        (file.filename,fingerprint)
    ).fetchone()
    return {"id":str(row[0]),"status":row[1],"duplicate":False}

@app.post("/documents/{doc_id}/process")
def process_document(doc_id:UUID):
    row = conn.execute('SELECT content_hash FROM documents WHERE id=%s',(doc_id,)).fetchone()

    if not(row):
        raise HTTPException(status_code=404,detail="Required document not found")

    #DO NOT FORGET TO USE row[0] ,row is a tuple
    conn.execute("UPDATE documents SET status='processing' WHERE id=%s",(doc_id,))
    try:
        path = f"uploads/{row[0]}.pdf"
        rows = generate_embeddings(path)

        #Removing older chunks
        conn.execute("DELETE FROM chunks WHERE document_id = %s",(doc_id,))

        for page, text, vector in rows:
            #converting these vectors into text form with brackets
            vector_text = "[" + ",".join(str(x) for x in vector) + "]"
            conn.execute(
                "INSERT INTO chunks (document_id,page,text, embedding) VALUES(%s,%s,%s,%s::vector)",(doc_id,page,text,vector_text)
            )
    except Exception as e:
        conn.execute("UPDATE documents SET status = 'failed' WHERE id = %s", (doc_id,))
        raise HTTPException(status_code=500,detail=f"failed to process documents: {e}")

        
    conn.execute("UPDATE documents SET status='ready' WHERE id=%s",(doc_id,))
    return {"id":str(doc_id),"chunks":len(rows)}

def search_chunks(question,k):
    question_vector = embed_question(question)
    vector_text = "[" + ",".join(str(x) for x in question_vector) + "]"

    rows = conn.execute("SELECT c.text, c.page, d.filename,c.embedding <=> %s::vector AS distance FROM chunks c JOIN documents d ON d.id = c.document_id ORDER BY distance LIMIT %s",(vector_text,k)).fetchall()

    results = []
    for r in rows:
        results.append({
            "text": r[0],
            "page": r[1],
            "filename": r[2],
            "distance": float(r[3]),
        })
    return results

@app.get("/ask")
def ask(question:str,k:int = 5):
    chunks = search_chunks(question,k)

    if not(chunks):
        return {"answer":"Could not find any document related to the query","sources":[]}
    