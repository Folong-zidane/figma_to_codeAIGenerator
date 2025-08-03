# Fichier: backend/agents/architect.py (VERSION DÉFINITIVE, COMPLÈTE ET CORRIGÉE)

import logging
import json
import re
import asyncio  # NOUVEAU : Importer asyncio pour la gestion du timeout
from pathlib import Path
from typing import List, Any

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.exceptions import OutputParserException
from backend.agents.base_agent import BaseAgent
from backend.models import TaskInput, AgentType
from backend.services.ai_service import AIService
from backend.services.vector_db import VectorDB
from backend.services.file_service import FileService
from backend.config import settings

logger = logging.getLogger(__name__)

class RelaxedJsonOutputParser(JsonOutputParser):
    """
    Un parser JSON robuste qui nettoie la sortie du LLM avant de la parser.
    """
    def parse(self, text: str) -> Any:
        match = re.search(r"```(?:json)?\s*({.*})\s*```", text, re.DOTALL)
        if match:
            text = match.group(1)
        
        text = re.sub(r"//.*", "", text)
        text = re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)
        text = re.sub(r",\s*([}\]])", r"\1", text)
        
        try:
            return super().parse(text.strip())
        except Exception as e:
            logger.error(f"Failed to parse JSON after cleaning: {text[:500]}...")
            raise OutputParserException(f"Failed to parse JSON: {e}", llm_output=text)

class ArchitectAgent(BaseAgent):
    type = AgentType.ARCHITECT
    capabilities: List[str] = ["plan_generation", "code_analysis", "component_design", "file_modification"]
    LLM_TIMEOUT_SECONDS = 10.0  # 3 minutes pour laisser le temps au modèle local

    def __init__(self, ai_service: AIService, vector_db: VectorDB, file_service: FileService):
        super().__init__(ai_service, vector_db, file_service)

    def _get_learning_rules(self) -> str:
        """Charge les règles d'amélioration continue."""
        rules_path = Path("data/prompt_enhancements.txt")
        if rules_path.exists() and rules_path.stat().st_size > 0:
            rules = rules_path.read_text(encoding='utf-8').strip()
            logger.info("Application des règles d'apprentissage au prompt.")
            return rules
        return "No specific learning rules found yet. Follow general best practices."

    async def execute_task(self, task: TaskInput) -> dict:
        """Point d'entrée principal qui route vers la bonne méthode de planification."""
        logger.info(f"🤖 Architect Agent: Analyzing request for project '{task.project_id}'.")
        try:
            prompt_data = json.loads(task.prompt)
            if not isinstance(prompt_data, dict):
                raise ValueError("Le prompt de l'architecte doit être un objet JSON.")

            if prompt_data.get("type") == "design_analysis":
                return await self._plan_from_design(prompt_data, task.project_id)
            else:
                return await self._plan_from_text(task)
        except json.JSONDecodeError:
            return await self._plan_from_text(task)
        except Exception as e:
            logger.error(f"Erreur inattendue dans ArchitectAgent.execute_task: {e}", exc_info=True)
            return {"success": False, "error": f"Erreur interne de l'architecte: {e}"}

    async def _plan_from_text(self, task: TaskInput) -> dict:
        """Génère un plan basé sur un simple prompt textuel."""
        logger.info("Planning from a simple text prompt...")
        learning_rules = self._get_learning_rules()
        
        prompt_template = """
You are a JSON-generating AI. Generate ONLY valid JSON without any comments or explanations.

### LEARNING RULES:
{learning_rules}

### USER REQUEST:
"{user_request}"

### TASK:
Generate a JSON plan with actions. Available actions: create_directory, write_file, modify_file.

### RESPONSE FORMAT:
{{
  "plan": [
    {{
      "action": "create_directory",
      "parameters": {{ "path": "path/to/directory" }}
    }},
    {{
      "action": "write_file",
      "parameters": {{
        "path": "path/to/file.ext",
        "content": "file content here"
      }}
    }}
  ]
}}

IMPORTANT: Return ONLY the JSON object. No markdown, no comments, no explanations.
"""
    async def _plan_from_design(self, design_data: dict, project_id: str) -> dict:
        """Génère un plan basé sur une structure de design Figma avec un logging de débogage détaillé."""
        page_data = design_data.get('page_data', {})
        page_name = page_data.get('page_name', 'UnnamedPage')
        logger.info(f"Planification de la génération de code pour la page : '{page_name}'")

        # NOUVEAU : Créer un nom de fichier sûr pour les logs
        safe_page_name = re.sub(r'[^\w-]', '_', page_name)
        
        # NOUVEAU : Créer le répertoire de débogage s'il n'existe pas
        debug_dir = Path("debug_logs")
        debug_dir.mkdir(parents=True, exist_ok=True)

        # NOUVEAU : ÉTAPE 1 - Enregistrer le JSON d'entrée que l'agent reçoit
        try:
            input_log_path = debug_dir / f"architect_input_{safe_page_name}.json"
            with open(input_log_path, "w", encoding="utf-8") as f:
                json.dump(design_data, f, indent=2)
            logger.info(f"✅ Input data for '{page_name}' saved to: {input_log_path}")
        except Exception as e:
            logger.error(f"Could not save debug input file: {e}")

        # Le reste du code est le même, mais nous allons aussi sauvegarder le prompt final
        project_context = design_data.get("project_context", {})
        project_base_path = project_context.get("project_path", f"projects/{project_id}")
        
        prompt_template = """
        You are an elite React Native developer. Your task is to generate a JSON plan to create a component file based on a Figma design blueprint.

        ### DESIGN BLUEPRINT for page "{page_name}":
        ```json
        {structure}
        ```

        ### AVAILABLE ASSETS:
        ```json
        {assets}
        ```

        ### YOUR TASK:
        1.  **Generate Full TSX Code**: Write the ENTIRE, complete, production-ready React Native component code. Use Tailwind CSS classNames for styling. Use the `Image` component for all images. The generated code MUST be a single, JSON-escaped string.
        2.  **Create JSON Plan**: Generate a JSON object with a SINGLE `write_file` action in a `plan` array.
        3.  **Inject Code into Plan**: The `content` parameter of the `write_file` action MUST contain the complete and properly escaped TSX code you generated.

        ### RESPONSE FORMAT (RAW JSON ONLY - NO MARKDOWN, NO COMMENTS):
        {{
          "plan": [
            {{
              "action": "write_file",
              "parameters": {{
                "path": "{project_path}/app/screens/{component_name}.tsx",
                "content": "import React from 'react';\\nimport {{ View, Text, Image, TouchableOpacity }} from 'react-native';\\n\\nconst {component_name} = () => {{\\n  return (\\n    <View className=\\"flex-1\\">\\n      {{/* ... full code based on blueprint ... */}}\\n    </View>\\n  );\\n}};\\n\\nexport default {component_name};"
              }}
            }}
          ]
        }}
        """

        prompt = ChatPromptTemplate.from_template(prompt_template)
        llm = self.ai_service.get_model(provider=settings.ARCHITECT_PROVIDER)
        chain = prompt | llm | RelaxedJsonOutputParser()

        component_name = "".join(word.capitalize() for word in re.split(r'[\s/&()]+', page_name) if word) or "GeneratedComponent"

        # NOUVEAU : ÉTAPE 2 - Préparer et enregistrer le prompt final envoyé au LLM
        try:
            final_prompt_vars = {
                "project_path": project_base_path,
                "page_name": page_name,
                "component_name": component_name,
                "structure": json.dumps(page_data.get("structure"), indent=2),
                "assets": json.dumps(page_data.get("assets"), indent=2),
            }
            # Utiliser une méthode de Langchain pour formater le prompt en toute sécurité
            formatted_prompt = await prompt.ainvoke(final_prompt_vars)
            
            prompt_log_path = debug_dir / f"architect_prompt_{safe_page_name}.txt"
            with open(prompt_log_path, "w", encoding="utf-8") as f:
                # `to_string()` donne la version textuelle complète du prompt
                f.write(formatted_prompt.to_string())
            logger.info(f"✅ Final LLM prompt for '{page_name}' saved to: {prompt_log_path}")
        except Exception as e:
            logger.error(f"Could not save debug prompt file: {e}")

        # L'exécution de la tâche reste la même
        try:
            logger.info(f"Invocation du LLM en cours (timeout de {self.LLM_TIMEOUT_SECONDS}s)...")
            plan_result = await asyncio.wait_for(
                chain.ainvoke(final_prompt_vars), # On réutilise les variables déjà préparées
                timeout=self.LLM_TIMEOUT_SECONDS
            )

            if not plan_result or "plan" not in plan_result or not plan_result.get("plan"):
                 return {"success": False, "error": "L'Architecte n'a pas pu générer un plan d'action valide."}

            logger.info(f"Plan pour le composant '{component_name}' créé avec succès.")
            return {"success": True, "data": plan_result}

        except asyncio.TimeoutError:
            error_msg = f"Timeout lors de la génération du plan pour '{page_name}' (> {self.LLM_TIMEOUT_SECONDS}s). Le modèle local est peut-être trop lent ou surchargé."
            logger.error(error_msg)
            return {"success": False, "error": error_msg}
        
        except Exception as e:
            logger.error(f"Erreur inattendue dans _plan_from_design pour la page '{page_name}': {e}", exc_info=True)
            return {"success": False, "error": f"Erreur inattendue de l'Architecte: {e}"}
        