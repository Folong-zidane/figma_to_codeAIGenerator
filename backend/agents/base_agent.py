# Fichier: backend/agents/base_agent.py

from abc import ABC, abstractmethod
import logging
from typing import List

from backend.models import TaskInput
from backend.services.ai_service import AIService
from backend.services.file_service import FileService
# CORRECTION FINALE : Importer la classe 'VectorDB', qui est le nom correct.
from backend.services.vector_db import VectorDB

logger = logging.getLogger(__name__)

class BaseAgent(ABC):
    """
    Classe de base abstraite pour tous les agents IA.
    Définit une interface commune pour l'exécution des tâches.
    """
    # Le type hint doit correspondre à la classe importée (VectorDB).
    capabilities: List[str] = ["code_generation", "code_modification", "react_native", "typescript"]
    def __init__(self, ai_service: AIService, vector_db: VectorDB, file_service: FileService):
        """
        Initialise l'agent de base avec les services nécessaires.

        Args:
            ai_service: Le service pour interagir avec les modèles de langage.
            vector_db: Le service pour interagir avec la base de données vectorielle.
            file_service: Le service pour les opérations sur les fichiers.
        """
        self.ai_service = ai_service
        self.vector_db = vector_db
        self.file_service = file_service
        self.is_busy = False

    @property
    @abstractmethod
    def type(self) -> str:
        """Retourne le type de l'agent (ex: 'architect', 'coder')."""
        pass

    @abstractmethod
    async def execute_task(self, task: TaskInput) -> dict:
        """
        Exécute la tâche principale pour l'agent.

        Args:
            task (TaskInput): L'objet Pydantic contenant les informations de la tâche,
                              notamment le prompt de l'utilisateur.

        Returns:
            dict: Un dictionnaire contenant le résultat ou l'état de l'exécution.
        """
        pass