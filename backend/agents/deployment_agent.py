# Fichier: backend/agents/deployment_agent.py (NOUVEAU FICHIER)

import logging
import json
from pathlib import Path
from typing import List
from backend.agents.base_agent import BaseAgent
from backend.models import AgentType, TaskInput
from backend.services.ai_service import AIService
from backend.services.vector_db import VectorDB
from backend.services.file_service import FileService

logger = logging.getLogger(__name__)

class DeploymentAgent(BaseAgent):
    """
    Agent spécialisé dans le déploiement de projets.
    Il peut exécuter des builds, pousser sur des dépôts Git, etc.
    """
    type = AgentType.DEPLOYMENT_AGENT
    capabilities: List[str] = ["deployment", "git_push", "ci_cd_trigger"]

    def __init__(self, ai_service: AIService, vector_db: VectorDB, file_service: FileService):
        super().__init__(ai_service, vector_db, file_service)

    async def execute_task(self, task: TaskInput) -> dict:
        """
        Le prompt de la tâche sera un JSON décrivant l'action de déploiement.
        Ex: {"action": "push_to_git", "branch": "main", "remote": "origin", "project_path": "..."}
        """
        logger.info(f"🚀 DeploymentAgent: Executing deployment task...")
        self.is_busy = True
        
        try:
            params = json.loads(task.prompt)
            action = params.get("action")
            project_path = params.get("project_path")

            if not project_path or not Path(project_path).is_dir():
                 raise ValueError(f"Chemin de projet invalide ou manquant: {project_path}")

            if action == "push_to_git":
                branch = params.get("branch", "main")
                remote = params.get("remote", "origin")
                
                # S'assurer que le dépôt a une remote configurée
                remote_check = await self.file_service.execute_command("git remote -v", project_path)
                if remote not in remote_check.get("stdout", ""):
                    # Note : Dans un vrai scénario, on pourrait demander à un autre agent d'ajouter la remote.
                    # Ici, on lève une erreur pour l'utilisateur.
                    return {
                        "success": False, 
                        "error": f"Le remote '{remote}' n'est pas configuré pour ce projet. Veuillez l'ajouter manuellement."
                    }

                # Pousser vers le dépôt distant
                logger.info(f"Pushing to {remote}/{branch} for project {project_path}")
                push_result = await self.file_service.execute_command(f"git push {remote} {branch}", project_path)
                
                if push_result.get("return_code") != 0:
                     raise Exception(f"Erreur Git lors du push: {push_result.get('stderr')}")
                
                logger.info(f"✅ Code poussé avec succès vers {remote}/{branch}")
                return {"success": True, "data": {"message": f"Code poussé avec succès vers {remote}/{branch}."}}
            
            else:
                return {"success": False, "error": f"Action de déploiement non supportée: {action}"}

        except Exception as e:
            logger.error(f"Error in DeploymentAgent: {e}", exc_info=True)
            return {"success": False, "error": str(e)}
        finally:
            self.is_busy = False