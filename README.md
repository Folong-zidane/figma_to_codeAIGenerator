# Système d'Agents IA pour le Développement

Ce projet est une application complète permettant d'utiliser un essaim d'agents IA pour assister dans les tâches de développement logiciel. Il comprend une interface web moderne (Next.js) et un backend puissant (Python/FastAPI) qui orchestre les agents.

## Architecture

Le système est basé sur une architecture multi-agents :

- **Frontend** : Interface utilisateur construite avec Next.js et Shadcn/ui.
- **Backend API** : Construit avec FastAPI, il expose les services de l'orchestrateur.
- **Orchestrateur** : Le cerveau du système, qui gère la file d'attente des tâches et les assigne aux agents.
- **Agents Spécialisés** : Des agents IA pour des tâches spécifiques (Architecture, Codage, Qualité).
- **Gestionnaire de Comptes** : Gère plusieurs clés API (Claude, Google, OpenAI) avec une logique de rotation automatique pour gérer les limites des tiers gratuits.
- **Service de Fichiers** : Permet aux agents de lire, écrire et lister les fichiers du projet de manière sécurisée.
- **Base de Données Vectorielle** : Utilise ChromaDB pour donner aux agents un contexte sur le code existant (RAG).

## Installation et Lancement (Recommandé)

Avec Docker, le lancement est simplifié à une seule commande.

1.  **Installer Docker et Docker Compose.**
2.  **Créer le fichier de configuration** :
    Copiez `config.example.json` en `config.json` à la racine du projet.
    ```bash
    cp config.example.json config.json
    ```
3.  **Remplir `config.json`** :
    Ajoutez vos clés API dans le fichier `config.json`. Vous pouvez ajouter autant de clés que vous le souhaitez pour chaque fournisseur.
4.  **Lancer le projet** :
    ```bash
    docker-compose up --build
    ```
5.  **Accéder à l'application** :
    -   Interface Web : [http://localhost:3000](http://localhost:3000)
    -   API Backend : [http://localhost:8000/docs](http://localhost:8000/docs)

## Installation Manuelle

### Backend (Python)

1.  Allez dans le dossier `backend` : `cd backend`
2.  Créez un environnement virtuel : `python -m venv venv`
3.  Activez-le :
    -   Windows : `venv\Scripts\activate`
    -   macOS/Linux : `source venv/bin/activate`
4.  Installez les dépendances : `pip install -r requirements.txt`
5.  Lancez le serveur API : `uvicorn main:app --host 0.0.0.0 --port 8000 --reload`

### Frontend (Next.js)

1.  Depuis la racine du projet, installez les dépendances : `npm install`
2.  Lancez le serveur de développement : `npm run dev`

L'application sera disponible sur [http://localhost:3000](http://localhost:3000).

## Utilisation

- **Chat IA** : Donnez des instructions en langage naturel. L'orchestrateur créera des tâches et les assignera aux agents. Vous verrez la progression en temps réel.
- **Fichiers** : Explorez, créez, modifiez et supprimez les fichiers de votre projet.
- **Configuration** : Gérez vos clés API directement depuis l'interface. Les modifications sont sauvegardées dans `config.json`.












































# 🤖 AI Development Agents System

Un système multi-agents IA révolutionnaire pour automatiser le développement logiciel avec gestion complète des fichiers locaux.

## 🌟 Fonctionnalités

### 🎯 **Agents IA Spécialisés**
- **🎨 Agent Vision** : Analyse de designs Figma et conversion UI/UX
- **🧠 Agent Architecte** : Planification et architecture de code
- **💻 Agent Codeur** : Génération de code multi-langages
- **🛡️ Agent Qualité** : Audit de sécurité et optimisation

### 💬 **Interface Conversationnelle**
- **Langage naturel** : "Crée un composant React Button avec TypeScript"
- **Actions rapides** prédéfinies
- **Historique** des conversations
- **Support vocal** (préparé)

### 🗂️ **Gestionnaire de Fichiers Complet**
- **CRUD complet** : Créer, lire, modifier, supprimer
- **Recherche avancée** par nom et contenu
- **Explorateur intégré** avec interface graphique
- **Sécurité renforcée** avec backups automatiques

### 🔄 **Rotation Intelligente des Comptes**
- **Multi-comptes** : Claude, AI Studio, DeepSeek
- **Rotation automatique** selon les limites
- **Optimisation des coûts** avec comptes gratuits

## 🚀 Installation Rapide

### Prérequis
- **Node.js** 18+ 
- **Python** 3.8+
- **Git**

### 1. Cloner le Projet
\`\`\`bash
git clone https://github.com/votre-repo/ai-dev-agents-system.git
cd ai-dev-agents-system
\`\`\`

### 2. Configuration Automatique
\`\`\`bash
# Linux/Mac
chmod +x start.sh
./start.sh

# Windows
start.bat
\`\`\`

### 3. Configuration Manuelle (Alternative)

#### Installation des Dépendances
\`\`\`bash
# Dépendances Node.js
npm install

# Dépendances Python
pip install -r requirements.txt
\`\`\`

#### Configuration des Variables d'Environnement
\`\`\`bash
cp .env.example .env
# Éditez .env avec vos clés API
\`\`\`
# 3. Create virtual environment
python3 -m venv venv
# 4. Activate virtual environment
source venv/bin/activate


#### Démarrage des Services
\`\`\`bash
# Terminal 1 : Serveur de fichiers
python scripts/file_operations.py

# Terminal 2 : Interface web
npm run dev

# Terminal 3 : Orchestrateur (optionnel)
python scripts/orchestrator.py
\`\`\`

## 🔧 Configuration

### Variables d'Environnement (.env)
\`\`\`env
# APIs IA
CLAUDE_API_KEY_1=sk-ant-api03-...
CLAUDE_API_KEY_2=sk-ant-api03-...
GOOGLE_API_KEY=AIzaSy...
OPENAI_API_KEY=sk-...

# Configuration serveur
HOST=localhost
PORT=8000
FILE_SERVER_PORT=5000

# Sécurité
MAX_FILE_SIZE=104857600
ALLOWED_EXTENSIONS=.js,.jsx,.ts,.tsx,.py,.html,.css,.json,.md
\`\`\`

### Obtenir les Clés API

#### 🔹 Claude (Anthropic)
1. Allez sur [console.anthropic.com](https://console.anthropic.com)
2. Créez un compte gratuit
3. Générez une clé API
4. **Limite gratuite** : 100 prompts/mois

#### 🔹 AI Studio (Google)
1. Allez sur [aistudio.google.com](https://aistudio.google.com)
2. Connectez-vous avec Google
3. Créez une clé API
4. **Limite gratuite** : 1M tokens/mois

#### 🔹 DeepSeek (Local via Ollama)
\`\`\`bash
# Installer Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# Télécharger DeepSeek Coder
ollama pull deepseek-coder
\`\`\`

## 💡 Utilisation

### Interface Web
1. Ouvrez [http://localhost:3000](http://localhost:3000)
2. Utilisez l'onglet **"Chat IA"** pour les commandes
3. Explorez vos fichiers dans l'onglet **"Fichiers"**

### Exemples de Commandes

#### 📝 Création de Fichiers
\`\`\`
"Crée un composant React LoginForm avec TypeScript"
→ Génère LoginForm.tsx avec template complet

"Nouveau fichier Python pour calculer les taxes"
→ Crée tax_calculator.py avec structure de base
\`\`\`

#### 🔍 Analyse et Recherche
\`\`\`
"Analyse mon projet pour les erreurs de sécurité"
→ Scan complet avec rapport détaillé

"Cherche tous les fichiers contenant 'useState'"
→ Recherche dans le contenu des fichiers

"Liste les fichiers TypeScript modifiés aujourd'hui"
→ Filtrage avancé par date et type
\`\`\`

#### 🛠️ Modifications
\`\`\`
"Optimise le fichier App.tsx pour les performances"
→ Analyse et amélioration automatique

"Supprime tous les fichiers .log du dossier logs"
→ Nettoyage avec backup automatique

"Copie le dossier components vers components-backup"
→ Sauvegarde sécurisée
\`\`\`

### API REST

#### Lister les Fichiers
\`\`\`bash
curl "http://localhost:5000/api/files/list?directory=src"
\`\`\`

#### Lire un Fichier
\`\`\`bash
curl "http://localhost:5000/api/files/read?file_path=src/App.tsx"
\`\`\`

#### Créer un Fichier
\`\`\`bash
curl -X POST "http://localhost:5000/api/files/write" \
  -H "Content-Type: application/json" \
  -d '{
    "file_path": "src/NewComponent.tsx",
    "content": "import React from '\''react'\'';\n\nconst NewComponent = () => {\n  return <div>Hello World!</div>;\n};\n\nexport default NewComponent;"
  }'
\`\`\`

## 🏗️ Architecture

\`\`\`
ai-dev-agents-system/
├── 🌐 app/                    # Interface Next.js
│   ├── page.tsx              # Page principale
│   ├── layout.tsx            # Layout global
│   └── globals.css           # Styles globaux
├── 🧩 components/            # Composants React
│   ├── ui/                   # Composants UI de base
│   ├── file-manager.tsx      # Gestionnaire de fichiers
│   ├── ai-chat-interface.tsx # Interface de chat
│   ├── agent-dashboard.tsx   # Dashboard des agents
│   └── ...
├── 🤖 scripts/              # Scripts Python
│   ├── orchestrator.py      # Orchestrateur principal
│   ├── file_operations.py   # Opérations sur fichiers
│   ├── ai_command_processor.py # Processeur de commandes
│   └── project_indexer.py   # Indexeur de projets
├── 🗄️ vector_db/           # Base de données vectorielle
├── 📁 projects/            # Projets utilisateur
├── 🗂️ logs/               # Fichiers de logs
└── ⚙️ config/             # Fichiers de configuration
\`\`\`

## 🔒 Sécurité

### Mesures de Protection
- ✅ **Chemins sécurisés** : Impossible de sortir du répertoire de base
- ✅ **Extensions filtrées** : Seuls les fichiers de code autorisés
- ✅ **Backups automatiques** avant toute modification
- ✅ **Timeouts** sur les commandes système
- ✅ **Validation** des entrées utilisateur
- ✅ **Logs détaillés** de toutes les opérations

### Dossiers Protégés
```python
FORBIDDEN_DIRS = {
    '/etc', '/usr', '/bin', '/sbin', '/boot',
    'C:\\Windows', 'C:\\Program Files'
}


Crée une application mobile complète en React Native avec la dernière version d'Expo.

Utilise le design Figma suivant comme unique source de vérité :
https://www.figma.com/design/E34Kd8U9YbGtth9Sk8A48h/SMH-Producteur?m=dev

Le projet doit être généré et tous les fichiers doivent être placés dans le répertoire `projects/commercial`.

Assure-toi de respecter les points suivants :
1.  Analyse toutes les pages du design Figma pour créer les écrans correspondants.
2.  Utilise TypeScript pour tous les composants et écrans.
3.  Utilise Tailwind CSS pour le style, en te basant sur les tokens de design (couleurs, polices) extraits du Figma.
4.  Extrais tous les assets graphiques (icônes, images) et place-les dans un dossier `assets` approprié.
5.  Implémente la navigation entre les écrans générés.


# figma_to_codeAIGenerator
