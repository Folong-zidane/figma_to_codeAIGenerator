# Fichier: backend/agents/coder.py (VERSION MISE À JOUR)

import logging
from backend.agents.base_agent import BaseAgent
from backend.models import AgentType, TaskInput
from backend.services.ai_service import AIService
from backend.services.vector_db import VectorDB
from backend.services.file_service import FileService
from backend.config import settings

logger = logging.getLogger(__name__)

class CoderAgent(BaseAgent):
    type = AgentType.CODER

    def __init__(self, ai_service: AIService, vector_db: VectorDB, file_service: FileService):
        super().__init__(ai_service, vector_db, file_service)

    async def generate_new_code(self, instructions: str) -> str:
        """Génère du code à partir de zéro."""
        logger.info(f"CoderAgent: Génération de nouveau code pour : '{instructions}'")
        prompt = f"""
        Role: Tu es un développeur expert.
        Tâche: {instructions}
        Génère le code complet et fonctionnel pour cette tâche. Ne réponds qu'avec le bloc de code, sans aucune explication ou formatage supplémentaire.
        """
        llm = self.ai_service.get_model(provider=settings.CODER_PROVIDER)
        response = await llm.ainvoke(prompt)
        return response.content

    async def modify_existing_code(self, file_path: str, instructions: str) -> str:
        """
        Lit un fichier existant, demande à l'IA de le modifier selon les instructions,
        et retourne le NOUVEAU contenu complet du fichier.
        """
        logger.info(f"CoderAgent: Modification de '{file_path}' avec les instructions : '{instructions}'")
        
        # Utiliser le service de fichiers pour lire le contenu actuel
        read_result = await self.file_service.read_file(file_path)
        if not read_result.get("success"):
            raise FileNotFoundError(f"Impossible de lire le fichier à modifier : {file_path}. Erreur : {read_result.get('error')}")
        
        current_content = read_result.get("content", "")

        prompt = f"""
        Role: Tu es un développeur expert chargé de refactoriser du code.
        
        Fichier à modifier: `{file_path}`
        
        Contenu actuel du fichier:
        ```
        {current_content}
        ```

        Instructions de modification: "{instructions}"

        Tâche: Réécris l'intégralité du fichier en appliquant les modifications demandées. Assure-toi que le code reste cohérent et fonctionnel.
        Ta réponse doit être le contenu COMPLET et FINAL du fichier, et rien d'autre. Ne rajoute pas de texte explicatif, de phrases d'introduction ou de conclusion.
        """
        
        llm = self.ai_service.get_model(provider=settings.CODER_PROVIDER)
        response = await llm.ainvoke(prompt)
        return response.content
    
    async def execute_task(self, task: TaskInput) -> dict:
        """
        Méthode principale de l'agent. Dépréciée en faveur d'appels plus spécifiques
        comme generate_new_code ou modify_existing_code.
        """
        logger.warning("execute_task sur CoderAgent a été appelé directement, ce qui est déprécié.")
        code = await self.generate_new_code(task.prompt)
        return {"success": True, "data": code}