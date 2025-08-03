import logging
from pathlib import Path
from typing import Generator, Dict, Any
from backend.config import settings
from backend.services.file_service import FileService

from backend.agents.architect import ArchitectAgent
from backend.agents.coder import CoderAgent
from backend.services.file_service import file_service
import time

logger = logging.getLogger(__name__)

# Directories to ignore when generating the project structure
IGNORE_DIRECTORIES = {'.git', '__pycache__', '.venv', 'venv', '.idea', '.mypy_cache'}

class CommandProcessor:
    def process_request(self, user_request: str) -> Generator[Dict[str, Any], None, None]:
        logger.info(f"🚀 Processing request: '{user_request}'")

        try:
            # Étape 1 : Obtenir la structure du projet
            project_structure = self._get_project_structure()

            # Étape 2 : L'architecte génère un plan
            yield {"status": "planning", "message": "Architect agent is creating a plan..."}
            plan_data = ArchitectAgent.run(user_request, project_structure)
            plan = plan_data.get("plan", [])
            if not plan:
                raise Exception("Architect failed to generate a valid plan.")

            yield {"status": "plan_created", "plan": plan}

            # Étape 3 : Exécution du plan
            for i, step in enumerate(plan):
                action = step.get("action")
                params = step.get("parameters", {})
                step_message = f"Executing step {i+1}/{len(plan)}: {action}"
                yield {"status": "executing", "message": step_message, "step": i+1, "total_steps": len(plan)}
                
                result = self._execute_step(action, params)

                yield {"status": "step_completed", "message": result, "step": i+1}
                time.sleep(1)

            final_message = "✅ Task completed successfully!"
            yield {"status": "success", "message": final_message}

        except Exception as e:
            logger.error(f"❌ Orchestration failed: {e}", exc_info=True)
            yield {"status": "error", "message": str(e)}

    def _execute_step(self, action: str, params: Dict) -> str:
        """Exécute une seule étape du plan."""
        if action == "code_generation":
            path = params["target_file"]
            instruction = params["instruction"]
            # Vérifier si le fichier existe pour passer son contenu
            try:
                content = file_service.read_file(path)
            except FileNotFoundError:
                content = None
            
            new_content = CoderAgent.run(instruction, file_content=content)
            file_service.write_file(path, new_content)
            return f"Generated and wrote code to {path}"

        elif action == "run_command":
            output = file_service.run_command(params["command"])
            return f"Command executed. Output:\n{output}"
        
        elif action == "read_file":
            content = file_service.read_file(params["path"])
            # Ici, il faudrait une mémoire de contexte pour stocker ce contenu
            return f"Read {params['path']}. Content length: {len(content)}"

        elif action == "write_file":
            file_service.write_file(params["path"], params["content"])
            return f"Wrote content to {params['path']}"
            
        elif action == "finished":
            return params.get("message", "Plan finished.")
            
        else:
            logger.warning(f"Unknown action '{action}' requested.")
            return f"Unknown action: {action}"

    def _get_project_structure(self, max_depth=3) -> str:
        """Génère une représentation textuelle de l'arborescence du projet."""
        lines = []
        for path in sorted(Path(settings.PROJECT_WORKSPACE).rglob('*')):
            if any(part in IGNORE_DIRECTORIES for part in path.parts):
                continue
            depth = len(path.relative_to(settings.PROJECT_WORKSPACE).parts) - 1
            if depth < max_depth:
                indent = ' ' * 4 * depth
                lines.append(f'{indent}└── {path.name}{"/" if path.is_dir() else ""}')
        return "\n".join(lines)


command_processor = CommandProcessor()