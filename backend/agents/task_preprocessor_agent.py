# Fichier: backend/agents/task_preprocessor_agent.py (NOUVEAU FICHIER)

import logging
import json
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

from backend.agents.base_agent import BaseAgent
from backend.models import AgentType, TaskInput
from backend.services.ai_service import AIService
from backend.services.vector_db import VectorDB
from backend.services.file_service import FileService

logger = logging.getLogger(__name__)

class TaskPreprocessorAgent(BaseAgent):
    """
    Agent qui analyse la requête brute de l'utilisateur et l'enrichit
    avec des métadonnées pour un routage intelligent.
    """
    type = AgentType.TASK_PREPROCESSOR

    def __init__(self, ai_service: AIService, vector_db: VectorDB, file_service: FileService):
        super().__init__(ai_service, vector_db, file_service)

    async def execute_task(self, task: TaskInput) -> dict:
        logger.info(f"🧠 TaskPreprocessor: Analyzing prompt: '{task.prompt[:80]}...'")
        self.is_busy = True
        
        try:
            prompt = ChatPromptTemplate.from_template("""
                Analyze the user's request and classify it. Extract key information into a structured JSON object.

                USER REQUEST: "{user_request}"

                ### Analysis Instructions:
                1.  **main_intent**: Classify the user's goal. Choose from: 'create_code', 'modify_code', 'analyze_project', 'generate_from_design', 'test_code', 'refactor_code', 'unknown'.
                2.  **target_path**: If a file or directory path is explicitly mentioned for analysis or modification, extract it cleanly. The path should start with 'home/', './', '/', or similar. If no path is mentioned, return null.
                3.  **estimated_complexity**: On a scale of 0.1 (trivial) to 1.0 (very complex), estimate the task difficulty.
                4.  **required_capabilities**: List skills an AI agent would need (e.g., 'react_native', 'figma_analysis', 'file_io', 'static_analysis').

                ### EXAMPLES:
                - User Request: "analyse moi ce projet : /home/user/my-app/" -> "target_path": "/home/user/my-app/"
                - User Request: "crée un bouton" -> "target_path": null

                ### JSON OUTPUT FORMAT:
                ```json
                {{
                  "main_intent": "...",
                  "target_path": "...",
                  "estimated_complexity": 0.0,
                  "required_capabilities": ["..."]
                }}
                ```
                Provide ONLY the JSON object as your response.
            """)
            
            llm = self.ai_service.get_model(provider="google") # Un modèle rapide est idéal ici
            chain = prompt | llm | JsonOutputParser()
            
            analysis_result = await chain.ainvoke({"user_request": task.prompt})

            # Le résultat de cet agent est une "tâche enrichie"
            enriched_data = {
                "type": "enriched_task_request",
                "original_prompt": task.prompt,
                "analysis": analysis_result
            }
            
            return {"success": True, "data": enriched_data}
            
        except Exception as e:
            logger.error(f"Error in TaskPreprocessorAgent: {e}", exc_info=True)
            return {"success": False, "error": str(e)}
        finally:
            self.is_busy = False