# Fichier: backend/services/ai_service.py (VERSION CORRIGÉE, AVEC LOGS AMÉLIORÉS)

import logging
from langchain_anthropic import ChatAnthropic
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
from langchain_community.chat_models import ChatOllama  # CORRECTION : Import de la classe dédiée à Ollama
from langchain_core.language_models.chat_models import BaseChatModel
from backend.services.account_manager import account_manager
from backend.config import settings

logger = logging.getLogger(__name__)

class AIService:
    """Provides high-level, fault-tolerant access to AI models."""

    def get_model(self, provider: str) -> BaseChatModel:
        """
        Gets a LangChain chat model instance, handling key rotation and failures.
        """
        logger.info(f"Requête pour un modèle du fournisseur : {provider}")
        try:
            if provider.startswith("google"):
                return self._get_google_model()
            elif provider.startswith("anthropic"):
                model_name = "claude-3-haiku-20240307"
                if "opus" in provider:
                    model_name = "claude-3-opus-20240229"
                elif "sonnet" in provider:
                    model_name = "claude-3-sonnet-20240229"
                return self._get_anthropic_model(model_name)
            elif provider.startswith("openai"):
                return self._get_openai_model()

            elif provider.startswith("qwen"):
                return self._get_ollama_model("qwen2.5-coder:7b-instruct-q4_K_M")
            
            # CORRECTION : Utiliser une condition et une méthode dédiées pour Ollama
            elif provider.startswith("deepseek"):
                return self._get_ollama_model("deepseek-coder")
            else:
                raise ValueError(f"Fournisseur IA inconnu : {provider}")
        except Exception as e:
            # LOG AMÉLIORÉ : Affiche la trace complète de l'erreur
            logger.error(f"Échec de l'initialisation du modèle pour le fournisseur {provider}: {e}", exc_info=True)
            raise

    def _get_google_model(self):
        logger.info("Initialisation du modèle Google Gemini...")
        api_key = account_manager.get_key("google")
        if not api_key:
            logger.error("Aucune clé API Google disponible dans AccountManager.")
            raise ValueError("Aucune clé API Google configurée.")
        logger.debug(f"Utilisation de la clé API Google se terminant par ...{api_key[-4:]}")
        model = ChatGoogleGenerativeAI(model="gemini-1.5-pro-latest", google_api_key=api_key)
        logger.info("✅ Modèle Google Gemini initialisé avec succès.")
        return model

    def _get_anthropic_model(self, model_name: str):
        logger.info(f"Initialisation du modèle Anthropic : {model_name}...")
        api_key = account_manager.get_key("anthropic")
        if not api_key:
            logger.error("Aucune clé API Anthropic disponible dans AccountManager.")
            raise ValueError("Aucune clé API Anthropic configurée.")
        logger.debug(f"Utilisation de la clé API Anthropic se terminant par ...{api_key[-4:]}")
        model = ChatAnthropic(model_name=model_name, api_key=api_key, temperature=0.2)
        logger.info(f"✅ Modèle Anthropic '{model_name}' initialisé avec succès.")
        return model

    def _get_openai_model(self):
        logger.info("Initialisation du modèle OpenAI (gpt-4o)...")
        api_key = account_manager.get_key("openai")
        if not api_key:
            logger.error("Aucune clé API OpenAI disponible dans AccountManager.")
            raise ValueError("Aucune clé API OpenAI configurée.")
        logger.debug(f"Utilisation de la clé API OpenAI se terminant par ...{api_key[-4:]}")
        model = ChatOpenAI(model="gpt-4o", api_key=api_key)
        logger.info("✅ Modèle OpenAI initialisé avec succès.")
        return model

    # CORRECTION : Remplacement de _get_deepseek_model par une méthode générique pour Ollama
    def _get_ollama_model(self, model_name: str):
        """
        Crée une instance de modèle de chat pour un modèle servi par Ollama.
        """
        logger.info(f"Initialisation du modèle local Ollama : {model_name}...")
        # L'intégration native d'Ollama attend l'URL de base, sans le '/v1'
        base_url = settings.OLLAMA_BASE_URL.replace("/v1", "") # MODIFIÉ pour utiliser la nouvelle variable
        logger.debug(f"Connexion au serveur Ollama à l'adresse : {base_url}")
        
        model = ChatOllama(
            base_url=base_url,
            model=model_name,
            temperature=0.0
        )
        
        logger.info(f"✅ Modèle Ollama '{model_name}' initialisé avec succès.")
        return model
# Instance unique du service
ai_service = AIService()