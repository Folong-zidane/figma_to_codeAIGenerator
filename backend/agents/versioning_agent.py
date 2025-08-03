# Fichier: backend/agents/versioning_agent.py (NOUVEAU FICHIER)

import json
import logging

from pathlib import Path
from typing import List
from backend.agents.base_agent import BaseAgent
from backend.models import AgentType, TaskInput
from backend.services.ai_service import AIService
from backend.services.vector_db import VectorDB
from backend.services.file_service import FileService

logger = logging.getLogger(__name__)

class VersioningAgent(BaseAgent):
    """
    Agent spécialisé dans l'interaction avec Git pour versionner le code.
    """
    type = AgentType.VERSIONING_AGENT # Ajouter ce type aux modèles
    capabilities: List[str] = ["git_commit", "git_init", "version_control"]

    def __init__(self, ai_service: AIService, vector_db: VectorDB, file_service: FileService):
        super().__init__(ai_service, vector_db, file_service)

    async def execute_task(self, task: TaskInput) -> dict:
        """
        Le prompt de la tâche sera un JSON décrivant l'action à effectuer.
        Ex: {"action": "commit", "message": "feat: Add login screen", "project_path": "..."}
        """
        logger.info(f"💾 VersioningAgent: Executing task...")
        self.is_busy = True
        
        try:
            params = json.loads(task.prompt)
            action = params.get("action")
            project_path = params.get("project_path")

            if not project_path or not Path(project_path).is_dir():
                 raise ValueError(f"Chemin de projet invalide ou manquant: {project_path}")

            if action == "commit":
                commit_message = params.get("message", "feat: AI-generated changes")
                
                # Séquence de commandes Git
                await self.file_service.execute_command("git init", project_path)
                await self.file_service.execute_command("git add .", project_path)
                # Utiliser des guillemets pour gérer les messages de commit multi-lignes
                commit_result = await self.file_service.execute_command(f'git commit -m "{commit_message}"', project_path)
                
                if "nothing to commit" in commit_result.get("stdout", ""):
                    return {"success": True, "data": {"message": "Aucun changement à commiter."}}
                elif commit_result.get("return_code") != 0:
                     raise Exception(f"Erreur Git: {commit_result.get('stderr')}")
                
                logger.info(f"✅ Commit créé avec succès dans le projet {project_path}")
                return {"success": True, "data": {"message": "Commit créé avec succès.", "details": commit_result.get("stdout")}}
            
            else:
                return {"success": False, "error": f"Action Git non supportée: {action}"}

        except Exception as e:
            logger.error(f"Error in VersioningAgent: {e}", exc_info=True)
            return {"success": False, "error": str(e)}
        finally:
            self.is_busy = False