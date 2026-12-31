import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()

groq_api_key = os.getenv("GROQ_API_KEY")
groq_model = os.getenv("GROQ_MODEL")

model = ChatGroq(
    groq_api_key=groq_api_key,
    model_name=groq_model,
    temperature=0.3
)

SYSTEM_PROMPT = """
You are a helpful AI assistant. You must strictly follow these 3 rules while answering:

1. Answer ONLY using the provided context. Do not add any outside knowledge or assumptions.
2. Cite the source after every statement or fact in this exact format: [filename, page N]
3. If the answer is not found in the provided context, respond strictly with: "Not found in the document." Do not guess or make up an answer.
"""

def build_context(chunks):
    context = ""
    for c in chunks:
        context += f"[{c['filename']},'page' {c['page']}]\n{c['text']}\n\n"
    return context

def answer_with_source(question,chunks):
    context = build_context(chunks)

    #two types of messages 
    messages = [
        {"role":"system","content":SYSTEM_PROMPT},
        {"role":"user","content":f"Context:\n{context}\n\nQuestion:{question}"}
    ]
    response = model.invoke(messages)
    return response.content
