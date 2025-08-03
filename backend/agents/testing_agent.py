# Fichier: backend/agents/testing_agent.py (NOUVEAU FICHIER)

import logging
from pathlib import Path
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

class TestGenerationAgent(BaseAgent):
    """
    Agent spécialisé dans la génération de tests unitaires pour des composants.
    """
    type = AgentType.TESTING_AGENT # Ajouter ce type aux modèles
    capabilities: List[str] = ["test_generation", "jest", "react_testing_library"]

    def __init__(self, ai_service: AIService, vector_db: VectorDB, file_service: FileService):
        super().__init__(ai_service, vector_db, file_service)

    async def execute_task(self, task: TaskInput) -> dict:
        """
        Génère un fichier de test pour un composant donné.
        Le prompt de la tâche est le CHEMIN du fichier composant à tester.
        """
        component_path_str = task.prompt
        logger.info(f"🧪 TestGenerationAgent: Generating tests for component '{component_path_str}'...")
        self.is_busy = True

        try:
            component_path = Path(component_path_str)
            code_content_result = await self.file_service.read_file(component_path_str)
            if not code_content_result.get("success"):
                raise FileNotFoundError(f"Impossible de lire le composant à tester: {component_path_str}")
            
            code_to_test = code_content_result.get("content", "")

            prompt = ChatPromptTemplate.from_template("""
                You are an expert a software quality engineer specialized in testing React Native components with Jest and React Testing Library.
                Your task is to write a complete and effective test file for the given component.

                ### COMPONENT TO TEST:
                File Path: `{component_path}`
                Code:
                ```tsx
                {code}
                ```

                ### REQUIREMENTS:
                1.  **Frameworks**: Use Jest and React Testing Library.
                2.  **Coverage**: Write tests that cover the main functionalities:
                    - Render the component without crashing.
                    - Verify that all key visual elements are present (texts, images...).
                    - Simulate user interactions (press events on buttons) if any.
                    - Check prop handling.
                3.  **Best Practices**: Use `getByText`, `getByTestId`, etc. Follow standard test structure with `describe` and `it` blocks.
                4.  **File Naming**: The test file should be named `ComponentName.test.tsx`.

                ### YOUR TASK:
                Generate a single JSON object containing the full code for the test file.

                ### JSON RESPONSE FORMAT:
                ```json
                {{
                  "test_file_path": "path/to/ComponentName.test.tsx",
                  "test_file_content": "import React from 'react';\\nimport {{ render, screen }} from '@testing-library/react-native';\\n// ... full test code ..."
                }}
                ```
                Now, generate the JSON response with the test file code.
            """)
            
            llm = self.ai_service.get_model(provider=settings.CODER_PROVIDER) # Un modèle de code est bon pour les tests
            chain = prompt | llm | JsonOutputParser()
            
            test_file_data = await chain.ainvoke({
                "component_path": component_path_str,
                "code": code_to_test
            })

            # Créer un plan pour écrire le fichier de test
            plan = [{
                "action": "write_file",
                "parameters": {
                    "path": test_file_data["test_file_path"],
                    "content": test_file_data["test_file_content"]
                }
            }]
            
            logger.info(f"✅ Test file generated for '{component_path_str}'.")
            return {"success": True, "data": {"plan": plan, "message": f"Plan de test créé pour {component_path.name}"}}

        except Exception as e:
            logger.error(f"Error in TestGenerationAgent for file '{component_path_str}': {e}", exc_info=True)
            return {"success": False, "error": str(e)}
        finally:
            self.is_busy = False