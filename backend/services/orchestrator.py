# Fichier: backend/services/orchestrator.py (VERSION FINALE CORRIGÉE)

import asyncio
from pathlib import Path
import time
import logging
import re
import json
from typing import Any, Dict, List, Optional
from uuid import uuid4

from backend.models import Task, TaskStatus, AgentType, TaskInput
from backend.services.ai_service import ai_service
from backend.services.vector_db import vector_db
from backend.services.file_service import file_service
from backend.services.smart_approval_service import smart_approval_service, ApprovalLevel
from backend.services.diff_service import diff_service
from backend.services.decision_log_service import decision_log_service
from backend.services.context_manager import context_manager
from backend.services.performance_service import performance_service

from backend.agents.security_agent import SecurityAgent
from backend.agents.documentation_agent import DocumentationAgent
from backend.agents.routing_agent import RoutingAgent
from backend.agents.versioning_agent import VersioningAgent
from backend.agents.deployment_agent import DeploymentAgent
from backend.agents.learning_agent import LearningAgent
from backend.agents.testing_agent import TestGenerationAgent
from backend.agents.architect import ArchitectAgent
from backend.agents.coder import CoderAgent
from backend.agents.quality import QualityAgent
from backend.agents.vision_agent import VisionAgent
from backend.agents.context_agent import ProjectContextAgent
from backend.agents.task_preprocessor_agent import TaskPreprocessorAgent

logger = logging.getLogger(__name__)

class IntelligentOrchestrator:
    def __init__(self):
        self.current_project_context: Optional[Dict[str, Any]] = None
        self.task_queue: List[Task] = []
        self.completed_tasks: Dict[str, Task] = {}
        self.running_tasks: Dict[str, Task] = {}
        self.is_running = False
        self.active_requests: Dict[str, str] = {}  # Mappe task_id -> request_id
        
        self.agents = {
            AgentType.TASK_PREPROCESSOR: TaskPreprocessorAgent(ai_service, vector_db, file_service),
            AgentType.CONTEXT_ANALYZER: ProjectContextAgent(ai_service, vector_db, file_service),
            AgentType.VISION: VisionAgent(ai_service, vector_db, file_service),
            AgentType.QUALITY: QualityAgent(ai_service, vector_db, file_service),
            AgentType.ARCHITECT: ArchitectAgent(ai_service, vector_db, file_service),
            AgentType.CODER: CoderAgent(ai_service, vector_db, file_service),
            AgentType.LEARNING_AGENT: LearningAgent(ai_service, vector_db, file_service),
            AgentType.TESTING_AGENT: TestGenerationAgent(ai_service, vector_db, file_service),
            AgentType.SECURITY_AGENT: SecurityAgent(ai_service, vector_db, file_service),
            AgentType.DOCUMENTATION_AGENT: DocumentationAgent(ai_service, vector_db, file_service),
            AgentType.ROUTING_AGENT: RoutingAgent(ai_service, vector_db, file_service),
            AgentType.VERSIONING_AGENT: VersioningAgent(ai_service, vector_db, file_service),
            AgentType.DEPLOYMENT_AGENT: DeploymentAgent(ai_service, vector_db, file_service),
        }
        logger.info("Orchestrateur initialisé avec tous les agents spécialisés.")

    async def handle_new_request(self, title: str, description: str, project_id: str, priority: int = 3):
        """Point d'entrée principal. Gère le contexte et lance la première tâche de la chaîne."""
        request_id = str(uuid4())
        logger.info(f"Nouvelle requête [{request_id}]: {title}")

        context = context_manager.create_context_from_prompt(request_id, description, project_id)
        
        task_type = AgentType.ARCHITECT
        task_description = context.full_prompt
        task_title = title
        
        if context.figma_url:
            task_type = AgentType.VISION
            task_title = f"Analyse Figma pour: {context.project_id}"
            vision_prompt_data = {
                "figma_url": context.figma_url,
                "project_context": context.to_dict()
            }
            task_description = json.dumps(vision_prompt_data)
        elif context.project_path and not context.project_path.startswith("projects/"):
            task_type = AgentType.CONTEXT_ANALYZER
            task_description = context.project_path
            task_title = f"Analyse initiale du projet: {context.project_id}"

        self._create_task(task_title, task_description, context.project_id, priority, task_type, request_id)

    async def process_tasks(self):
        """Boucle principale de traitement des tâches."""
        self.is_running = True
        logger.info("Démarrage du traitement des tâches en continu...")
        while self.is_running:
            if not (task := self._get_next_task()):
                await asyncio.sleep(0.5)
                continue

            self._prepare_task_for_execution(task)
            try:
                if task.plan_to_execute:
                    await self._execute_plan(task.plan_to_execute, task, trigger_follow_ups=True)
                else:
                    agent = self.agents[task.type]
                    logger.info(f"Exécution de '{task.title}' par l'agent {agent.type.value}")
                    result = await agent.execute_task(TaskInput(prompt=task.description, project_id=task.project_id))
                    if not result.get("success"):
                        raise Exception(result.get("error", "L'agent a échoué sans message d'erreur."))
                    await self._handle_agent_result(result.get("data", {}), task)
                
                task.status = TaskStatus.COMPLETED
            except Exception as e:
                task.status = TaskStatus.ERROR
                task.error = str(e)
                logger.exception(f"Échec de la tâche '{task.title}'")
            finally:
                self._finalize_task(task)
            
            # Pause pour éviter le rate limiting
            await asyncio.sleep(1)

    async def _handle_agent_result(self, data: Dict, original_task: Task):
        """
        Gère les résultats des agents et déclenche les actions suivantes, en distinguant
        les plans de décomposition des plans d'exécution.
        """
        request_id = self.active_requests.get(original_task.id)
        if not request_id:
            logger.warning(f"Aucun ID de requête trouvé pour la tâche {original_task.id}. Fin du chaînage.")
            original_task.result = data
            return

        context = context_manager.get_context(request_id)
        plan = data.get("plan")

        # CAS 0 : Pas de plan, c'est un résultat d'analyse (ex: VisionAgent)
        if not plan:
            result_type = data.get("type")
            if result_type == "multi_page_design_analysis":
                pages = data.get("pages", [])
                logger.info(f"Analyse Figma terminée, création de {len(pages)} tâches d'architecture.")
                design_tokens = self._load_design_tokens(original_task.project_id)

                for page in pages:
                    page_brief = {
                        "type": "design_analysis",
                        "project_context": context.to_dict() if context else {},
                        "design_tokens": design_tokens,
                        "page_data": page
                    }
                    self._create_task(
                        f"Planifier la page: {page.get('page_name')}",
                        json.dumps(page_brief),
                        original_task.project_id, 3, AgentType.ARCHITECT, request_id
                    )
                original_task.result = {"message": f"{len(pages)} pages prêtes pour l'architecture."}
            else:
                 original_task.result = data # Cas par défaut
            return

        # Déterminer la nature du plan reçu
        is_decomposition_plan = any(step.get("action") == "create_component_task" for step in plan)

        # CAS 1 : C'est un plan de décomposition de l'Architecte
        if is_decomposition_plan:
            logger.info(f"Plan de décomposition reçu. Création des tâches de codage pour les sous-composants.")
            
            parent_task_id = original_task.id
            num_components = len(plan)
            component_names = []

            for i, step in enumerate(plan):
                params = step.get("parameters", {})
                component_name = params.get("component_name")
                description = params.get("description")
                component_names.append(component_name)

                # Transformer la description en un prompt pour une tâche de génération simple
                page_data = json.loads(original_task.description).get('page_data', {})
                generation_brief = {
                    "type": "design_analysis", # Simule un plan de design
                    "page_data": {
                         "page_name": component_name,
                         "assets": page_data.get("assets", []),
                         "structure": {"type": "div", "name": component_name, "children": []} # Structure simplifiée
                    },
                     "project_context": context.to_dict() if context else {},
                }
                
                self._create_task(
                    title=f"Coder le composant : {component_name} ({i+1}/{num_components})",
                    description=json.dumps(generation_brief),
                    project_id=original_task.project_id,
                    priority=4, # Priorité plus élevée pour le codage des briques
                    task_type=AgentType.ARCHITECT, # On ré-appelle l'architecte pour la tâche simple
                    request_id=request_id
                )

            original_task.result = {"message": f"{num_components} tâches de génération de composants ont été créées."}

        # CAS 2 : C'est un plan d'exécution directe (write_file, etc.)
        else:
            logger.info(f"Plan d'exécution directe reçu de {original_task.type.value}. Programmation.")
            self.add_execution_task(
                f"Exécuter le plan pour : {original_task.title}",
                original_task.project_id,
                plan,
                delay_seconds=2,
                request_id=request_id
            )
            original_task.result = {"message": "Plan d'exécution programmé.", "plan": plan}
            

    # Fichier: backend/services/orchestrator.py
# REMPLACEZ cette méthode

    async def _execute_plan(self, plan: List[Dict], task: Task, trigger_follow_ups: bool = False):
        """Exécute un plan d'actions système (write_file, create_directory, etc.)."""
        total_steps = len(plan)
        logger.info(f"Exécution du plan système pour la tâche {task.id} ({total_steps} étapes).")
        request_id = self.active_requests.get(task.id)
        
        for i, step in enumerate(plan):
            action = step.get("action", "unknown")
            params = step.get("parameters", {})
            path_log = params.get('path', 'N/A')
            step_log = f"Étape {i+1}/{total_steps}: {action} sur '{path_log}'"
            logger.info(step_log)
            task.result = {"status": step_log, "progress": int(((i + 1) / total_steps) * 100)}
            self.running_tasks[task.id] = task

            result = None
            if action == "create_directory":
                result = await file_service.create_directory(params.get("path"))
            elif action == "write_file":
                result = await file_service.write_file(params.get("path"), params.get("content"))
            elif action == "modify_file":
                coder_agent: CoderAgent = self.agents[AgentType.CODER]
                new_content = await coder_agent.modify_existing_code(params.get("path"), params.get("instructions"))
                result = await file_service.write_file(params.get("path"), new_content)
            
            # Si une étape échoue, on arrête tout le plan.
            if result and not result.get("success"):
                error_message = result.get("error", f"Erreur inconnue lors de l'action {action}")
                logger.error(f"Échec de l'étape du plan : {error_message}")
                raise Exception(error_message)

        logger.info(f"Plan pour la tâche {task.id} exécuté avec succès.")
        
    def add_execution_task(self, title: str, project_id: str, plan: List[Dict], delay_seconds: int, request_id: str):
        """Ajoute une tâche spéciale pour exécuter un plan."""
        task_id = self._create_task(title, f"Exécution de {len(plan)} étapes.", project_id, 1, AgentType.ARCHITECT, request_id)
        
        # Trouver la tâche qu'on vient de créer pour la modifier
        for task in self.task_queue:
            if task.id == task_id:
                task.status = TaskStatus.SCHEDULED
                task.scheduled_at = time.time() + delay_seconds
                task.plan_to_execute = plan
                logger.info(f"Tâche d'exécution [{task_id}] programmée dans {delay_seconds}s.")
                break

    def add_task(self, title: str, description: str, project_id: str, priority: int, task_type_override: AgentType = None) -> str:
        """Ajoute une tâche directement dans la file d'attente."""
        task_type = task_type_override or AgentType.ARCHITECT
        request_id = str(uuid4())  # Créer un request_id pour cette tâche
        return self._create_task(title, description, project_id, priority, task_type, request_id)

    async def approve_and_execute_plan(self, task_id: str):
        """Approuve et exécute un plan en attente."""
        task = self.running_tasks.get(task_id)
        if not task or task.status != TaskStatus.PAUSED:
            raise ValueError(f"Tâche {task_id} non trouvée ou non en attente d'approbation.")
        
        plan = task.result.get("plan")
        if not plan:
            raise ValueError("Aucun plan à exécuter pour cette tâche.")
        
        logger.info(f"Lancement de l'exécution du plan pour la tâche {task_id}")
        task.result["message"] = "Plan approuvé. Exécution en cours..."
        task.status = TaskStatus.RUNNING
        
        await self._execute_plan(plan, task)

    def cancel_scheduled_task(self, task_id: str) -> bool:
        """Annule une tâche programmée."""
        for i, task in enumerate(self.task_queue):
            if task.id == task_id and task.status in [TaskStatus.SCHEDULED, TaskStatus.QUEUED]:
                self.task_queue.pop(i)
                logger.info(f"Tâche {task_id} annulée.")
                return True
        return False

    def _get_next_task(self) -> Optional[Task]:
        """Sélectionne la prochaine tâche à exécuter."""
        now = time.time()
        # Priorité 1: Tâches programmées qui sont dues
        for task in self.task_queue:
            if task.status == TaskStatus.SCHEDULED and task.scheduled_at and now >= task.scheduled_at:
                return task
        # Priorité 2: Tâches en file d'attente
        if queued_tasks := [t for t in self.task_queue if t.status == TaskStatus.QUEUED]:
            return queued_tasks[0]
        return None

    def _prepare_task_for_execution(self, task: Task):
        """Prépare une tâche pour l'exécution."""
        self.task_queue.remove(task)
        task.status = TaskStatus.RUNNING
        task.started_at = time.time()
        self.running_tasks[task.id] = task

    def _finalize_task(self, task: Task):
        """Finalise une tâche et enregistre les performances."""
        task.completed_at = time.time()
        if task.id in self.running_tasks:
            del self.running_tasks[task.id]
        self.completed_tasks[task.id] = task
        
        # Log de performance
        if task.started_at:
            duration = task.completed_at - task.started_at
            logger.info(f"Tâche '{task.title}' finalisée en {duration:.2f}s. Statut: {task.status.value}")

    def _create_task(self, title: str, description: str, project_id: str, priority: int, task_type: AgentType, request_id: str) -> str:
        """Crée une tâche et l'ajoute à la file d'attente."""
        task_id = str(uuid4())
        task = Task(
            id=task_id, 
            title=title, 
            description=description, 
            project_id=project_id,
            priority=priority, 
            status=TaskStatus.QUEUED, 
            type=task_type, 
            created_at=time.time()
        )
        self.active_requests[task_id] = request_id
        self.task_queue.append(task)
        self.task_queue.sort(key=lambda t: (t.priority, t.created_at))
        logger.info(f"Tâche créée [{task_id}]: '{task.title}' (Type: {task.type.value})")
        return task_id

    def _load_design_tokens(self, project_id: str) -> Dict:
        """Charge les design tokens d'un projet."""
        try:
            token_path = Path(f"projects/{project_id}/design_tokens.json")
            if token_path.exists():
                return json.loads(token_path.read_text())
        except Exception:
            logger.warning("Fichier design_tokens.json non trouvé ou invalide.")
        return {}

    def get_status(self) -> Dict:
        """Retourne le statut actuel de l'orchestrateur."""
        return {
            "running_tasks": [t.model_dump(mode='json') for t in self.running_tasks.values()],
            "queued_tasks": [t.model_dump(mode='json') for t in self.task_queue],
            "completed_tasks_count": len(self.completed_tasks),
            "agents_status": {
                agent_type.value: {"is_busy": agent.is_busy} 
                for agent_type, agent in self.agents.items()
            }
        }

    def get_task_details(self, task_id: str) -> Optional[Dict]:
        """Récupère les détails d'une tâche spécifique."""
        if task_id in self.running_tasks:
            return self.running_tasks[task_id].model_dump(mode='json')
        
        if task_id in self.completed_tasks:
            return self.completed_tasks[task_id].model_dump(mode='json')
        
        for task in self.task_queue:
            if task.id == task_id:
                return task.model_dump(mode='json')
        
        return None

    def get_project_tasks(self, project_id: str) -> List[Dict]:
        """Récupère toutes les tâches d'un projet spécifique."""
        all_tasks = []
        
        all_tasks.extend([t.model_dump(mode='json') for t in self.task_queue if t.project_id == project_id])
        all_tasks.extend([t.model_dump(mode='json') for t in self.running_tasks.values() if t.project_id == project_id])
        all_tasks.extend([t.model_dump(mode='json') for t in self.completed_tasks.values() if t.project_id == project_id])
        
        all_tasks.sort(key=lambda x: x.get('created_at', 0), reverse=True)
        
        return all_tasks

    def get_pending_approvals(self, project_id: Optional[str] = None) -> List[Dict]:
        """Récupère les tâches en attente d'approbation."""
        paused_tasks = [
            t.model_dump(mode='json') for t in self.running_tasks.values() 
            if t.status == TaskStatus.PAUSED
        ]
        
        if project_id:
            paused_tasks = [t for t in paused_tasks if t.get('project_id') == project_id]
        
        return paused_tasks

    def clear_completed_tasks(self, project_id: Optional[str] = None):
        """Nettoie les tâches terminées."""
        if project_id:
            tasks_to_remove = [
                task_id for task_id, task in self.completed_tasks.items()
                if task.project_id == project_id
            ]
            for task_id in tasks_to_remove:
                del self.completed_tasks[task_id]
            logger.info(f"Nettoyage de {len(tasks_to_remove)} tâches terminées pour le projet {project_id}")
        else:
            count = len(self.completed_tasks)
            self.completed_tasks.clear()
            logger.info(f"Nettoyage de {count} tâches terminées")

    def stop(self):
        """Arrête le processus de traitement des tâches."""
        self.is_running = False
        logger.info("Arrêt de l'orchestrateur demandé.")

    def clear_project_context(self):
        """Efface le contexte de projet actuel."""
        self.current_project_context = None
        logger.info("Contexte de projet effacé.")

    async def build_modification_context(self, action: Dict) -> Dict:
        """Prépare le contexte pour une action de modification."""
        params = action.get("parameters", {})
        path = params.get("path")
        instructions = params.get("instructions")
        
        if not path or not instructions:
            return {"path": path, "error": "Paramètres manquants"}

        old_content_res = await file_service.read_file(path)
        old_content = old_content_res.get("content", "") if old_content_res.get("success") else ""
        
        coder_agent: CoderAgent = self.agents[AgentType.CODER]
        new_content = await coder_agent.modify_existing_code(path, instructions)
        
        return {
            "path": path,
            "diff": diff_service.generate_diff(old_content, new_content, path),
            "new_content": new_content
        }

    async def _smart_task_routing(self, task: Task) -> AgentType:
        """Route intelligemment une tâche vers le meilleur agent disponible."""
        logger.info(f"Routage intelligent pour la tâche '{task.title}'")
        best_agent_type = None
        highest_score = -1.0

        for agent_type, agent in self.agents.items():
            if not hasattr(agent, 'capabilities') or agent.is_busy:
                continue

            # Score basé sur les capacités
            agent_caps = set(getattr(agent, 'capabilities', []))
            required_caps = set(getattr(task, 'required_capabilities', []))
            
            if required_caps:
                capability_score = len(agent_caps.intersection(required_caps)) / len(required_caps)
            else:
                capability_score = 0.5

            if capability_score == 0:
                continue

            # Score de performance historique
            task_key = "_".join(sorted(required_caps)) or "general"
            perf = performance_service.get_agent_performance(agent_type.value, task_key)
            perf_score = perf.get("success_rate", 0.5)

            # Score de vitesse
            avg_time = perf.get("avg_time", 30)
            speed_score = max(0, 1 - (avg_time / 60))

            # Score final pondéré
            final_score = (capability_score * 0.6) + (perf_score * 0.3) + (speed_score * 0.1)
            
            logger.debug(f"Agent[{agent_type.value}] score: {final_score:.2f}")

            if final_score > highest_score:
                highest_score = final_score
                best_agent_type = agent_type

        if not best_agent_type:
            logger.warning("Aucun agent approprié trouvé, assignation à l'Architecte par défaut.")
            return AgentType.ARCHITECT

        return best_agent_type