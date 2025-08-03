# Fichier: backend/agents/documentation_agent.py (NOUVEAU FICHIER)

import logging
from pathlib import Path
from typing import List
from backend.agents.base_agent import BaseAgent
from backend.models import AgentType, TaskInput
from backend.services.ai_service import AIService
from backend.services.vector_db import VectorDB
from backend.services.file_service import FileService
from backend.config import settings

logger = logging.getLogger(__name__)

class DocumentationAgent(BaseAgent):
    """
    Agent spécialisé dans la génération de documentation technique,
    comme des README pour les composants.
    """
    type = AgentType.DOCUMENTATION_AGENT # Ajouter ce type aux modèles
    capabilities: List[str] = ["documentation_generation", "markdown"]

    def __init__(self, ai_service: AIService, vector_db: VectorDB, file_service: FileService):
        super().__init__(ai_service, vector_db, file_service)

    async def execute_task(self, task: TaskInput) -> dict:
        """
        Génère un README pour un composant.
        Le prompt est le chemin du fichier du composant.
        """
        component_path_str = task.prompt
        logger.info(f"✍️ DocumentationAgent: Generating README for '{component_path_str}'...")
        self.is_busy = True

        try:
            code_content_result = await self.file_service.read_file(component_path_str)
            if not code_content_result.get("success"):
                raise FileNotFoundError(f"Impossible de lire le composant pour générer la doc: {component_path_str}")
            
            code_to_doc = code_content_result.get("content", "")

            # Utilisons un LLM pour générer le contenu du README
            prompt = f"""
            You are a technical writer. Your task is to generate a clean and informative README.md file for the following React component.

            COMPONENT CODE:
            ```tsx
            {code_to_doc}
            ```

            Based on the code, generate the content for a README.md file that includes:
            1.  A short description of the component.
            2.  A "Props" section detailing the component's props (name, type, description).
            3.  A "Usage" section with a simple example of how to use the component.

            Respond with ONLY the Markdown content. Do not include the filename or any other text.
            """
            
            llm = self.ai_service.get_model(provider="google")
            readme_content = await llm.ainvoke(prompt)
            
            # Créer le plan pour écrire le fichier README
            component_path = Path(component_path_str)
            readme_path = str(component_path.with_name(f"{component_path.stem}.md"))

            plan = [{
                "action": "write_file",
                "parameters": {"path": readme_path, "content": readme_content.content}
            }]
            
            logger.info(f"✅ README content generated for '{component_path_str}'.")
            return {"success": True, "data": {"plan": plan, "message": f"Plan de documentation créé pour {component_path.name}"}}

        except Exception as e:
            logger.error(f"Error in DocumentationAgent for file '{component_path_str}': {e}", exc_info=True)
            return {"success": False, "error": str(e)}
        finally:
            self.is_busy = False