# Fichier: backend/services/performance_service.py (NOUVEAU FICHIER)

import logging
import json
from pathlib import Path
from typing import Dict, Any

logger = logging.getLogger(__name__)

class PerformanceService:
    """Gère la persistance et la lecture des données de performance des agents."""
    def __init__(self, db_path: str = "data/performance_log.json"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.performance_data = self._load()

    def _load(self) -> Dict[str, Any]:
        """Charge les données depuis le fichier JSON."""
        if self.db_path.exists():
            try:
                with open(self.db_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                logger.error(f"Impossible de charger le log de performance, un nouveau sera créé: {e}")
        return {"agents": {}}

    def _save(self):
        """Sauvegarde les données dans le fichier JSON."""
        try:
            with open(self.db_path, 'w', encoding='utf-8') as f:
                json.dump(self.performance_data, f, indent=2)
        except IOError as e:
            logger.error(f"Impossible de sauvegarder le log de performance: {e}")

    def update_agent_performance(self, agent_type: str, task_key: str, success: bool, duration: float):
        """Met à jour les statistiques d'un agent pour un type de tâche."""
        agent_perf = self.performance_data["agents"].setdefault(agent_type, {})
        task_perf = agent_perf.setdefault(task_key, {
            "executions": 0, "successes": 0, "total_time": 0.0, 
            "success_rate": 0.0, "avg_time": 0.0
        })

        task_perf["executions"] += 1
        task_perf["total_time"] += duration
        if success:
            task_perf["successes"] += 1
        
        task_perf["success_rate"] = task_perf["successes"] / task_perf["executions"]
        task_perf["avg_time"] = task_perf["total_time"] / task_perf["executions"]
        
        logger.info(f"Performance mise à jour pour Agent[{agent_type}] sur Tâche[{task_key}]: "
                    f"succès={task_perf['success_rate']:.2%}, temps_moyen={task_perf['avg_time']:.2f}s")
        
        self._save()

    def get_agent_performance(self, agent_type: str, task_key: str) -> Dict[str, float]:
        """Récupère la performance historique d'un agent pour un type de tâche."""
        default_perf = {"success_rate": 0.75, "avg_time": 5.0} # Stats par défaut pour un nouvel agent/tâche
        return self.performance_data["agents"].get(agent_type, {}).get(task_key, default_perf)

performance_service = PerformanceService()
