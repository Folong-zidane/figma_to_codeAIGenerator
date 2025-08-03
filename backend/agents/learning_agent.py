# Fichier: backend/agents/learning_agent.py (NOUVEAU FICHIER)

import logging
import json
from pathlib import Path

from backend.agents.base_agent import BaseAgent
from backend.models import AgentType, TaskInput
from backend.services.ai_service import AIService
from backend.services.vector_db import VectorDB
from backend.services.file_service import FileService
from backend.services.performance_service import performance_service # Le service qui stocke les perfs

logger = logging.getLogger(__name__)

class LearningAgent(BaseAgent):
    """
    Agent qui analyse les performances passées pour générer des règles
    d'amélioration pour les autres agents, notamment l'Architecte.
    """
    type = AgentType.LEARNING_AGENT
    RULES_FILE_PATH = Path("data/prompt_enhancements.txt")

    def __init__(self, ai_service: AIService, vector_db: VectorDB, file_service: FileService):
        super().__init__(ai_service, vector_db, file_service)
        self.RULES_FILE_PATH.parent.mkdir(parents=True, exist_ok=True)

    async def execute_task(self, task: TaskInput) -> dict:
        """Analyse les logs de performance et met à jour le fichier de règles."""
        logger.info("🧠 LearningAgent: Analyzing past performance to generate new rules...")
        self.is_busy = True
        try:
            # Utiliser le service pour obtenir les données de performance
            performance_data = performance_service.performance_data
            if not performance_data or not performance_data.get("agents"):
                return {"success": True, "data": {"message": "Pas assez de données de performance pour apprendre."}}

            prompt = f"""
            You are a senior AI engineering coach. Your role is to analyze a JSON log of agent performances on various tasks. From this log, extract key learnings and formulate them as concise, actionable rules for the AI Architect to improve its future plans.

            ## AGENT PERFORMANCE LOG (JSON format):
            {json.dumps(performance_data, indent=2)}

            ## YOUR TASK:
            1.  Identify task patterns with low success_rate (< 0.6). What kind of tasks are failing?
            2.  Identify task patterns with high avg_time. What is taking too long?
            3.  Based on these patterns, generate a list of 3 to 5 clear, imperative rules for the AI Architect. These rules will be added to its system prompt to prevent future mistakes.
            4.  Focus on improving plan quality, accuracy, and adherence to best practices.

            ## EXAMPLE RULE OUTPUT (Just the rules, one per line, starting with '-'):
            - Always create a parent directory with 'create_directory' before using 'write_file' inside it.
            - For React components, always include 'import React from "react";'.
            - When modifying a file, provide more context in the 'instructions' to the Coder agent.

            Now, generate the new set of rules based on the provided performance log.
            """

            llm = self.ai_service.get_model(provider="google")
            new_rules_text = await llm.ainvoke(prompt)
            
            self.RULES_FILE_PATH.write_text(new_rules_text.content, encoding='utf-8')
            logger.info(f"✅ Nouvelles règles d'amélioration générées et sauvegardées dans {self.RULES_FILE_PATH}")
            
            return {"success": True, "data": {"new_rules": new_rules_text.content.split('\n')}}

        except Exception as e:
            logger.error(f"Error in LearningAgent: {e}", exc_info=True)
            return {"success": False, "error": str(e)}
        finally:
            self.is_busy = False