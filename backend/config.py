# Fichier: backend/config.py (VERSION FINALE DÉFINITIVE)

import os
from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List, Optional, Set

# Charger le fichier .env en priorité
load_dotenv()

class Settings(BaseSettings):
    """
    Centralise toutes les configurations de l'application.
    Les valeurs sont lues depuis les variables d'environnement (chargées depuis .env).
    """
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

    # --- Clés API (lues comme de simples chaînes) ---
    #GOOGLE_API_KEYS=["AIzaSyD3GNjYfJBc0cz-MvmaNJaNXpxjQ5DFZTM","AIzaSyAG3T5IDG6lhwveyHTX_uEyJXhvHV5OTp0","AIzaSyDkGlQ3j3N4xfkzzCNa33sNfvHVnYlJE_c","AIzaSyD6BaT5YoNUIVVSPHvDoxv3cHnmukioAWA","AIzaSyDu5EFzUz0fYHOkLQB5O5n2BsHMSK_z36g"]

    GOOGLE_API_KEYS_STR: str = ""
    ANTHROPIC_API_KEYS_STR: str = " "
    OPENAI_API_KEYS_STR: str = ""
    FIGMA_API_TOKEN: Optional[str] = None

    # --- Modèles Locaux (Ollama) ---
    OLLAMA_BASE_URL: str = "http://localhost:11434/v1"

    # --- Configuration du Serveur ---
    BACKEND_HOST: str = "0.0.0.0"
    BACKEND_PORT: int = 5000
    LOG_LEVEL: str = "INFO"

    # --- Espaces de Travail ---
    PROJECT_WORKSPACE: str = "projects"
    VECTOR_DB_PATH: str = "chroma_db"
    LOGS_PATH: str = "logs"
    DATA_PATH: str = "data"

    # --- Sécurité ---
    MAX_FILE_SIZE_BYTES: int = 10 * 1024 * 1024
    ALLOWED_EXTENSIONS: Set[str] = {
        '.js', '.jsx', '.ts', '.tsx', '.py', '.html', '.css', '.json', '.md', 
        '.sh', '.bat', '.dockerfile', 'Dockerfile', '.yml', '.yaml', '.toml'
    }

    # --- Modèles d'Agents ---
    ARCHITECT_PROVIDER: str = "qwen"
    CODER_PROVIDER: str = "qwen"
    VISION_PROVIDER: str = "qwen"
    QUALITY_PROVIDER: str = "qwen"
    SECURITY_PROVIDER: str = "qwen" 
    TESTING_PROVIDER: str = "qwen"
    DOCUMENTATION_PROVIDER: str = "qwen"
    LEARNING_PROVIDER: str = "qwen"

    # --- Propriétés calculées pour transformer les chaînes en listes ---
    @property
    def GOOGLE_API_KEYS(self) -> List[str]:
        return [key.strip() for key in self.GOOGLE_API_KEYS_STR.split(',') if key.strip()]

    @property
    def ANTHROPIC_API_KEYS(self) -> List[str]:
        return [key.strip() for key in self.ANTHROPIC_API_KEYS_STR.split(',') if key.strip()]

    @property
    def OPENAI_API_KEYS(self) -> List[str]:
        return [key.strip() for key in self.OPENAI_API_KEYS_STR.split(',') if key.strip()]

# Crée une instance unique des paramètres
settings = Settings()

# Crée les répertoires nécessaires
os.makedirs(settings.PROJECT_WORKSPACE, exist_ok=True)
os.makedirs(settings.VECTOR_DB_PATH, exist_ok=True)
os.makedirs(settings.LOGS_PATH, exist_ok=True)
os.makedirs(settings.DATA_PATH, exist_ok=True)