#!/bin/bash

# Script de configuration pour le Framework de Développement IA
# Ce script doit être exécuté une seule fois ou lorsque les dépendances changent.
set -e # Arrête le script si une commande échoue

echo "=========================================="
echo "🔧 Configuration de l'environnement..."
echo "=========================================="

# --- Configuration du Backend Python ---
echo ""
echo "🐍 Configuration de l'environnement Python..."

# Crée l'environnement virtuel s'il n'existe pas
if [ ! -d "venv" ]; then
    echo "Création de l'environnement virtuel 'venv'..."
    python3 -m venv venv
else
    echo "L'environnement virtuel 'venv' existe déjà."
fi

# Active l'environnement virtuel
source venv/bin/activate
echo "Environnement virtuel activé."

# Installe les dépendances Python depuis requirements.txt
if [ -f "requirements.txt" ]; then
    echo "Installation des dépendances Python depuis requirements.txt..."
    pip install -r requirements.txt
    echo "✅ Dépendances Python installées."
else
    echo "❌ Erreur : Le fichier requirements.txt est introuvable. Veuillez le créer."
    exit 1
fi


# --- Configuration du Frontend Next.js ---
echo ""
echo "🎨 Configuration de l'environnement Node.js..."

# Supprime node_modules et package-lock.json pour une installation propre
if [ -d "node_modules" ]; then
    echo "Nettoyage des anciennes dépendances Node.js..."
    rm -rf node_modules
fi
if [ -f "package-lock.json" ]; then
    rm -f package-lock.json
fi

# Installe les dépendances Node.js
echo "Installation des dépendances Node.js (npm install)..."
npm install --legacy-peer-deps # L'option --legacy-peer-deps peut aider avec d'anciennes dépendances

# Ajout des composants shadcn/ui manquants pour s'assurer qu'ils sont bien là
echo "Vérification et installation des composants shadcn/ui..."
npx shadcn-ui@latest add context-menu --yes
npx shadcn-ui@latest add dropdown-menu --yes
npx shadcn-ui@latest add dialog --yes
npx shadcn-ui@latest add input --yes
npx shadcn-ui@latest add button --yes
npx shadcn-ui@latest add toast --yes
npx shadcn-ui@latest add sonner --yes

echo "✅ Dépendances Node.js installées."
echo ""
echo "=========================================="
echo "🎉 Configuration terminée avec succès !"
echo "=========================================="
echo "Vous pouvez maintenant lancer l'application avec : ./start.sh"