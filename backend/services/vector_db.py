# Fichier: backend/services/vector_db.py

import chromadb
from chromadb.config import Settings
import logging
from typing import List, Dict, Any, Optional
import uuid

logger = logging.getLogger(__name__)

class VectorDB:
    """Service de base de données vectorielle utilisant ChromaDB"""
    
    def __init__(self, persist_directory: str = "./chroma_db"):
        """
        Initialise la base de données vectorielle
        
        Args:
            persist_directory: Répertoire de persistance pour ChromaDB
        """
        self.persist_directory = persist_directory
        self.client = None
        self.collection = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialise le client ChromaDB"""
        try:
            self.client = chromadb.PersistentClient(
                path=self.persist_directory,
                settings=Settings(anonymized_telemetry=False)
            )
            self.collection = self.client.get_or_create_collection(name="default_collection")
            logger.info(f"VectorDB initialisée avec succès dans {self.persist_directory}")
        except Exception as e:
            logger.error(f"Erreur d'initialisation de VectorDB, tentative en mémoire: {e}")
            try:
                self.client = chromadb.Client()
                self.collection = self.client.get_or_create_collection(name="default_collection")
                logger.warning("VectorDB initialisée en mode mémoire (pas de persistance)")
            except Exception as fallback_error:
                logger.critical(f"Erreur critique VectorDB, impossible d'initialiser: {fallback_error}")
                raise

    def add_documents(self, documents: List[str], metadatas: Optional[List[Dict]] = None, ids: Optional[List[str]] = None) -> bool:
        """Ajoute des documents à la base vectorielle."""
        if not self.collection:
            logger.error("Collection non initialisée.")
            return False
        try:
            ids = ids or [str(uuid.uuid4()) for _ in documents]
            metadatas = metadatas or [{"source": "unknown"} for _ in documents]
            self.collection.add(documents=documents, metadatas=metadatas, ids=ids)
            logger.info(f"Ajouté {len(documents)} documents.")
            return True
        except Exception as e:
            logger.error(f"Erreur lors de l'ajout de documents: {e}")
            return False

    def search(self, query: str, n_results: int = 5) -> Dict[str, Any]:
        """Recherche des documents similaires."""
        if not self.collection:
            logger.error("Collection non initialisée.")
            return {"documents": [], "metadatas": [], "distances": []}
        try:
            results = self.collection.query(query_texts=[query], n_results=n_results)
            return {
                "documents": results.get("documents", [[]])[0],
                "metadatas": results.get("metadatas", [[]])[0],
                "distances": results.get("distances", [[]])[0]
            }
        except Exception as e:
            logger.error(f"Erreur lors de la recherche: {e}")
            return {"documents": [], "metadatas": [], "distances": []}

# Création d'une instance unique pour être utilisée dans toute l'application
vector_db = VectorDB()