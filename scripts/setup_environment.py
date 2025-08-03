#!/usr/bin/env python3
"""
Script de configuration de l'environnement pour le système d'agents IA
"""

import os
import subprocess
import sys
from pathlib import Path

def install_requirements():
    """Installe les dépendances Python nécessaires"""
    requirements = [
        "chromadb>=0.4.0",
        "aiohttp>=3.8.0",
        "python-dotenv>=1.0.0",
        "langchain>=0.1.0",
        "langchain-google-genai>=1.0.0",
        "langchain-community>=0.0.20",
        "ollama>=0.1.0",
        "fastapi>=0.100.0",
        "uvicorn>=0.20.0",
        "pydantic>=2.0.0",
        "numpy>=1.24.0",
        "pandas>=2.0.0"
    ]
    
    print("Installation des dépendances Python...")
    for req in requirements:
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", req])
            print(f"✓ {req} installé")
        except subprocess.CalledProcessError as e:
            print(f"✗ Erreur lors de l'installation de {req}: {e}")

def setup_ollama():
    """Configure Ollama pour les modèles locaux"""
    print("\nConfiguration d'Ollama...")
    
    # Vérifier si Ollama est installé
    try:
        subprocess.check_call(["ollama", "--version"], stdout=subprocess.DEVNULL)
        print("✓ Ollama est déjà installé")
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("✗ Ollama n'est pas installé. Veuillez l'installer depuis https://ollama.ai")
        return
    
    # Télécharger les modèles nécessaires
    models = ["deepseek-coder", "codellama:7b"]
    
    for model in models:
        print(f"Téléchargement du modèle {model}...")
        try:
            subprocess.check_call(["ollama", "pull", model])
            print(f"✓ {model} téléchargé")
        except subprocess.CalledProcessError as e:
            print(f"✗ Erreur lors du téléchargement de {model}: {e}")

def create_env_file():
    """Crée le fichier .env avec les variables d'environnement"""
    env_content = """# Configuration des APIs
CLAUDE_API_KEY_1=your_claude_api_key_1_here
CLAUDE_API_KEY_2=your_claude_api_key_2_here
GOOGLE_API_KEY=your_google_ai_studio_key_here
OPENAI_API_KEY=your_openai_key_here

# Configuration de la base de données vectorielle
VECTOR_DB_PATH=./vector_db

# Configuration des logs
LOG_LEVEL=INFO
LOG_FILE=ai_agents.log

# Configuration du serveur
HOST=localhost
PORT=8000

# Limites et seuils
ROTATION_THRESHOLD=85
RETRY_DELAY=300
MAX_CONCURRENT_TASKS=3
"""
    
    env_file = Path(".env")
    if not env_file.exists():
        with open(env_file, "w") as f:
            f.write(env_content)
        print("✓ Fichier .env créé")
        print("⚠️  N'oubliez pas de remplir vos clés API dans le fichier .env")
    else:
        print("✓ Fichier .env existe déjà")

def create_directories():
    """Crée les répertoires nécessaires"""
    directories = [
        "vector_db",
        "logs",
        "projects",
        "temp",
        "exports"
    ]
    
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
        print(f"✓ Répertoire {directory} créé")

def create_systemd_service():
    """Crée un service systemd pour l'orchestrateur (Linux uniquement)"""
    if sys.platform != "linux":
        print("Service systemd disponible uniquement sur Linux")
        return
    
    service_content = f"""[Unit]
Description=AI Development Agents System
After=network.target

[Service]
Type=simple
User={os.getenv('USER')}
WorkingDirectory={os.getcwd()}
Environment=PATH={os.environ['PATH']}
ExecStart={sys.executable} scripts/orchestrator.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
"""
    
    service_file = Path("/etc/systemd/system/ai-dev-agents.service")
    try:
        with open(service_file, "w") as f:
            f.write(service_content)
        
        subprocess.check_call(["sudo", "systemctl", "daemon-reload"])
        subprocess.check_call(["sudo", "systemctl", "enable", "ai-dev-agents"])
        
        print("✓ Service systemd créé et activé")
        print("Utilisez 'sudo systemctl start ai-dev-agents' pour démarrer le service")
    except PermissionError:
        print("✗ Permissions insuffisantes pour créer le service systemd")
    except Exception as e:
        print(f"✗ Erreur lors de la création du service: {e}")

def main():
    """Fonction principale de configuration"""
    print("🤖 Configuration du Système d'Agents IA pour le Développement")
    print("=" * 60)
    
    # Installation des dépendances
    install_requirements()
    
    # Configuration d'Ollama
    setup_ollama()
    
    # Création des fichiers et répertoires
    create_env_file()
    create_directories()
    
    # Service systemd (optionnel)
    if input("\nVoulez-vous créer un service systemd ? (y/N): ").lower() == 'y':
        create_systemd_service()
    
    print("\n✅ Configuration terminée !")
    print("\nÉtapes suivantes :")
    print("1. Remplissez vos clés API dans le fichier .env")
    print("2. Testez le système avec: python scripts/orchestrator.py")
    print("3. Lancez l'interface web avec: npm run dev")
    print("\n📚 Documentation complète disponible dans README.md")

if __name__ == "__main__":
    main()
