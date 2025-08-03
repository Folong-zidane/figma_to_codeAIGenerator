from fastapi import FastAPI
from pydantic import BaseModel
from typing import List
from langchain_community.embeddings import HuggingFaceEmbeddings
import logging

# Configuration du logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI()

# Modèle léger, chargé une seule fois au démarrage
logger.info("Chargement du modèle d'embedding (all-MiniLM-L6-v2)...")
embedding_model = HuggingFaceEmbeddings(
    model_name="all-MiniLM-L6-v2",
    model_kwargs={'device': 'cpu'}
)
logger.info("✅ Modèle d'embedding chargé.")

class EmbeddingRequest(BaseModel):
    texts: List[str]

class QueryRequest(BaseModel):
    query: str

@app.post("/embed-documents", response_model=List[List[float]])
def embed_documents(request: EmbeddingRequest):
    logger.info(f"Embedding de {len(request.texts)} documents...")
    embeddings = embedding_model.embed_documents(request.texts)
    logger.info("Embedding terminé.")
    return embeddings

@app.post("/embed-query", response_model=List[float])
def embed_query(request: QueryRequest):
    logger.info(f"Embedding de la requête : {request.query[:50]}...")
    embedding = embedding_model.embed_query(request.query)
    logger.info("Embedding terminé.")
    return embedding

@app.get("/health")
def health_check():
    return {"status": "ok"}