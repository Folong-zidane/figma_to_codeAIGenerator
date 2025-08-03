#!/bin/bash

# Script de démarrage corrigé pour le Framework de Développement IA

# Fonction pour nettoyer les processus en arrière-plan à la sortie
cleanup() {
    echo ""
    echo "🛑 Arrêt des services..."
    # Tuer tous les processus enfants de ce script
    pkill -P $$
    # Attendre un instant pour s'assurer que les ports sont libérés
    sleep 1
    echo "✅ Services arrêtés."
    exit 0
}

# Intercepter CTRL+C et appeler la fonction cleanup
trap cleanup SIGINT

# Activer l'environnement virtuel Python
echo "🐍 Activation de l'environnement virtuel Python..."
source venv/bin/activate

# Démarrer le backend Python (FastAPI) avec Uvicorn
echo "🔥 Démarrage du backend Python sur le port 5000..."
uvicorn backend.main:app --host 0.0.0.0 --port 5000 --reload &
BACKEND_PID=$!

# Démarrer l'interface Next.js
echo "🎨 Démarrage de l'interface Next.js sur le port 3000..."
# Spécifier le port pour éviter les conflits
npm run dev -- -p 3000 &
FRONTEND_PID=$!


echo ""
echo "=========================================="
echo "🚀 Démarrage du Framework de Développement IA"
echo "=========================================="
echo "✅ Tous les services sont lancés."
echo "   Backend API: http://localhost:5000"
echo "   Frontend UI: http://localhost:3000"
echo "------------------------------------------"
echo "Appuyez sur CTRL+C pour arrêter tous les services."
echo ""

# Attendre que les processus en arrière-plan se terminent
wait $BACKEND_PID
wait $FRONTEND_PID