# Fichier: backend/api/project_management.py

import logging
from fastapi import APIRouter, HTTPException, Body
from pydantic import BaseModel

from backend.config import settings
# On importe la classe, pas l'instance, pour pouvoir l'instancier ici
from scripts.project_indexer import ProjectIndexer

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/projects", tags=["Project Management"])

class IndexRequest(BaseModel):
    project_id: str
    path: str # Le chemin local du projet à indexer

@router.post("/index", summary="Indexer un projet dans la base de données vectorielle")
async def index_project_endpoint(request: IndexRequest):
    logger.info(f"Requête d'indexation reçue pour le projet '{request.project_id}' au chemin '{request.path}'")
    try:
        # Instancier l'indexeur avec le bon chemin de DB depuis la config
        indexer = ProjectIndexer(db_path=settings.VECTOR_DB_PATH)
        
        # Lancer l'indexation. C'est une opération longue, en production on la mettrait en tâche de fond.
        stats = indexer.index_project(project_path=request.path, project_id=request.project_id)
        
        return {
            "success": True,
            "message": f"Projet '{request.project_id}' indexé avec succès.",
            "stats": stats
        }
    except Exception as e:
        logger.error(f"Échec de l'indexation du projet '{request.project_id}': {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))