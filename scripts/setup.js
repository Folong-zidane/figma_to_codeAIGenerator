#!/usr/bin/env node

const fs = require("fs")
const path = require("path")
const { execSync } = require("child_process")

console.log("🤖 Configuration du Système d'Agents IA pour le Développement")
console.log("=".repeat(60))

// Créer les répertoires nécessaires
const directories = ["vector_db", "logs", "projects", "temp", "exports", ".backups", "scripts/logs"]

console.log("\n📁 Création des répertoires...")
directories.forEach((dir) => {
  if (!fs.existsSync(dir)) {
    fs.mkdirSync(dir, { recursive: true })
    console.log(`✅ ${dir}`)
  } else {
    console.log(`⏭️  ${dir} (existe déjà)`)
  }
})

// Créer le fichier .env s'il n'existe pas
const envContent = `# Configuration des APIs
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
FILE_SERVER_PORT=5000

# Limites et seuils
ROTATION_THRESHOLD=85
RETRY_DELAY=300
MAX_CONCURRENT_TASKS=3

# Sécurité
MAX_FILE_SIZE=104857600
ALLOWED_EXTENSIONS=.js,.jsx,.ts,.tsx,.py,.html,.css,.json,.md,.txt,.sql,.php,.java,.kt,.swift,.go,.rs,.cpp,.c,.h,.cs,.rb,.vue,.svelte

# Interface
NEXT_PUBLIC_API_URL=http://localhost:5000
NEXT_PUBLIC_WS_URL=ws://localhost:5000
`

if (!fs.existsSync(".env")) {
  fs.writeFileSync(".env", envContent)
  console.log("\n✅ Fichier .env créé")
  console.log("⚠️  N'oubliez pas de remplir vos clés API dans le fichier .env")
} else {
  console.log("\n⏭️  Fichier .env existe déjà")
}

// Créer le fichier requirements.txt pour Python
const pythonRequirements = `chromadb>=0.4.0
aiohttp>=3.8.0
python-dotenv>=1.0.0
flask>=2.3.0
flask-cors>=4.0.0
langchain>=0.1.0
langchain-google-genai>=1.0.0
langchain-community>=0.0.20
ollama>=0.1.0
fastapi>=0.100.0
uvicorn>=0.20.0
pydantic>=2.0.0
numpy>=1.24.0
pandas>=2.0.0
requests>=2.31.0
pathlib>=1.0.1
hashlib
mimetypes
subprocess
tempfile
zipfile
`

fs.writeFileSync("requirements.txt", pythonRequirements)
console.log("✅ Fichier requirements.txt créé")

// Créer un script de démarrage
const startScript = `#!/bin/bash

echo "🚀 Démarrage du Système d'Agents IA"
echo "=================================="

# Vérifier si Python est installé
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 n'est pas installé"
    exit 1
fi

# Vérifier si Node.js est installé
if ! command -v node &> /dev/null; then
    echo "❌ Node.js n'est pas installé"
    exit 1
fi

# Installer les dépendances Python
echo "📦 Installation des dépendances Python..."
pip3 install -r requirements.txt

# Installer les dépendances Node.js
echo "📦 Installation des dépendances Node.js..."
npm install

# Démarrer le serveur de fichiers en arrière-plan
echo "🗂️  Démarrage du serveur de fichiers..."
python3 scripts/file_operations.py &
FILE_SERVER_PID=$!

# Attendre que le serveur soit prêt
sleep 3

# Démarrer l'interface web
echo "🌐 Démarrage de l'interface web..."
npm run dev &
WEB_SERVER_PID=$!

echo "✅ Système démarré !"
echo "📱 Interface web: http://localhost:3001"
echo "🗂️  API fichiers: http://localhost:5000"
echo ""
echo "Pour arrêter le système, appuyez sur Ctrl+C"

# Fonction de nettoyage
cleanup() {
    echo "🛑 Arrêt du système..."
    kill $FILE_SERVER_PID 2>/dev/null
    kill $WEB_SERVER_PID 2>/dev/null
    exit 0
}

# Capturer Ctrl+C
trap cleanup SIGINT

# Attendre
wait
`

fs.writeFileSync("start.sh", startScript)
fs.chmodSync("start.sh", "755")
console.log("✅ Script de démarrage créé (start.sh)")

// Créer un script Windows
const startScriptWindows = `@echo off
echo 🚀 Démarrage du Système d'Agents IA
echo ==================================

REM Vérifier si Python est installé
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python n'est pas installé
    pause
    exit /b 1
)

REM Vérifier si Node.js est installé
node --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Node.js n'est pas installé
    pause
    exit /b 1
)

REM Installer les dépendances Python
echo 📦 Installation des dépendances Python...
pip install -r requirements.txt

REM Installer les dépendances Node.js
echo 📦 Installation des dépendances Node.js...
npm install

REM Démarrer le serveur de fichiers
echo 🗂️  Démarrage du serveur de fichiers...
start /B python scripts/file_operations.py

REM Attendre que le serveur soit prêt
timeout /t 3 /nobreak >nul

REM Démarrer l'interface web
echo 🌐 Démarrage de l'interface web...
start /B npm run dev

echo ✅ Système démarré !
echo 📱 Interface web: http://localhost:3000
echo 🗂️  API fichiers: http://localhost:5000
echo.
echo Pour arrêter le système, fermez cette fenêtre
pause
`

fs.writeFileSync("start.bat", startScriptWindows)
console.log("✅ Script de démarrage Windows créé (start.bat)")

console.log("\n🎉 Configuration terminée !")
console.log("\n📋 Prochaines étapes :")
console.log("1. Remplissez vos clés API dans le fichier .env")
console.log("2. Lancez le système avec ./start.sh (Linux/Mac) ou start.bat (Windows)")
console.log("3. Ouvrez http://localhost:3000 dans votre navigateur")
console.log("\n📚 Documentation complète dans README.md")
