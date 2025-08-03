# Fichier: backend/services/agent_router.py (NOUVEAU FICHIER)

import logging
import re
from typing import Dict, List, Callable

from backend.models import Task, AgentType
from backend.services.performance_service import performance_service

logger = logging.getLogger(__name__)

class RoutingRule:
    def __init__(self, agent_type: AgentType, priority: int, condition_func: Callable[[Task], bool]):
        self.agent_type = agent_type
        self.priority = priority
        self.condition_func = condition_func

class IntelligentAgentRouter:
    """Système de routage intelligent qui choisit le meilleur agent pour une tâche."""
    
    def __init__(self):
        self.routing_rules = self._initialize_routing_rules()
        self.fallback_agent = AgentType.ARCHITECT
        
    def _initialize_routing_rules(self) -> List[RoutingRule]:
        """Définit les règles de routage explicites par ordre de priorité."""
        return [
            RoutingRule(AgentType.CONTEXT_ANALYZER, 1, self._is_project_analysis_request),
            RoutingRule(AgentType.VISION, 2, self._is_figma_request),
            RoutingRule(AgentType.QUALITY, 3, lambda t: "revue qualité" in t.title.lower()),
            RoutingRule(AgentType.SECURITY_AGENT, 3, lambda t: "audit sécurité" in t.title.lower()),
            RoutingRule(AgentType.TESTING_AGENT, 3, lambda t: "génération tests" in t.title.lower()),
            RoutingRule(AgentType.DOCUMENTATION_AGENT, 3, lambda t: "génération doc" in t.title.lower()),
            RoutingRule(AgentType.VERSIONING_AGENT, 4, lambda t: "versionner" in t.title.lower()),
            RoutingRule(AgentType.DEPLOYMENT_AGENT, 5, lambda t: "déployer" in t.title.lower()),
        ]

    # --- Fonctions de condition pour les règles ---
    def _is_project_analysis_request(self, task: Task) -> bool:
        keywords = ["analyse le projet", "travaille sur le projet", "ouvre le dossier"]
        return any(task.description.lower().startswith(keyword) for keyword in keywords)

    def _is_figma_request(self, task: Task) -> bool:
        return "figma.com" in task.description.lower()

    def route_task(self, task: Task) -> AgentType:
        """Applique les règles pour déterminer le meilleur agent."""
        logger.info(f"Routage de la tâche: '{task.title}'")
        
        # Un type forcé par l'orchestrateur a la priorité absolue
        if task.type and task.type != AgentType.ARCHITECT:
            logger.info(f"Routage forcé par l'orchestrateur vers : {task.type.value}")
            return task.type

        # Appliquer les règles de routage prioritaires
        for rule in sorted(self.routing_rules, key=lambda r: r.priority):
            if rule.condition_func(task):
                logger.info(f"Règle de routage trouvée : '{rule.agent_type.value}' (Priorité {rule.priority})")
                return rule.agent_type
        
        # Si aucune règle ne correspond, on utilise l'architecte par défaut
        logger.info(f"Aucune règle spécifique trouvée. Assignation à l'agent par défaut : {self.fallback_agent.value}")
        return self.fallback_agent

# Instance unique du routeur
agent_router = IntelligentAgentRouter()