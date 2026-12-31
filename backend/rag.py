from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings

embeddings = HuggingFaceEmbeddings(model_name='sentence-transformers/all-MiniLM-L6-v2')

def generate_embeddings(path,size=1000,overlap=200):
    docs = PyPDFLoader(path).load()

    splitter = RecursiveCharacterTextSplitter(chunk_size=size, chunk_overlap=overlap)

    chunks = splitter.split_documents(docs)

    texts = [c.page_content for c in chunks]
    #chunks = text + page no. ,we only need text here
    vectors = embeddings.embed_documents(texts)

    results = []
    for chunk,vector in zip(chunks, vectors):
        page = chunk.metadata["page"] + 1
        results.append((page, chunk.page_content,vector))
    return results

def embed_question(question):
    return embeddings.embed_query(question)

