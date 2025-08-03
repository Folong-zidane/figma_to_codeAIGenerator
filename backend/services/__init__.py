# Fichier: backend/services/__init__.py (VERSION D'ASSEMBLAGE)

import logging
from backend.config import settings

# --- Étape 1: Importer les CLASSES depuis les modules ---
from .account_manager import AccountManager
from .ai_service import AIService
from .file_service import FileService
from .vector_db import VectorDB
from .figma_asset_service import FigmaAssetService
from .diff_service import diff_service 
from .smart_approval_service import smart_approval_service 
from .performance_service import PerformanceService 
from .command_processor import CommandProcessor
from .context_manager import context_manager
from .agent_router import agent_router

logger = logging.getLogger(__name__)

# --- Étape 2: Créer les instances partagées en injectant les dépendances ---
logger.info("Initialisation des services partagés...")

# Services sans dépendances
account_manager = AccountManager()
file_service = FileService(base_path=settings.PROJECT_WORKSPACE)
vector_db = VectorDB(persist_directory=settings.VECTOR_DB_PATH)
performance_service = PerformanceService() # NOUVELLE INSTANCE

# 
# Services qui dépendent des services ci-dessus
ai_service = AIService()
# On crée figma_asset_service en lui donnant l'instance de file_service dont il a besoin
figma_asset_service = FigmaAssetService(file_service=file_service)

logger.info("✅ Services partagés initialisés.")