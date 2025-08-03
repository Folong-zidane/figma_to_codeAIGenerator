# Fichier: backend/agents/quality.py (CORRIGÉ)
from backend.agents.base_agent import BaseAgent
from backend.models import AgentType, TaskInput
from backend.services.ai_service import AIService
from backend.services.vector_db import VectorDB
from backend.services.file_service import FileService
class QualityAgent(BaseAgent):
    type = AgentType.QUALITY

    def __init__(self, ai_service: AIService, vector_db: VectorDB, file_service: FileService):
        super().__init__(ai_service, vector_db, file_service)

    async def execute_task(self, task: TaskInput) -> dict:
        self.is_busy = True
        try:
            prompt = f"""
            Role: Tu es un expert en qualité logicielle et sécurité.
            Tâche: "{task.prompt}"  # CORRECTION ICI: Utiliser task.prompt
            Analyse le code fourni et retourne un rapport JSON avec un score et des suggestions.
            """
            llm = self.ai_service.get_model(provider="google")
            response = await llm.ainvoke(prompt)
            return {"success": True, "data": response.content}
        finally:
            self.is_busy = False