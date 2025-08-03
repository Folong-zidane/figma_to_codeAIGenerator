# Fichier: backend/agents/context_agent.py (NOUVEAU FICHIER)

import json
import logging
import os
from pathlib import Path
from typing import Dict, Any, List

from backend.agents.base_agent import BaseAgent
from backend.models import AgentType, TaskInput
from backend.services.ai_service import AIService
from backend.services.vector_db import VectorDB
from backend.services.file_service import FileService

logger = logging.getLogger(__name__)

class ProjectContextAgent(BaseAgent):
    """
    Agent spécialisé dans l'analyse d'un répertoire de projet externe pour
    créer un contexte riche et structuré pour les autres agents.
    """
    type = AgentType.CONTEXT_ANALYZER 
    capabilities: List[str] = ["project_analysis", "file_structure_analysis", "dependency_analysis","file_io", "static_analysis","file_tree_generation","analyse"]

    def __init__(self, ai_service: AIService, vector_db: VectorDB, file_service: FileService):
        super().__init__(ai_service, vector_db, file_service)

    def _generate_file_tree(self, root_path: Path) -> str:
        """Génère une arborescence de fichiers textuelle."""
        tree = []
        for item in sorted(root_path.rglob("*")):
            if any(part in ['.git', 'node_modules', '__pycache__', '.next', 'dist', 'build', '.venv', 'venv'] for part in item.parts):
                continue
            
            depth = len(item.relative_to(root_path).parts) - 1
            indent = '    ' * depth
            prefix = '📂' if item.is_dir() else '📄'
            tree.append(f"{indent}{prefix} {item.name}")
        return "\n".join(tree)

    def _read_key_files(self, root_path: Path) -> Dict[str, str]:
        """Lit le contenu des fichiers de configuration importants."""
        key_files = ['package.json', 'tsconfig.json', 'tailwind.config.js', 'next.config.js', 'requirements.txt', 'pyproject.toml']
        content = {}
        for filename in key_files:
            file_path = root_path / filename
            if file_path.exists():
                try:
                    content[filename] = file_path.read_text(encoding='utf-8')[:2000] # Limite la taille
                except Exception as e:
                    logger.warning(f"Impossible de lire le fichier clé {filename}: {e}")
        return content

    async def execute_task(self, task: TaskInput) -> dict:
        """Analyse le chemin du projet et retourne un 'brief' structuré."""
        project_path_str = task.prompt # Le prompt est le chemin du projet
        logger.info(f"🔎 ProjectContextAgent: Analyzing project at '{project_path_str}'...")
        self.is_busy = True
        
        try:
            project_path = Path(project_path_str).resolve()
            
            if not project_path.is_dir():
                raise FileNotFoundError(f"Le répertoire spécifié n'existe pas : {project_path_str}")

            # Création du brief de projet
            brief = {
                "type": "project_briefing", # Pour le routage par l'orchestrateur
                "project_path": str(project_path),
                "file_structure": self._generate_file_tree(project_path),
                "key_files_content": self._read_key_files(project_path),
            }
            
            # Utiliser un LLM pour obtenir un résumé de haut niveau
            summary_prompt = f"""
            Based on the following file structure and key file contents, provide a one-sentence summary of this project.
            Identify the main language/framework (e.g., "Next.js/TypeScript", "Python/FastAPI").

            File Structure:
            {brief['file_structure']}

            Key Files:
            {json.dumps(brief['key_files_content'], indent=2)}
            
            Provide your summary in a single line. Example: "This is a Next.js 14 project using TypeScript and Tailwind CSS."
            """
            llm = self.ai_service.get_model(provider="google") # Utiliser un modèle rapide pour l'analyse
            project_summary = await llm.ainvoke(summary_prompt)
            brief['project_summary'] = project_summary.content.strip()

            logger.info(f"✅ Briefing for project '{project_path.name}' created. Summary: {brief['project_summary']}")
            return {"success": True, "data": brief}

        except Exception as e:
            logger.error(f"Error in ProjectContextAgent: {e}", exc_info=True)
            return {"success": False, "error": str(e)}
        finally:
            self.is_busy = False