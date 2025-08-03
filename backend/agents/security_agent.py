# Fichier: backend/agents/security_agent.py (NOUVEAU FICHIER)

import logging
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

class SecurityAgent(BaseAgent):
    """
    Agent spécialisé dans l'audit de sécurité du code.
    Il recherche les vulnérabilités communes (OWASP Top 10) et les mauvaises pratiques.
    """
    type = AgentType.SECURITY_AGENT
    capabilities: List[str] = ["security_analysis", "vulnerability_detection", "owasp"]

    def __init__(self, ai_service: AIService, vector_db: VectorDB, file_service: FileService):
        super().__init__(ai_service, vector_db, file_service)

    async def execute_task(self, task: TaskInput) -> dict:
        """
        Analyse un fichier de code pour les failles de sécurité.
        Le prompt de la tâche est le CHEMIN du fichier à analyser.
        """
        file_path = task.prompt
        logger.info(f"🛡️ SecurityAgent: Auditing code in file '{file_path}'...")
        self.is_busy = True

        try:
            code_content_result = await self.file_service.read_file(file_path)
            if not code_content_result.get("success"):
                raise FileNotFoundError(f"Impossible de lire le fichier pour l'audit de sécurité: {file_path}")
            
            code_to_analyze = code_content_result.get("content", "")

            prompt = ChatPromptTemplate.from_template("""
                You are a senior cybersecurity engineer. Your task is to perform a security audit on the provided source code.

                ### FILE TO AUDIT: `{file_path}`
                
                ### CODE:
                ```tsx
                {code}
                ```

                ### ANALYSIS INSTRUCTIONS:
                Analyze the code for common security vulnerabilities, including but not limited to:
                1.  **Injection**: SQL Injection, NoSQL Injection, etc.
                2.  **Cross-Site Scripting (XSS)**: Are inputs properly sanitized before being rendered?
                3.  **Insecure Deserialization**.
                4.  **Sensitive Data Exposure**: Are API keys, passwords, or other secrets hardcoded?
                5.  **Component-Specific Vulnerabilities**: (e.g., use of `dangerouslySetInnerHTML` in React).

                ### YOUR TASK:
                Provide a structured security report in JSON format.
                - If no vulnerabilities are found, return an empty `vulnerabilities` list and a `security_score` of 100.
                - If vulnerabilities are found, list each one with its severity and a clear recommendation.

                ### JSON RESPONSE FORMAT:
                ```json
                {{
                  "security_score": 75,
                  "vulnerabilities": [
                    {{
                      "line": 25,
                      "severity": "High",
                      "type": "Cross-Site Scripting (XSS)",
                      "description": "The component uses 'dangerouslySetInnerHTML' with a prop that is not sanitized.",
                      "recommendation": "Avoid 'dangerouslySetInnerHTML'. If necessary, use a library like DOMPurify to sanitize the HTML content before rendering."
                    }},
                    {{
                      "line": 42,
                      "severity": "Medium",
                      "type": "Hardcoded Secret",
                      "description": "An API key is hardcoded directly in the component.",
                      "recommendation": "Move the API key to environment variables (e.g., .env.local) and access it via `process.env.NEXT_PUBLIC_API_KEY`."
                    }}
                  ]
                }}
                ```
                Now, provide your security audit for the given file.
            """)
            
            llm = self.ai_service.get_model(provider=settings.SECURITY_PROVIDER)
            chain = prompt | llm | JsonOutputParser()
            
            audit_result = await chain.ainvoke({"file_path": file_path, "code": code_to_analyze})

            logger.info(f"✅ Security audit for '{file_path}' complete. Score: {audit_result.get('security_score')}")
            
            # Pour l'instant, nous retournons juste le rapport.
            # L'étape suivante serait de générer un plan de correction.
            return {"success": True, "data": audit_result}

        except Exception as e:
            logger.error(f"Error in SecurityAgent for file '{file_path}': {e}", exc_info=True)
            return {"success": False, "error": str(e)}
        finally:
            self.is_busy = False