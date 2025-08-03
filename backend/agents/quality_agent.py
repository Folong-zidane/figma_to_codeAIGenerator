# Fichier: backend/agents/quality_agent.py (VERSION AMÉLIORÉE)

import logging
import json
from typing import List
from backend.agents.base_agent import BaseAgent
from backend.models import AgentType, TaskInput
from backend.services.ai_service import AIService
from backend.services.vector_db import VectorDB
from backend.services.file_service import FileService
from backend.config import settings
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

logger = logging.getLogger(__name__)

class QualityAgent(BaseAgent):
    """
    Agent spécialisé dans l'analyse de la qualité du code, la détection
    des "code smells", et la proposition de refactoring.
    """
    type = AgentType.QUALITY
    capabilities: List[str] = ["code_review", "refactoring_suggestion", "best_practices_analysis"]

    def __init__(self, ai_service: AIService, vector_db: VectorDB, file_service: FileService):
        super().__init__(ai_service, vector_db, file_service)

    async def execute_task(self, task: TaskInput) -> dict:
        """
        Analyse un fichier de code et retourne un rapport de qualité JSON.
        Le prompt de la tâche doit être le CHEMIN du fichier à analyser.
        """
        file_path = task.prompt
        logger.info(f"🔍 QualityAgent: Analyzing code quality for file '{file_path}'...")
        self.is_busy = True

        try:
            code_content_result = await self.file_service.read_file(file_path)
            if not code_content_result.get("success"):
                raise FileNotFoundError(f"Impossible de lire le fichier pour l'analyse: {file_path}")
            
            code_to_analyze = code_content_result.get("content", "")

            prompt = ChatPromptTemplate.from_template("""
                You are a Staff Software Engineer at Google, known for your meticulous and constructive code reviews.
                Your task is to analyze the provided code and generate a refactoring plan if necessary.

                ### FILE TO REVIEW: `{file_path}`

                ### CODE:
                ```tsx
                {code}
                ```

                ### INSTRUCTIONS:
                1.  **Analyze against Standards**: Evaluate the code based on the Airbnb JavaScript Style Guide and general SOLID/DRY principles.
                2.  **Identify Issues**: Look for "code smells", potential bugs, performance issues, or readability problems.
                3.  **Generate a Refactoring Plan**: If you find issues, create a JSON object containing a `plan` with `modify_file` actions. Each action's `instructions` must be a clear, specific directive for a Coder Agent (e.g., "Extract the inline style object into a constant named 'containerStyle'").
                4.  **No Issues?**: If the code is perfect, return a JSON object with an empty `plan` array and a `message` saying "Code quality is excellent."

                ### JSON RESPONSE FORMAT:
                ```json
                {{
                  "plan": [
                    {{
                      "action": "modify_file",
                      "parameters": {{
                        "path": "{file_path}",
                        "instructions": "Refactor the `useEffect` hook at line 25 to include `props.userId` in its dependency array to prevent stale state."
                      }}
                    }}
                  ],
                  "message": "Found 1 critical issue to refactor."
                }}
                ```
                Now, provide your expert code review as a JSON plan.
            """)
            
            llm = self.ai_service.get_model(provider=settings.QUALITY_PROVIDER)
            chain = prompt | llm | JsonOutputParser()
            review_result = await chain.ainvoke({"file_path": file_path, "code": code_to_analyze})

            logger.info(f"✅ Code review for '{file_path}' complete.")
            return {"success": True, "data": review_result}

        except Exception as e:
            logger.error(f"Error in QualityAgent for file '{file_path}': {e}", exc_info=True)
            return {"success": False, "error": str(e)}
        finally:
            self.is_busy = False