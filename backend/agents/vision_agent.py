# Fichier: backend/agents/vision_agent.py (VERSION CORRIGÉE ET ROBUSTE)

import logging
import json
from pathlib import Path
import aiohttp # Importer pour la gestion d'exceptions

from backend.agents.base_agent import BaseAgent
from backend.models import AgentType, TaskInput
from backend.services.figma_asset_service import FigmaAssetService
from backend.services.ai_service import AIService
from backend.services.vector_db import VectorDB
from backend.services.file_service import FileService

logger = logging.getLogger(__name__)

class VisionAgent(BaseAgent):
    type = AgentType.VISION
    capabilities = ["figma_analysis", "asset_extraction", "ui_generation", "ui_generation_from_design"]

    def __init__(self, ai_service: AIService, vector_db: VectorDB, file_service: FileService):
        super().__init__(ai_service, vector_db, file_service)
        self.figma_service = FigmaAssetService(file_service)

    async def execute_task(self, task: TaskInput) -> dict:
        """
        Analyse une URL Figma. Le prompt DOIT être un JSON contenant le contexte du projet.
        """
        logger.info(f"👁️ Vision Agent: Démarrage de la tâche pour le projet : {task.project_id}")
        self.is_busy = True
        try:
            # Le prompt est maintenant un JSON contenant tout le contexte nécessaire
            task_data = json.loads(task.prompt)
            figma_url = task_data.get("figma_url")
            project_context = task_data.get("project_context", {})
            project_base_path = project_context.get("project_path")
            assets_path = project_context.get("paths", {}).get("assets")

            if not all([figma_url, project_base_path, assets_path]):
                 raise ValueError("Le prompt pour l'agent Vision est incomplet. 'figma_url', 'project_path' et 'assets_path' sont requis.")

            logger.info(f"Traitement de l'URL Figma : {figma_url}")
            
            # NOUVEAU : Bloc try/except spécifique pour les erreurs réseau
            try:
                analysis_result = await self.figma_service.analyze_figma_file(
                    figma_url=figma_url,
                    assets_path=assets_path
                )
            except aiohttp.ClientConnectorError as net_error:
                error_message = f"Erreur de connexion à l'API Figma. Vérifiez votre connexion internet et la résolution DNS. Détails: {net_error}"
                logger.error(error_message)
                # On retourne une erreur propre au lieu de crasher
                return {"success": False, "error": error_message}
            # FIN DE LA MODIFICATION
            
            # On enrichit le résultat avec le type et le contexte pour le chaînage
            analysis_result['type'] = 'multi_page_design_analysis'
            analysis_result['project_context'] = project_context
            
            return {"success": True, "data": analysis_result}

        except json.JSONDecodeError:
            # Gère le cas où le prompt n'est pas un JSON valide
            error_msg = "Le prompt pour VisionAgent doit être un JSON valide."
            logger.error(error_msg, exc_info=True)
            return {"success": False, "error": error_msg}
        except ValueError as val_error:
            # Gère les erreurs de validation comme les paramètres manquants
            logger.error(f"Erreur de validation dans VisionAgent: {val_error}", exc_info=True)
            return {"success": False, "error": str(val_error)}
        except Exception as e:
            # Gère toutes les autres erreurs inattendues
            logger.error(f"Erreur inattendue dans VisionAgent: {e}", exc_info=True)
            return {"success": False, "error": str(e)}
        finally:
            self.is_busy = False