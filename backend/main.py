# Fichier: backend/main.py (CORRIGÉ)

import asyncio
import logging
from typing import Dict, Any, List
from pathlib import Path

# --- Charger le .env AVANT TOUT ---
from dotenv import load_dotenv
load_dotenv()

# --- Imports Standardisés ---
from fastapi import FastAPI, APIRouter, HTTPException
from fastapi.middleware.cors import CORSMiddleware

# Importer les services depuis le package __init__.py pour éviter les imports circulaires
from backend.services import file_service, account_manager,ai_service, vector_db, performance_service
from backend.services.orchestrator import IntelligentOrchestrator
from backend.services.context_manager import context_manager 
# Importer les modèles
from backend.models import AgentType, TaskInput, SystemConfig, FileContent, FilePath, FileList, TaskStatus
# Importer la configuration
from backend.config import settings
# Importer les routeurs supplémentaires
from backend.api import project_management

# Importer l'indexeur pour l'endpoint /projects/list
from scripts.project_indexer import ProjectIndexer

# --- Configuration du Logging ---
logging.basicConfig(level=settings.LOG_LEVEL, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

orchestrator_service = IntelligentOrchestrator()

logger.info("Instance de l'IntelligentOrchestrator créée.")
# Créer l'instance de l'orchestrateur

# --- Initialisation de l'Application FastAPI ---
app = FastAPI(title="AI Dev Framework Backend", version="1.0.0")

# --- Configuration CORS ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Tâches de Démarrage ---
@app.on_event("startup")
async def startup_event():
    logger.info("Démarrage du processus de l'orchestrateur...")
    asyncio.create_task(orchestrator_service.process_tasks())

# --- Définition du Routeur Principal ---
api_router = APIRouter(prefix="/api/v1")

# --- Endpoints ---

@api_router.post("/ai/chat", summary="Envoyer un message à l'IA")
async def ai_chat(task_input: TaskInput):
    logger.info(f"Requête de chat reçue: {task_input.prompt}")
    try:
        # NOUVEL APPEL : On lance le processus de traitement intelligent
        await orchestrator_service.handle_new_request(
            title=f"Chat: {task_input.prompt[:50]}...",
            description=task_input.prompt,
            project_id=task_input.project_id,
            priority=3 # On peut définir une priorité par défaut ici
        )
        return {"message": "Tâche reçue et en cours d'analyse."}
        return {"message": "Tâche reçue et en cours d'analyse."}
    except Exception as e:
        logger.error(f"Erreur dans l'endpoint de chat: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@api_router.post("/tasks/{task_id}/approve", summary="Approuver et lancer l'exécution d'un plan")
async def approve_task_plan(task_id: str):
    logger.info(f"Requête d'approbation reçue pour la tâche {task_id}")
    try:
        await orchestrator_service.approve_and_execute_plan(task_id)
        return {"message": f"L'exécution du plan pour la tâche {task_id} a commencé."}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Erreur lors de l'approbation de la tâche {task_id}: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
@api_router.get("/status", summary="Obtenir le statut global du système")
async def get_system_status():
    return orchestrator_service.get_status()

@api_router.get("/config", response_model=SystemConfig)
def get_system_config():
    return SystemConfig(
        model_provider=settings.ARCHITECT_PROVIDER,
        openai_api_key_set=False,
        anthropic_api_key_set=bool(settings.ANTHROPIC_API_KEYS),
    )

@api_router.post("/system/learn", summary="Déclencher manuellement le processus d'apprentissage")
async def trigger_learning_process():
    logger.info("Requête de déclenchement de l'apprentissage reçue.")
    task_id = orchestrator_service.add_task(
        title="Cycle d'auto-amélioration du système",
        description="Analyser les performances récentes et générer de nouvelles règles d'optimisation.",
        project_id="system", # Tâche système, pas liée à un projet client
        priority=0, # Priorité maximale
        task_type_override=AgentType.LEARNING_AGENT
    )
    return {"message": "Processus d'apprentissage lancé.", "task_id": task_id}


@api_router.get("/files/list", response_model=FileList)
async def list_files(path: str = "."):
    result = await file_service.list_directory(path)
    if not result.get("success"):
        raise HTTPException(status_code=404, detail=result.get("error"))
    return FileList(files=result.get("files", []))

@api_router.post("/files/read", response_model=FileContent)
async def read_file_endpoint(data: FilePath):
    result = await file_service.read_file(data.path)
    if not result.get("success"):
        raise HTTPException(status_code=404, detail=result.get("error"))
    return FileContent(path=data.path, content=result.get("content", ""))

@api_router.post("/files/write")
async def write_file_endpoint(file_content: FileContent):
    result = await file_service.write_file(file_content.path, file_content.content)
    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("error"))
    return {"message": f"File '{file_content.path}' written successfully"}

@api_router.delete("/files/delete")
async def delete_file_endpoint(data: FilePath):
    result = await file_service.delete_path(data.path)
    if not result.get("success"):
        raise HTTPException(status_code=404, detail=result.get("error"))
    return {"message": f"File '{data.path}' deleted successfully"}

@api_router.get("/logs", summary="Récupérer les logs système")
async def get_system_logs():
    log_file_path = Path(settings.LOGS_PATH) / "ai_agents.log"
    if not log_file_path.exists():
        return {"logs": ["Log file not found."]}
    try:
        with open(log_file_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
            return {"logs": lines[-100:]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Could not read log file: {e}")


@api_router.post("/tasks/{task_id}/cancel", summary="Annuler une tâche programmée")
async def cancel_task(task_id: str):
    logger.info(f"Requête d'annulation reçue pour la tâche {task_id}")
    success = orchestrator_service.cancel_scheduled_task(task_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"Impossible d'annuler la tâche {task_id}. Elle n'est peut-être plus en attente.")
    return {"message": f"Tâche {task_id} annulée avec succès."}

@api_router.get("/projects/list", summary="Lister les projets indexés")
async def list_indexed_projects():
    try:
        indexer = ProjectIndexer(db_path=settings.VECTOR_DB_PATH)
        projects = indexer.list_projects()
        return {"projects": projects}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error listing projects: {e}")

@api_router.get("/accounts/list", summary="Lister les comptes API")
async def list_api_accounts():
    accounts_list = []
    for service, keys_deque in account_manager.keys.items():
        if keys_deque:
            accounts_list.append({
                "id": service,
                "name": f"Compte {service.capitalize()}",
                "provider": service,
                "status": "active",
                "apiKey": f"***{keys_deque[0][-4:]}",
                "model": "Modèle par défaut",
                "usage": {"current": 0, "limit": 100000},
                "autoRotation": True,
                "priority": 1
            })
    return {"accounts": accounts_list}

# --- Inclusion des Routeurs ---
app.include_router(api_router)
app.include_router(project_management.router, prefix="/api/v1") # Ce routeur a déjà le préfixe "/projects"

# --- Démarrage du Serveur ---
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host=settings.BACKEND_HOST, port=settings.BACKEND_PORT, reload=True)