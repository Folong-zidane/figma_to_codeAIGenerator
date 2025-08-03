#!/usr/bin/env python3
"""
AI Development Agents System - Orchestrateur Principal
Système multi-agents pour le développement logiciel automatisé
"""

import asyncio
import json
import logging
import os
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from enum import Enum
import chromadb
from chromadb.config import Settings
import aiohttp
import time

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('ai_agents.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class TaskStatus(Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    ERROR = "error"
    PAUSED = "paused"

class AgentType(Enum):
    VISION = "vision"
    ARCHITECT = "architect"
    CODER = "coder"
    QUALITY = "quality"

@dataclass
class Task:
    id: str
    title: str
    description: str
    type: AgentType
    status: TaskStatus
    priority: int
    project_id: str
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    progress: int = 0
    result: Optional[Dict] = None
    error: Optional[str] = None

@dataclass
class Account:
    id: str
    name: str
    provider: str
    model: str
    api_key: str
    usage_current: int
    usage_limit: int
    status: str
    auto_rotation: bool
    priority: int
    reset_date: str

class AccountManager:
    """Gestionnaire des comptes API avec rotation automatique"""
    
    def __init__(self):
        self.accounts: Dict[str, Account] = {}
        self.current_account: Dict[str, str] = {}  # provider -> account_id
        self.load_accounts()
    
    def load_accounts(self):
        """Charge les comptes depuis la configuration"""
        accounts_config = [
            {
                "id": "claude-1",
                "name": "Claude Principal",
                "provider": "anthropic",
                "model": "claude-3-haiku-20240307",
                "api_key": os.getenv("CLAUDE_API_KEY_1", ""),
                "usage_current": 0,
                "usage_limit": 100,
                "status": "active",
                "auto_rotation": True,
                "priority": 1,
                "reset_date": "2024-01-20"
            },
            {
                "id": "claude-2",
                "name": "Claude Backup",
                "provider": "anthropic",
                "model": "claude-3-haiku-20240307",
                "api_key": os.getenv("CLAUDE_API_KEY_2", ""),
                "usage_current": 0,
                "usage_limit": 100,
                "status": "standby",
                "auto_rotation": True,
                "priority": 2,
                "reset_date": "2024-01-22"
            },
            {
                "id": "gemini-1",
                "name": "AI Studio Principal",
                "provider": "google",
                "model": "gemini-1.5-pro",
                "api_key": os.getenv("GOOGLE_API_KEY", ""),
                "usage_current": 0,
                "usage_limit": 1000000,
                "status": "active",
                "auto_rotation": True,
                "priority": 1,
                "reset_date": "2024-02-01"
            }
        ]
        
        for config in accounts_config:
            account = Account(**config)
            self.accounts[account.id] = account
            
        logger.info(f"Chargé {len(self.accounts)} comptes API")
    
    def get_available_account(self, provider: str) -> Optional[Account]:
        """Récupère un compte disponible pour le provider donné"""
        available_accounts = [
            acc for acc in self.accounts.values()
            if acc.provider == provider and acc.status == "active"
            and acc.usage_current < acc.usage_limit * 0.9  # 90% de la limite
        ]
        
        if not available_accounts:
            # Essayer la rotation automatique
            return self._rotate_account(provider)
        
        # Retourner le compte avec la plus haute priorité
        return min(available_accounts, key=lambda x: x.priority)
    
    def _rotate_account(self, provider: str) -> Optional[Account]:
        """Effectue la rotation vers un compte de backup"""
        backup_accounts = [
            acc for acc in self.accounts.values()
            if acc.provider == provider and acc.status == "standby"
            and acc.usage_current < acc.usage_limit * 0.9
        ]
        
        if backup_accounts:
            account = min(backup_accounts, key=lambda x: x.priority)
            account.status = "active"
            logger.info(f"Rotation automatique vers le compte {account.name}")
            return account
        
        logger.warning(f"Aucun compte de backup disponible pour {provider}")
        return None
    
    def update_usage(self, account_id: str, tokens_used: int):
        """Met à jour l'utilisation d'un compte"""
        if account_id in self.accounts:
            self.accounts[account_id].usage_current += tokens_used
            logger.debug(f"Usage mis à jour pour {account_id}: {tokens_used} tokens")

class VectorDatabase:
    """Gestionnaire de la base de données vectorielle pour le contexte"""
    
    def __init__(self):
        self.client = chromadb.PersistentClient(
            path="./vector_db",
            settings=Settings(anonymized_telemetry=False)
        )
        self.collection = self.client.get_or_create_collection(
            name="codebase_context",
            metadata={"description": "Code source et contexte des projets"}
        )
        logger.info("Base de données vectorielle initialisée")
    
    def index_project(self, project_path: str, project_id: str):
        """Indexe un projet dans la base vectorielle"""
        logger.info(f"Indexation du projet {project_id} depuis {project_path}")
        
        documents = []
        metadatas = []
        ids = []
        
        for root, dirs, files in os.walk(project_path):
            # Ignorer les dossiers non pertinents
            dirs[:] = [d for d in dirs if d not in ['node_modules', '.git', 'dist', 'build']]
            
            for file in files:
                if file.endswith(('.js', '.jsx', '.ts', '.tsx', '.py', '.css', '.html')):
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                            
                        documents.append(content)
                        metadatas.append({
                            "project_id": project_id,
                            "file_path": file_path,
                            "file_type": file.split('.')[-1],
                            "size": len(content)
                        })
                        ids.append(f"{project_id}_{file_path.replace('/', '_')}")
                        
                    except Exception as e:
                        logger.warning(f"Erreur lors de la lecture de {file_path}: {e}")
        
        if documents:
            self.collection.add(
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
            logger.info(f"Indexé {len(documents)} fichiers pour le projet {project_id}")
    
    def search_context(self, query: str, project_id: str, n_results: int = 5) -> List[Dict]:
        """Recherche du contexte pertinent pour une requête"""
        results = self.collection.query(
            query_texts=[query],
            n_results=n_results,
            where={"project_id": project_id}
        )
        
        context_files = []
        if results['documents']:
            for i, doc in enumerate(results['documents'][0]):
                context_files.append({
                    "content": doc,
                    "metadata": results['metadatas'][0][i],
                    "distance": results['distances'][0][i] if 'distances' in results else 0
                })
        
        return context_files

class Agent:
    """Classe de base pour tous les agents IA"""
    
    def __init__(self, agent_type: AgentType, account_manager: AccountManager):
        self.type = agent_type
        self.account_manager = account_manager
        self.is_busy = False
        self.current_task: Optional[Task] = None
        self.stats = {
            "tasks_completed": 0,
            "success_rate": 0.0,
            "avg_response_time": 0.0
        }
    
    async def execute_task(self, task: Task) -> Dict[str, Any]:
        """Exécute une tâche (à implémenter par les sous-classes)"""
        raise NotImplementedError
    
    async def _call_api(self, provider: str, prompt: str, **kwargs) -> Dict[str, Any]:
        """Appel générique à une API d'IA"""
        account = self.account_manager.get_available_account(provider)
        if not account:
            raise Exception(f"Aucun compte disponible pour {provider}")
        
        start_time = time.time()
        
        try:
            if provider == "anthropic":
                result = await self._call_claude(account, prompt, **kwargs)
            elif provider == "google":
                result = await self._call_gemini(account, prompt, **kwargs)
            else:
                raise Exception(f"Provider {provider} non supporté")
            
            # Mettre à jour les statistiques
            response_time = time.time() - start_time
            self.stats["avg_response_time"] = (
                self.stats["avg_response_time"] * self.stats["tasks_completed"] + response_time
            ) / (self.stats["tasks_completed"] + 1)
            
            return result
            
        except Exception as e:
            logger.error(f"Erreur lors de l'appel API {provider}: {e}")
            raise
    
    async def _call_claude(self, account: Account, prompt: str, **kwargs) -> Dict[str, Any]:
        """Appel à l'API Claude"""
        headers = {
            "Content-Type": "application/json",
            "x-api-key": account.api_key,
            "anthropic-version": "2023-06-01"
        }
        
        data = {
            "model": account.model,
            "max_tokens": kwargs.get("max_tokens", 4000),
            "messages": [{"role": "user", "content": prompt}]
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                "https://api.anthropic.com/v1/messages",
                headers=headers,
                json=data
            ) as response:
                if response.status == 200:
                    result = await response.json()
                    self.account_manager.update_usage(account.id, 1)  # 1 prompt
                    return {"content": result["content"][0]["text"]}
                else:
                    error_text = await response.text()
                    raise Exception(f"Erreur API Claude: {response.status} - {error_text}")
    
    async def _call_gemini(self, account: Account, prompt: str, **kwargs) -> Dict[str, Any]:
        """Appel à l'API Gemini"""
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{account.model}:generateContent"
        
        headers = {
            "Content-Type": "application/json"
        }
        
        data = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "maxOutputTokens": kwargs.get("max_tokens", 4000)
            }
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{url}?key={account.api_key}",
                headers=headers,
                json=data
            ) as response:
                if response.status == 200:
                    result = await response.json()
                    content = result["candidates"][0]["content"]["parts"][0]["text"]
                    # Estimation des tokens utilisés
                    tokens_used = len(content.split()) * 1.3  # Approximation
                    self.account_manager.update_usage(account.id, int(tokens_used))
                    return {"content": content}
                else:
                    error_text = await response.text()
                    raise Exception(f"Erreur API Gemini: {response.status} - {error_text}")

class VisionAgent(Agent):
    """Agent spécialisé dans l'analyse visuelle et la conversion de designs"""
    
    def __init__(self, account_manager: AccountManager):
        super().__init__(AgentType.VISION, account_manager)
    
    async def execute_task(self, task: Task) -> Dict[str, Any]:
        """Analyse un design Figma ou une image et génère une structure"""
        self.is_busy = True
        self.current_task = task
        
        try:
            prompt = f"""
            Tu es un expert en analyse de design UI/UX. 
            
            Tâche: {task.description}
            
            Analyse cette interface et génère une structure JSON avec:
            1. componentName: nom du composant React
            2. structure: structure HTML sémantique
            3. styles: classes CSS/Tailwind nécessaires
            4. dynamicElements: éléments qui nécessitent des données dynamiques
            5. interactions: interactions utilisateur identifiées
            
            Réponds uniquement en JSON valide.
            """
            
            result = await self._call_api("google", prompt, max_tokens=2000)
            
            # Parser le JSON de réponse
            try:
                parsed_result = json.loads(result["content"])
            except json.JSONDecodeError:
                # Si ce n'est pas du JSON valide, créer une structure par défaut
                parsed_result = {
                    "componentName": "GeneratedComponent",
                    "structure": result["content"],
                    "styles": [],
                    "dynamicElements": [],
                    "interactions": []
                }
            
            self.stats["tasks_completed"] += 1
            self.stats["success_rate"] = (self.stats["success_rate"] * (self.stats["tasks_completed"] - 1) + 1.0) / self.stats["tasks_completed"]
            
            return {
                "success": True,
                "result": parsed_result,
                "agent": "VisionAgent"
            }
            
        except Exception as e:
            logger.error(f"Erreur dans VisionAgent: {e}")
            return {
                "success": False,
                "error": str(e),
                "agent": "VisionAgent"
            }
        finally:
            self.is_busy = False
            self.current_task = None

class ArchitectAgent(Agent):
    """Agent architecte pour la planification et l'analyse de code"""
    
    def __init__(self, account_manager: AccountManager, vector_db: VectorDatabase):
        super().__init__(AgentType.ARCHITECT, account_manager)
        self.vector_db = vector_db
    
    async def execute_task(self, task: Task) -> Dict[str, Any]:
        """Analyse le contexte et crée un plan d'action détaillé"""
        self.is_busy = True
        self.current_task = task
        
        try:
            # Rechercher le contexte pertinent
            context_files = self.vector_db.search_context(
                task.description, 
                task.project_id, 
                n_results=10
            )
            
            context_text = "\n\n".join([
                f"Fichier: {file['metadata']['file_path']}\n{file['content'][:1000]}..."
                for file in context_files
            ])
            
            prompt = f"""
            Tu es un architecte logiciel expert. 
            
            Tâche: {task.description}
            
            Contexte du projet:
            {context_text}
            
            Crée un plan d'action détaillé en JSON avec cette structure:
            {{
                "analysis": "Analyse de la demande et du contexte existant",
                "plan": [
                    {{
                        "action": "CREATE|MODIFY|DELETE",
                        "file": "chemin/vers/fichier",
                        "description": "Description de la modification",
                        "priority": 1-5,
                        "dependencies": ["autres_taches"]
                    }}
                ],
                "risks": ["Risques identifiés"],
                "recommendations": ["Recommandations"]
            }}
            
            Réponds uniquement en JSON valide.
            """
            
            result = await self._call_api("google", prompt, max_tokens=4000)
            
            try:
                parsed_result = json.loads(result["content"])
            except json.JSONDecodeError:
                parsed_result = {
                    "analysis": result["content"],
                    "plan": [],
                    "risks": [],
                    "recommendations": []
                }
            
            self.stats["tasks_completed"] += 1
            self.stats["success_rate"] = (self.stats["success_rate"] * (self.stats["tasks_completed"] - 1) + 1.0) / self.stats["tasks_completed"]
            
            return {
                "success": True,
                "result": parsed_result,
                "agent": "ArchitectAgent"
            }
            
        except Exception as e:
            logger.error(f"Erreur dans ArchitectAgent: {e}")
            return {
                "success": False,
                "error": str(e),
                "agent": "ArchitectAgent"
            }
        finally:
            self.is_busy = False
            self.current_task = None

class CoderAgent(Agent):
    """Agent codeur pour la génération de code"""
    
    def __init__(self, account_manager: AccountManager, language: str = "react"):
        super().__init__(AgentType.CODER, account_manager)
        self.language = language
    
    async def execute_task(self, task: Task) -> Dict[str, Any]:
        """Génère du code selon les spécifications"""
        self.is_busy = True
        self.current_task = task
        
        try:
            # Pour les tâches de codage, on utilise un modèle local si disponible
            # Sinon on utilise Claude qui est excellent pour le code
            
            prompt = f"""
            Tu es un développeur expert en {self.language}.
            
            Tâche: {task.description}
            
            Génère du code propre, commenté et qui respecte les meilleures pratiques.
            Utilise TypeScript si applicable.
            Inclus la gestion d'erreurs appropriée.
            
            Réponds avec le code uniquement, sans explications supplémentaires.
            """
            
            result = await self._call_api("anthropic", prompt, max_tokens=3000)
            
            self.stats["tasks_completed"] += 1
            self.stats["success_rate"] = (self.stats["success_rate"] * (self.stats["tasks_completed"] - 1) + 1.0) / self.stats["tasks_completed"]
            
            return {
                "success": True,
                "result": {
                    "code": result["content"],
                    "language": self.language
                },
                "agent": f"CoderAgent-{self.language}"
            }
            
        except Exception as e:
            logger.error(f"Erreur dans CoderAgent: {e}")
            return {
                "success": False,
                "error": str(e),
                "agent": f"CoderAgent-{self.language}"
            }
        finally:
            self.is_busy = False
            self.current_task = None

class QualityAgent(Agent):
    """Agent qualité pour l'audit de code et la sécurité"""
    
    def __init__(self, account_manager: AccountManager):
        super().__init__(AgentType.QUALITY, account_manager)
    
    async def execute_task(self, task: Task) -> Dict[str, Any]:
        """Analyse la qualité et la sécurité du code"""
        self.is_busy = True
        self.current_task = task
        
        try:
            prompt = f"""
            Tu es un expert en sécurité et qualité de code.
            
            Tâche: {task.description}
            
            Analyse ce code selon:
            1. Sécurité (OWASP Top 10)
            2. Qualité (principes SOLID, DRY)
            3. Performance
            4. Maintenabilité
            5. Tests nécessaires
            
            Réponds en JSON avec cette structure:
            {{
                "security_issues": [
                    {{"severity": "high|medium|low", "description": "...", "fix": "..."}}
                ],
                "quality_issues": [
                    {{"type": "...", "description": "...", "suggestion": "..."}}
                ],
                "performance_issues": [...],
                "overall_score": 0-100,
                "recommendations": [...]
            }}
            """
            
            result = await self._call_api("anthropic", prompt, max_tokens=2000)
            
            try:
                parsed_result = json.loads(result["content"])
            except json.JSONDecodeError:
                parsed_result = {
                    "security_issues": [],
                    "quality_issues": [],
                    "performance_issues": [],
                    "overall_score": 50,
                    "recommendations": [result["content"]]
                }
            
            self.stats["tasks_completed"] += 1
            self.stats["success_rate"] = (self.stats["success_rate"] * (self.stats["tasks_completed"] - 1) + 1.0) / self.stats["tasks_completed"]
            
            return {
                "success": True,
                "result": parsed_result,
                "agent": "QualityAgent"
            }
            
        except Exception as e:
            logger.error(f"Erreur dans QualityAgent: {e}")
            return {
                "success": False,
                "error": str(e),
                "agent": "QualityAgent"
            }
        finally:
            self.is_busy = False
            self.current_task = None

class Orchestrator:
    """Orchestrateur principal du système multi-agents"""
    
    def __init__(self):
        self.account_manager = AccountManager()
        self.vector_db = VectorDatabase()
        self.task_queue: List[Task] = []
        self.completed_tasks: List[Task] = []
        self.agents = {
            AgentType.VISION: VisionAgent(self.account_manager),
            AgentType.ARCHITECT: ArchitectAgent(self.account_manager, self.vector_db),
            AgentType.CODER: CoderAgent(self.account_manager, "react"),
            AgentType.QUALITY: QualityAgent(self.account_manager)
        }
        self.is_running = False
        logger.info("Orchestrateur initialisé avec succès")
    
    def add_task(self, title: str, description: str, task_type: AgentType, 
                 project_id: str, priority: int = 3) -> str:
        """Ajoute une nouvelle tâche à la file d'attente"""
        task = Task(
            id=f"task_{int(time.time())}_{len(self.task_queue)}",
            title=title,
            description=description,
            type=task_type,
            status=TaskStatus.QUEUED,
            priority=priority,
            project_id=project_id,
            created_at=datetime.now()
        )
        
        self.task_queue.append(task)
        self.task_queue.sort(key=lambda x: x.priority)  # Tri par priorité
        
        logger.info(f"Tâche ajoutée: {task.title} (ID: {task.id})")
        return task.id
    
    async def process_tasks(self):
        """Traite les tâches en file d'attente"""
        self.is_running = True
        logger.info("Démarrage du traitement des tâches")
        
        while self.is_running:
            if not self.task_queue:
                await asyncio.sleep(1)
                continue
            
            # Trouver la prochaine tâche à exécuter
            next_task = None
            for task in self.task_queue:
                if task.status == TaskStatus.QUEUED:
                    agent = self.agents[task.type]
                    if not agent.is_busy:
                        next_task = task
                        break
            
            if not next_task:
                await asyncio.sleep(1)
                continue
            
            # Exécuter la tâche
            next_task.status = TaskStatus.RUNNING
            next_task.started_at = datetime.now()
            
            logger.info(f"Exécution de la tâche: {next_task.title}")
            
            try:
                agent = self.agents[next_task.type]
                result = await agent.execute_task(next_task)
                
                if result["success"]:
                    next_task.status = TaskStatus.COMPLETED
                    next_task.result = result["result"]
                    logger.info(f"Tâche terminée avec succès: {next_task.title}")
                else:
                    next_task.status = TaskStatus.ERROR
                    next_task.error = result["error"]
                    logger.error(f"Erreur dans la tâche {next_task.title}: {result['error']}")
                
            except Exception as e:
                next_task.status = TaskStatus.ERROR
                next_task.error = str(e)
                logger.error(f"Exception lors de l'exécution de {next_task.title}: {e}")
            
            next_task.completed_at = datetime.now()
            
            # Déplacer la tâche vers les tâches terminées
            self.task_queue.remove(next_task)
            self.completed_tasks.append(next_task)
            
            await asyncio.sleep(0.1)  # Petite pause pour éviter la surcharge
    
    def stop(self):
        """Arrête l'orchestrateur"""
        self.is_running = False
        logger.info("Arrêt de l'orchestrateur demandé")
    
    def get_status(self) -> Dict[str, Any]:
        """Retourne le statut du système"""
        return {
            "orchestrator": "active" if self.is_running else "stopped",
            "tasks": {
                "queued": len([t for t in self.task_queue if t.status == TaskStatus.QUEUED]),
                "running": len([t for t in self.task_queue if t.status == TaskStatus.RUNNING]),
                "completed": len(self.completed_tasks),
                "error": len([t for t in self.completed_tasks if t.status == TaskStatus.ERROR])
            },
            "agents": {
                agent_type.value: {
                    "busy": agent.is_busy,
                    "current_task": agent.current_task.title if agent.current_task else None,
                    "stats": agent.stats
                }
                for agent_type, agent in self.agents.items()
            },
            "accounts": {
                acc.id: {
                    "name": acc.name,
                    "status": acc.status,
                    "usage": f"{acc.usage_current}/{acc.usage_limit}"
                }
                for acc in self.account_manager.accounts.values()
            }
        }

# Exemple d'utilisation
async def main():
    """Fonction principale pour tester le système"""
    orchestrator = Orchestrator()
    
    # Indexer un projet exemple
    # orchestrator.vector_db.index_project("./example_project", "example")
    
    # Ajouter quelques tâches de test
    orchestrator.add_task(
        "Analyse Design Login",
        "Analyser le design de la page de connexion et créer la structure React",
        AgentType.VISION,
        "example",
        priority=1
    )
    
    orchestrator.add_task(
        "Planification Auth System",
        "Créer le plan d'architecture pour le système d'authentification",
        AgentType.ARCHITECT,
        "example",
        priority=2
    )
    
    # Démarrer le traitement
    task = asyncio.create_task(orchestrator.process_tasks())
    
    # Laisser tourner pendant 30 secondes pour les tests
    await asyncio.sleep(30)
    
    # Arrêter et afficher le statut
    orchestrator.stop()
    await task
    
    status = orchestrator.get_status()
    print(json.dumps(status, indent=2, default=str))

if __name__ == "__main__":
    asyncio.run(main())
