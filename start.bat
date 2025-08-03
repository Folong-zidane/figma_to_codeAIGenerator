@echo off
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
